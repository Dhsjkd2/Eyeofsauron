import cv2
import asyncio
import numpy as np
from typing import Callable, Optional

__all__ = ["get_mask", "filter_contours", "scan_radial_mask", "filter_mask_by_area", "RobotTimer"]

def get_mask(hsv, lower, upper):
    lower = np.array(lower, dtype=np.uint8)
    upper = np.array(upper, dtype=np.uint8)
    if lower[1] > upper[1]: lower[1], upper[1] = upper[1], lower[1]
    if lower[2] > upper[2]: lower[2], upper[2] = upper[2], lower[2]

    if lower[0] > upper[0]:
        mask1 = cv2.inRange(hsv, lower, np.array([180, upper[1], upper[2]], dtype=np.uint8))
        mask2 = cv2.inRange(hsv, np.array([0, lower[1], lower[2]], dtype=np.uint8), upper)
        return cv2.bitwise_or(mask1, mask2)
    return cv2.inRange(hsv, lower, upper)

def filter_contours(contours, min_area, circle_threshold=None):
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < min_area:
            continue
        if circle_threshold:
            perimeter = cv2.arcLength(cnt, True)
            if perimeter == 0:
                continue
            circularity = 4 * np.pi * area / (perimeter ** 2)
            if circularity < circle_threshold:
                continue
        yield cnt

def filter_mask_by_area(mask, min_area):
    """
    Keeps only connected components of `mask` with area >= min_area, zeroing
    everything else. Real line strokes form large contiguous blobs, while stray
    matches on noisy-but-uniform surfaces (e.g. a colored wall under low light)
    tend to be scattered specks well below that size - measured on a real frame,
    line segments ran 2800-7200px while every noise speck stayed under ~2000px,
    usually under 400px. This is a more reliable noise filter for that case than
    the angular-continuity check in scan_radial_mask, which can reject a real but
    angularly-narrow close-range line while accepting a broad noise cluster that
    happens to be self-consistent across neighboring angle bins.
    """
    _, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    clean = np.zeros_like(mask)
    for i in range(1, stats.shape[0]):
        if stats[i, cv2.CC_STAT_AREA] >= min_area:
            clean[labels == i] = 255
    return clean


def scan_radial_mask(
    mask, center, max_radius, angle_bins, radius_bins,
    min_radius=0, require_consecutive=True,
    max_thickness_px=None,
    angle_tolerance_bins=1, radius_tolerance_px=None,
):
    """
    Cheap radial scan of a binary mask around `center`: for each of `angle_bins`
    evenly-spaced directions, finds the pixel distance to the nearest set pixel.

    Uses cv2.warpPolar to resample the mask into a small (radius_bins x angle_bins)
    polar image, then a vectorized argmax per row - avoids findContours/moments,
    which don't suit thin ring/arc shapes like a field boundary line anyway.

    Two optional shape checks reject hits that don't actually look line-like:
    - max_thickness_px: rejects a hit if the white run at that angle is thicker
      (radially) than a real line should be - filters broad white objects (another
      robot, a banner) rather than a thin boundary line.
    - angle_tolerance_bins / radius_tolerance_px: rejects a hit with no similar
      neighbor within `angle_tolerance_bins` bins and `radius_tolerance_px` pixels.
      A real boundary is a continuous arc, so an isolated single-bin hit with no
      matching neighbor is more likely glare/noise than an actual line.

    Returns:
    - found: bool ndarray, shape (angle_bins,)
    - radius_px: float ndarray, shape (angle_bins,) - only valid where found is True
    """
    polar = cv2.warpPolar(
        mask, (radius_bins, angle_bins), center, max_radius,
        cv2.WARP_POLAR_LINEAR | cv2.INTER_LINEAR,
    )
    polar = polar > 0

    min_col = int(min_radius / max_radius * radius_bins) if max_radius else 0
    sub = polar[:, min_col:]
    px_per_col = (max_radius - min_radius) / max(sub.shape[1], 1)

    if require_consecutive and sub.shape[1] > 1:
        hits = sub[:, :-1] & sub[:, 1:]
    else:
        hits = sub

    found = hits.any(axis=1)
    first_idx = np.argmax(hits, axis=1)
    radius_px = min_radius + first_idx * (max_radius - min_radius) / max(hits.shape[1], 1)

    if max_thickness_px is not None:
        max_thickness_cols = max(int(max_thickness_px / px_per_col), 1)
        for i in range(angle_bins):
            if not found[i]:
                continue
            col = int(first_idx[i])
            run = 0
            while col < sub.shape[1] and sub[i, col] and run <= max_thickness_cols:
                run += 1
                col += 1
            if run > max_thickness_cols:
                found[i] = False

    if radius_tolerance_px is not None and angle_tolerance_bins > 0:
        confirmed = np.zeros_like(found)
        for i in range(angle_bins):
            if not found[i]:
                continue
            for offset in range(1, angle_tolerance_bins + 1):
                for j in ((i - offset) % angle_bins, (i + offset) % angle_bins):
                    if found[j] and abs(radius_px[j] - radius_px[i]) <= radius_tolerance_px:
                        confirmed[i] = True
                        break
                if confirmed[i]:
                    break
        found = confirmed

    return found, radius_px


class RobotTimer:
    def __init__(self, time: float, callback: Callable, auto_reload: bool = False):
        self.timeout = time
        self.callback_function = callback
        self.auto_reload = auto_reload
        self._task: Optional[asyncio.Task] = None
        self._running = False
    
    async def _runner(self):
        try:
            while self._running:
                await asyncio.sleep(self.timeout)
                res = self.callback()
                if asyncio.iscoroutine(res):
                    await res
                if not self.auto_reload:
                    break
        except asyncio.CancelledError:
            pass
    
    def start(self):
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._runner)

    def stop(self):
        self._running = False
        if self._task and not self._task.done():
            self._task.cancel()

    def reset(self):
        self.stop()
        self.start()

    def change_tiemout(self, time: float):
        self.timeout = time
        if self._running:
            self.reset()