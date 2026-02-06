// Used to parse the proto file, verify messages, encode and decode messages.
const protobuf = require('protobufjs');
const path = require('path');
const { ChecksumMismatchError } = require('sumchecker');
const message = require(path.join(__dirname, 'app/assets/proto', 'v1.js'));
const {Telemetrics, Logging} = message;


/*
Each data packet has the following structure:
| Message Type (header) 1 byte | Payload (protobuf encoded) variable length |
They are stored in a JSON object as follows:

{
    header: <Message Type>,
    body: <protobuf encoded data>}
*/

/* Known caveats: 
1. When decoding stuff like bytes, it will return a Buffer rather than an Uint8Array. This will result in the value being displayed in hex, which might confuse you
2. There is some float conversion thing which will result in a huge trailing decimal. Not critical tho.
*/

function decodeData(buffer, msgType){
    // Function to decode data received via WebSocket
    let rx_data;
    try{
        switch(msgType){
            case 'telemetrics':
                rx_data = Telemetrics.decode(buffer);
                break;
            case 'logging':
                rx_data = Logging.decode(buffer);
                break;
            default:
                console.error(`Unknown message type: ${msgType}`);
                return null;
        }
    }catch(e){
        console.error(`Unknown error occurred when decoding data: ${e.message}`)
        return null;
    }
    return rx_data;
}

function encodeData(body, msgType){
    // Should be unused since the app only receives data (for now at least)
    let tx_data;
    let data_header;
    try{
        switch(msgType){
            // May need to update these messagetypes since these are only used for RX
            case 'telemetrics':
                var err_msg = Telemetrics.verify(body);
                if(err_msg){
                    console.warn(`Invalid data in message: ${err_msg}`);
                    return null;
                }
                var packaged_msg = Telemetrics.create(body)
                tx_data = Telemetrics.encode(packaged_msg).finish();
                data_header = 'telemetrics';
                break;
            case 'logging':
                var err_msg = Logging.verify(body);
                if(err_msg){
                    console.warn(`Invalid data in message: ${err_msg}`);
                    return null;
                }
                var packaged_msg = Telemetrics.create(body);
                tx_data = Logging.encode(packaged_msg).finish();
                data_header = 'logging';
                break;
            default:
                console.warn(`Unknown message type supplied: ${msgType}`);
                return null;
        }
    }catch(e){
        console.warn(`Unknown issue occured during protobuf encoding: ${e.message}`);
        return null;
    }
    // Package the msgType with the data
    return {header:data_header, body:tx_data};
}

function testEncodeDecode(){
    // Function purely used for testing. All results logged to console.
}

module.exports = {

};