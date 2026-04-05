import asyncio
import json
import signal
import sys
import time
from dataclasses import dataclass

from aiohttp import web, WSMsgType


@dataclass
class Config:
    host: str = "0.0.0.0"
    port: int = 3000
    mjpg_boundary: str = "frame"
    max_send_queue: int = 100


class WSSidecar:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.running = True

        self.latest_jpeg: bytes | None = None
        self.ws_clients: set[web.WebSocketResponse] = set()
        self.mjpg_clients: set[web.StreamResponse] = set()

        self.send_queue: asyncio.Queue[str] = asyncio.Queue(maxsize=cfg.max_send_queue)

        self.app = web.Application()
        self.runner: web.AppRunner | None = None
        self.site: web.TCPSite | None = None

        self.app.router.add_get("/ws", self.ws_handler)
        self.app.router.add_get("/stream.mjpg", self.stream_handler)
        self.app.router.add_get("/frame.jpg", self.frame_handler)
        self.app.router.add_get("/health", self.health_handler)

    async def log(self, kind: str, **fields):
        msg = {
            "type": kind,
            "timestamp": int(time.time() * 1000),
            **fields,
        }
        sys.stdout.write(json.dumps(msg) + "\n")
        sys.stdout.flush()

    async def broadcast_ws(self, obj: dict):
        if not self.ws_clients:
            return

        raw = json.dumps(obj)
        dead = []

        for ws in self.ws_clients:
            try:
                await ws.send_str(raw)
            except Exception:
                dead.append(ws)

        for ws in dead:
            self.ws_clients.discard(ws)

    async def push_frame(self, jpeg_bytes: bytes):
        self.latest_jpeg = jpeg_bytes

        if not self.mjpg_clients:
            return

        boundary = self.cfg.mjpg_boundary.encode("utf-8")
        chunk = (
            b"--" + boundary + b"\r\n"
            b"Content-Type: image/jpeg\r\n"
            b"Content-Length: " + str(len(jpeg_bytes)).encode("utf-8") + b"\r\n\r\n"
            + jpeg_bytes +
            b"\r\n"
        )

        dead = []
        for resp in self.mjpg_clients:
            try:
                await resp.write(chunk)
            except Exception:
                dead.append(resp)

        for resp in dead:
            self.mjpg_clients.discard(resp)

    async def sender_loop(self):
        while self.running:
            raw = await self.send_queue.get()

            try:
                obj = json.loads(raw)
            except Exception:
                await self.log("warn", where="send_queue", message="invalid json payload")
                continue

            await self.broadcast_ws(obj)

    async def stdin_loop(self):
        loop = asyncio.get_running_loop()

        while self.running:
            line = await loop.run_in_executor(None, sys.stdin.readline)
            if not line:
                await asyncio.sleep(0.05)
                continue

            line = line.strip()
            if not line:
                continue

            try:
                obj = json.loads(line)
            except Exception as e:
                await self.log("error", where="stdin_parse", message=str(e))
                continue

            cmd = obj.get("cmd")

            if cmd == "send":
                payload = obj.get("payload", {})
                try:
                    self.send_queue.put_nowait(json.dumps(payload))
                except asyncio.QueueFull:
                    await self.log("warn", where="send_queue", message="queue full")

            elif cmd == "frame":
                path = obj.get("path")
                if not path:
                    await self.log("warn", where="stdin_cmd", message="missing frame path")
                    continue
                try:
                    with open(path, "rb") as f:
                        jpeg = f.read()
                    await self.push_frame(jpeg)
                    await self.log("status", event="frame_loaded", path=path, size=len(jpeg))
                except Exception as e:
                    await self.log("error", where="frame_load", message=str(e), path=path)

            elif cmd == "stop":
                self.running = False
                break

            else:
                await self.log("warn", where="stdin_cmd", message="unknown command", cmd=cmd)

    async def ws_handler(self, request: web.Request):
        ws = web.WebSocketResponse()
        await ws.prepare(request)

        self.ws_clients.add(ws)
        await self.log("status", event="ws_connected", remote=request.remote, clients=len(self.ws_clients))

        await ws.send_json({
            "type": "status",
            "event": "connected",
            "timestamp": int(time.time() * 1000),
            "clients": len(self.ws_clients),
        })

        try:
            async for msg in ws:
                if msg.type == WSMsgType.TEXT:
                    try:
                        data = json.loads(msg.data)
                    except Exception:
                        await ws.send_json({
                            "type": "error",
                            "message": "invalid json",
                            "timestamp": int(time.time() * 1000),
                        })
                        continue

                    await self.log("rx", transport="ws", payload=data)

                    await ws.send_json({
                        "type": "echo",
                        "payload": data,
                        "timestamp": int(time.time() * 1000),
                    })

                elif msg.type == WSMsgType.ERROR:
                    break
        finally:
            self.ws_clients.discard(ws)
            await self.log("status", event="ws_disconnected", remote=request.remote, clients=len(self.ws_clients))

        return ws

    async def frame_handler(self, request: web.Request):
        if self.latest_jpeg is None:
            return web.Response(status=404, text="No frame available")

        return web.Response(
            body=self.latest_jpeg,
            content_type="image/jpeg",
            headers={
                "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
                "Pragma": "no-cache",
                "Expires": "0",
            },
        )

    async def stream_handler(self, request: web.Request):
        resp = web.StreamResponse(
            status=200,
            reason="OK",
            headers={
                "Content-Type": "multipart/x-mixed-replace; boundary=" + self.cfg.mjpg_boundary,
                "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
                "Pragma": "no-cache",
                "Expires": "0",
                "Connection": "keep-alive",
            },
        )
        await resp.prepare(request)

        self.mjpg_clients.add(resp)
        await self.log("status", event="mjpg_connected", remote=request.remote, clients=len(self.mjpg_clients))

        try:
            if self.latest_jpeg is not None:
                await self.push_frame(self.latest_jpeg)

            while self.running:
                await asyncio.sleep(3600)
        except asyncio.CancelledError:
            pass
        finally:
            self.mjpg_clients.discard(resp)
            await self.log("status", event="mjpg_disconnected", remote=request.remote, clients=len(self.mjpg_clients))

        return resp

    async def health_handler(self, request: web.Request):
        return web.json_response({
            "ok": True,
            "timestamp": int(time.time() * 1000),
            "ws_clients": len(self.ws_clients),
            "mjpg_clients": len(self.mjpg_clients),
            "has_frame": self.latest_jpeg is not None,
        })

    async def start_server(self):
        self.runner = web.AppRunner(self.app)
        await self.runner.setup()

        self.site = web.TCPSite(self.runner, self.cfg.host, self.cfg.port)
        await self.site.start()

        await self.log(
            "status",
            event="server_started",
            host=self.cfg.host,
            port=self.cfg.port,
            ws_url=f"ws://127.0.0.1:{self.cfg.port}/ws",
            mjpg_url=f"http://127.0.0.1:{self.cfg.port}/stream.mjpg",
        )

    async def stop_server(self):
        for ws in list(self.ws_clients):
            try:
                await ws.close()
            except Exception:
                pass
        self.ws_clients.clear()

        for resp in list(self.mjpg_clients):
            try:
                await resp.write_eof()
            except Exception:
                pass
        self.mjpg_clients.clear()

        if self.runner is not None:
            await self.runner.cleanup()
            self.runner = None
            self.site = None

    async def run(self):
        sender_task = asyncio.create_task(self.sender_loop())
        stdin_task = asyncio.create_task(self.stdin_loop())

        await self.start_server()

        while self.running:
            await asyncio.sleep(0.2)

        sender_task.cancel()
        stdin_task.cancel()

        await self.stop_server()
        await self.log("status", event="stopped")


def install_signal_handlers(app: WSSidecar):
    def _stop(*_args):
        app.running = False

    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)


async def main():
    cfg = Config()
    app = WSSidecar(cfg)
    install_signal_handlers(app)
    await app.run()


if __name__ == "__main__":
    asyncio.run(main())