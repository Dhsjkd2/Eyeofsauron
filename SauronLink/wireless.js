// File handling all the API for wireless connection (websockets, http, etc.)

const http = require('http');
const WebSocket = require('ws');
const dns = require('dns');
const net = require('net');
const pfb = require('./protob');

let ws_fin;
const lastest_state = {
    telemetrics: [],
    logging: [] 
};

// HTTP GET function
function httpGet(url) {
    let data = '';
    http.get(url, (res) => {
        res.on('data', (chunk) => {
            data += chunk;
        });

        res.on('end', ()=>{
            try{
                const jsonData = JSON.parse(data);
                console.log("HTTP GET Data:", jsonData);
            }catch(e){
                console.error("Error processing HTTP response data:", e.message);
            }
        });
    }).on('error', (err) => {
        console.error("HTTP GET Error:", err.message);
    });
    return JSON.parse(data);
}

function httpPost(url, data, port){
    const post_data = JSON.stringify(data);
    const post_url = new URL(url);
    const http_post_option = {
        hostname: post_url.hostname,
        port: port,
        path: '',
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'Content-Length': Buffer.byteLength(post_data)
        }
    };
    const req = http.request(options, (res) =>{
        console.log(`Status code: ${res.statusCode}`);
        res.setEncoding('utf-8');
        let rawData = '';
        res.on('data', (chunk) =>{
            rawData += chunk;
        });
        res.on('end', ()=>{
            try{
                const parsedData = JSON.parse(rawData);
            }catch(e){
                console.error(`Error at HTTP POST: ${e.message}`);
            }
        });
    });

    req.on('error', (e)=>{
        console.error(`HTTP POST request error: ${e.message}`);
    });
    req.write(post_data);
    req.end();
}

// Verify host function
function verifyHost(url){
    // Stage 1: actual URL filtering
    try{
        const url_tst = new URL(url);
        if(['http:', 'https:', 'ws:', 'wss:'].includes(url_tst.protocol) === false){
            console.log("Entered URL is not HTTP or WS");
            return false;
        }
    }catch(e){
        console.log(`Error regarding URL creation: ${e}`);
        return false;
    }
    // Stage 2: checking if the host is active and can respond
    const url_inst = new URL(url);
    dns.lookup(url_inst.hostname, (err, addr) => {
        if(err){
            console.log(`Url ${url} is invalid`);
            return false;
        }else{
            console.log(`Url ${url} is valid`);
            return true;
        }
    });
}

function findHosts(){
    
}

// WS
function initialiseWebSocket(url){

    function default_cb(data){

    }

    if(verifyHost(url) === false){
        console.error("Invalid or unreachable host");
        throw new Error("Invalid or unreachable host");
    }
    const ws = new WebSocket(url);
    ws.onopen = () => {
        console.log(`WebSocket connection established to ${url}`);

    }
    ws.onclose = () => {
        console.log(`WebSocket connection to ${url} closed`);
        // Notify that this connection is dead
    }
    ws.onerror = (error) => {
        console.error(`WebSocket error: ${error.message}`);
        // Notify that this connection is dead
    }
    // Note this automatically handles the RX channel of data
    ws.onmessage = (message) => {
        JSON.parse(message);
        try{
            // Figure out what the message is to correctly decode the payload
            switch(message.header){
                case 'telemetrics':
                    const telemData = pfb.decodeData(message.body, 'telemetrics');
                    lastest_state.telemetrics.push(telemData);
                    console.log(`Received telemetrics data via WebSocket: ${telemData}`);
                    break;
                case 'logging':
                    const logData = pfb.decodeData(message.body, 'logging');
                    lastest_state.logging.push(logData);
                    console.log(`Recieved logging data via WebSocket: ${telemData}`);
                    break;
                default:
                    console.error(`Unknown message type received via WebSocket: ${message.header}`);
            }
        }catch(e){
            console.error(`Error processing WebSocket message. E: ${e.message}`);
        }
    }
    return ws;
}

function sendDataWS(data){
    if(!ws_fin || ws_fin.readyState !== WebSocket.OPEN){
        console.error("WebSocket is not connected");
        return;
    }
    const message = {};
    ws.send(JSON.stringify(message));
}



module.exports = {
    httpGet,
    initialiseWebSocket,
    verifyHost,
    sendDataWS,
    ws_fin
};

