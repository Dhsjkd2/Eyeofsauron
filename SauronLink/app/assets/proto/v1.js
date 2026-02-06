/*eslint-disable block-scoped-var, id-length, no-control-regex, no-magic-numbers, no-prototype-builtins, no-redeclare, no-shadow, no-var, sort-vars*/
"use strict";

var $protobuf = require("protobufjs/minimal");

// Common aliases
var $Reader = $protobuf.Reader, $Writer = $protobuf.Writer, $util = $protobuf.util;

// Exported root namespace
var $root = $protobuf.roots["default"] || ($protobuf.roots["default"] = {});

$root.Telemetrics = (function() {

    /**
     * Properties of a Telemetrics.
     * @exports ITelemetrics
     * @interface ITelemetrics
     * @property {number|null} [batteryLevel] Telemetrics batteryLevel
     * @property {number|null} [dribblerSpeed] Telemetrics dribblerSpeed
     * @property {Uint8Array|null} [lineSensorValues] Telemetrics lineSensorValues
     * @property {number|null} [overallDirection] Telemetrics overallDirection
     * @property {number|null} [imuYaw] Telemetrics imuYaw
     */

    /**
     * Constructs a new Telemetrics.
     * @exports Telemetrics
     * @classdesc Represents a Telemetrics.
     * @implements ITelemetrics
     * @constructor
     * @param {ITelemetrics=} [properties] Properties to set
     */
    function Telemetrics(properties) {
        if (properties)
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
                if (properties[keys[i]] != null)
                    this[keys[i]] = properties[keys[i]];
    }

    /**
     * Telemetrics batteryLevel.
     * @member {number} batteryLevel
     * @memberof Telemetrics
     * @instance
     */
    Telemetrics.prototype.batteryLevel = 0;

    /**
     * Telemetrics dribblerSpeed.
     * @member {number} dribblerSpeed
     * @memberof Telemetrics
     * @instance
     */
    Telemetrics.prototype.dribblerSpeed = 0;

    /**
     * Telemetrics lineSensorValues.
     * @member {Uint8Array} lineSensorValues
     * @memberof Telemetrics
     * @instance
     */
    Telemetrics.prototype.lineSensorValues = $util.newBuffer([]);

    /**
     * Telemetrics overallDirection.
     * @member {number} overallDirection
     * @memberof Telemetrics
     * @instance
     */
    Telemetrics.prototype.overallDirection = 0;

    /**
     * Telemetrics imuYaw.
     * @member {number} imuYaw
     * @memberof Telemetrics
     * @instance
     */
    Telemetrics.prototype.imuYaw = 0;

    /**
     * Creates a new Telemetrics instance using the specified properties.
     * @function create
     * @memberof Telemetrics
     * @static
     * @param {ITelemetrics=} [properties] Properties to set
     * @returns {Telemetrics} Telemetrics instance
     */
    Telemetrics.create = function create(properties) {
        return new Telemetrics(properties);
    };

    /**
     * Encodes the specified Telemetrics message. Does not implicitly {@link Telemetrics.verify|verify} messages.
     * @function encode
     * @memberof Telemetrics
     * @static
     * @param {ITelemetrics} message Telemetrics message or plain object to encode
     * @param {$protobuf.Writer} [writer] Writer to encode to
     * @returns {$protobuf.Writer} Writer
     */
    Telemetrics.encode = function encode(message, writer) {
        if (!writer)
            writer = $Writer.create();
        if (message.batteryLevel != null && Object.hasOwnProperty.call(message, "batteryLevel"))
            writer.uint32(/* id 1, wireType 5 =*/13).float(message.batteryLevel);
        if (message.dribblerSpeed != null && Object.hasOwnProperty.call(message, "dribblerSpeed"))
            writer.uint32(/* id 2, wireType 5 =*/21).float(message.dribblerSpeed);
        if (message.lineSensorValues != null && Object.hasOwnProperty.call(message, "lineSensorValues"))
            writer.uint32(/* id 3, wireType 2 =*/26).bytes(message.lineSensorValues);
        if (message.overallDirection != null && Object.hasOwnProperty.call(message, "overallDirection"))
            writer.uint32(/* id 4, wireType 5 =*/37).float(message.overallDirection);
        if (message.imuYaw != null && Object.hasOwnProperty.call(message, "imuYaw"))
            writer.uint32(/* id 5, wireType 5 =*/45).float(message.imuYaw);
        return writer;
    };

    /**
     * Encodes the specified Telemetrics message, length delimited. Does not implicitly {@link Telemetrics.verify|verify} messages.
     * @function encodeDelimited
     * @memberof Telemetrics
     * @static
     * @param {ITelemetrics} message Telemetrics message or plain object to encode
     * @param {$protobuf.Writer} [writer] Writer to encode to
     * @returns {$protobuf.Writer} Writer
     */
    Telemetrics.encodeDelimited = function encodeDelimited(message, writer) {
        return this.encode(message, writer).ldelim();
    };

    /**
     * Decodes a Telemetrics message from the specified reader or buffer.
     * @function decode
     * @memberof Telemetrics
     * @static
     * @param {$protobuf.Reader|Uint8Array} reader Reader or buffer to decode from
     * @param {number} [length] Message length if known beforehand
     * @returns {Telemetrics} Telemetrics
     * @throws {Error} If the payload is not a reader or valid buffer
     * @throws {$protobuf.util.ProtocolError} If required fields are missing
     */
    Telemetrics.decode = function decode(reader, length, error) {
        if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
        var end = length === undefined ? reader.len : reader.pos + length, message = new $root.Telemetrics();
        while (reader.pos < end) {
            var tag = reader.uint32();
            if (tag === error)
                break;
            switch (tag >>> 3) {
            case 1: {
                    message.batteryLevel = reader.float();
                    break;
                }
            case 2: {
                    message.dribblerSpeed = reader.float();
                    break;
                }
            case 3: {
                    message.lineSensorValues = reader.bytes();
                    break;
                }
            case 4: {
                    message.overallDirection = reader.float();
                    break;
                }
            case 5: {
                    message.imuYaw = reader.float();
                    break;
                }
            default:
                reader.skipType(tag & 7);
                break;
            }
        }
        return message;
    };

    /**
     * Decodes a Telemetrics message from the specified reader or buffer, length delimited.
     * @function decodeDelimited
     * @memberof Telemetrics
     * @static
     * @param {$protobuf.Reader|Uint8Array} reader Reader or buffer to decode from
     * @returns {Telemetrics} Telemetrics
     * @throws {Error} If the payload is not a reader or valid buffer
     * @throws {$protobuf.util.ProtocolError} If required fields are missing
     */
    Telemetrics.decodeDelimited = function decodeDelimited(reader) {
        if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
        return this.decode(reader, reader.uint32());
    };

    /**
     * Verifies a Telemetrics message.
     * @function verify
     * @memberof Telemetrics
     * @static
     * @param {Object.<string,*>} message Plain object to verify
     * @returns {string|null} `null` if valid, otherwise the reason why it is not
     */
    Telemetrics.verify = function verify(message) {
        if (typeof message !== "object" || message === null)
            return "object expected";
        if (message.batteryLevel != null && message.hasOwnProperty("batteryLevel"))
            if (typeof message.batteryLevel !== "number")
                return "batteryLevel: number expected";
        if (message.dribblerSpeed != null && message.hasOwnProperty("dribblerSpeed"))
            if (typeof message.dribblerSpeed !== "number")
                return "dribblerSpeed: number expected";
        if (message.lineSensorValues != null && message.hasOwnProperty("lineSensorValues"))
            if (!(message.lineSensorValues && typeof message.lineSensorValues.length === "number" || $util.isString(message.lineSensorValues)))
                return "lineSensorValues: buffer expected";
        if (message.overallDirection != null && message.hasOwnProperty("overallDirection"))
            if (typeof message.overallDirection !== "number")
                return "overallDirection: number expected";
        if (message.imuYaw != null && message.hasOwnProperty("imuYaw"))
            if (typeof message.imuYaw !== "number")
                return "imuYaw: number expected";
        return null;
    };

    /**
     * Creates a Telemetrics message from a plain object. Also converts values to their respective internal types.
     * @function fromObject
     * @memberof Telemetrics
     * @static
     * @param {Object.<string,*>} object Plain object
     * @returns {Telemetrics} Telemetrics
     */
    Telemetrics.fromObject = function fromObject(object) {
        if (object instanceof $root.Telemetrics)
            return object;
        var message = new $root.Telemetrics();
        if (object.batteryLevel != null)
            message.batteryLevel = Number(object.batteryLevel);
        if (object.dribblerSpeed != null)
            message.dribblerSpeed = Number(object.dribblerSpeed);
        if (object.lineSensorValues != null)
            if (typeof object.lineSensorValues === "string")
                $util.base64.decode(object.lineSensorValues, message.lineSensorValues = $util.newBuffer($util.base64.length(object.lineSensorValues)), 0);
            else if (object.lineSensorValues.length >= 0)
                message.lineSensorValues = object.lineSensorValues;
        if (object.overallDirection != null)
            message.overallDirection = Number(object.overallDirection);
        if (object.imuYaw != null)
            message.imuYaw = Number(object.imuYaw);
        return message;
    };

    /**
     * Creates a plain object from a Telemetrics message. Also converts values to other types if specified.
     * @function toObject
     * @memberof Telemetrics
     * @static
     * @param {Telemetrics} message Telemetrics
     * @param {$protobuf.IConversionOptions} [options] Conversion options
     * @returns {Object.<string,*>} Plain object
     */
    Telemetrics.toObject = function toObject(message, options) {
        if (!options)
            options = {};
        var object = {};
        if (options.defaults) {
            object.batteryLevel = 0;
            object.dribblerSpeed = 0;
            if (options.bytes === String)
                object.lineSensorValues = "";
            else {
                object.lineSensorValues = [];
                if (options.bytes !== Array)
                    object.lineSensorValues = $util.newBuffer(object.lineSensorValues);
            }
            object.overallDirection = 0;
            object.imuYaw = 0;
        }
        if (message.batteryLevel != null && message.hasOwnProperty("batteryLevel"))
            object.batteryLevel = options.json && !isFinite(message.batteryLevel) ? String(message.batteryLevel) : message.batteryLevel;
        if (message.dribblerSpeed != null && message.hasOwnProperty("dribblerSpeed"))
            object.dribblerSpeed = options.json && !isFinite(message.dribblerSpeed) ? String(message.dribblerSpeed) : message.dribblerSpeed;
        if (message.lineSensorValues != null && message.hasOwnProperty("lineSensorValues"))
            object.lineSensorValues = options.bytes === String ? $util.base64.encode(message.lineSensorValues, 0, message.lineSensorValues.length) : options.bytes === Array ? Array.prototype.slice.call(message.lineSensorValues) : message.lineSensorValues;
        if (message.overallDirection != null && message.hasOwnProperty("overallDirection"))
            object.overallDirection = options.json && !isFinite(message.overallDirection) ? String(message.overallDirection) : message.overallDirection;
        if (message.imuYaw != null && message.hasOwnProperty("imuYaw"))
            object.imuYaw = options.json && !isFinite(message.imuYaw) ? String(message.imuYaw) : message.imuYaw;
        return object;
    };

    /**
     * Converts this Telemetrics to JSON.
     * @function toJSON
     * @memberof Telemetrics
     * @instance
     * @returns {Object.<string,*>} JSON object
     */
    Telemetrics.prototype.toJSON = function toJSON() {
        return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
    };

    /**
     * Gets the default type url for Telemetrics
     * @function getTypeUrl
     * @memberof Telemetrics
     * @static
     * @param {string} [typeUrlPrefix] your custom typeUrlPrefix(default "type.googleapis.com")
     * @returns {string} The default type url
     */
    Telemetrics.getTypeUrl = function getTypeUrl(typeUrlPrefix) {
        if (typeUrlPrefix === undefined) {
            typeUrlPrefix = "type.googleapis.com";
        }
        return typeUrlPrefix + "/Telemetrics";
    };

    return Telemetrics;
})();

$root.Logging = (function() {

    /**
     * Properties of a Logging.
     * @exports ILogging
     * @interface ILogging
     * @property {string|null} [message] Logging message
     * @property {number|Long|null} [timestamp] Logging timestamp
     * @property {number|null} [level] Logging level
     */

    /**
     * Constructs a new Logging.
     * @exports Logging
     * @classdesc Represents a Logging.
     * @implements ILogging
     * @constructor
     * @param {ILogging=} [properties] Properties to set
     */
    function Logging(properties) {
        if (properties)
            for (var keys = Object.keys(properties), i = 0; i < keys.length; ++i)
                if (properties[keys[i]] != null)
                    this[keys[i]] = properties[keys[i]];
    }

    /**
     * Logging message.
     * @member {string} message
     * @memberof Logging
     * @instance
     */
    Logging.prototype.message = "";

    /**
     * Logging timestamp.
     * @member {number|Long} timestamp
     * @memberof Logging
     * @instance
     */
    Logging.prototype.timestamp = $util.Long ? $util.Long.fromBits(0,0,false) : 0;

    /**
     * Logging level.
     * @member {number} level
     * @memberof Logging
     * @instance
     */
    Logging.prototype.level = 0;

    /**
     * Creates a new Logging instance using the specified properties.
     * @function create
     * @memberof Logging
     * @static
     * @param {ILogging=} [properties] Properties to set
     * @returns {Logging} Logging instance
     */
    Logging.create = function create(properties) {
        return new Logging(properties);
    };

    /**
     * Encodes the specified Logging message. Does not implicitly {@link Logging.verify|verify} messages.
     * @function encode
     * @memberof Logging
     * @static
     * @param {ILogging} message Logging message or plain object to encode
     * @param {$protobuf.Writer} [writer] Writer to encode to
     * @returns {$protobuf.Writer} Writer
     */
    Logging.encode = function encode(message, writer) {
        if (!writer)
            writer = $Writer.create();
        if (message.message != null && Object.hasOwnProperty.call(message, "message"))
            writer.uint32(/* id 1, wireType 2 =*/10).string(message.message);
        if (message.timestamp != null && Object.hasOwnProperty.call(message, "timestamp"))
            writer.uint32(/* id 2, wireType 0 =*/16).int64(message.timestamp);
        if (message.level != null && Object.hasOwnProperty.call(message, "level"))
            writer.uint32(/* id 3, wireType 0 =*/24).int32(message.level);
        return writer;
    };

    /**
     * Encodes the specified Logging message, length delimited. Does not implicitly {@link Logging.verify|verify} messages.
     * @function encodeDelimited
     * @memberof Logging
     * @static
     * @param {ILogging} message Logging message or plain object to encode
     * @param {$protobuf.Writer} [writer] Writer to encode to
     * @returns {$protobuf.Writer} Writer
     */
    Logging.encodeDelimited = function encodeDelimited(message, writer) {
        return this.encode(message, writer).ldelim();
    };

    /**
     * Decodes a Logging message from the specified reader or buffer.
     * @function decode
     * @memberof Logging
     * @static
     * @param {$protobuf.Reader|Uint8Array} reader Reader or buffer to decode from
     * @param {number} [length] Message length if known beforehand
     * @returns {Logging} Logging
     * @throws {Error} If the payload is not a reader or valid buffer
     * @throws {$protobuf.util.ProtocolError} If required fields are missing
     */
    Logging.decode = function decode(reader, length, error) {
        if (!(reader instanceof $Reader))
            reader = $Reader.create(reader);
        var end = length === undefined ? reader.len : reader.pos + length, message = new $root.Logging();
        while (reader.pos < end) {
            var tag = reader.uint32();
            if (tag === error)
                break;
            switch (tag >>> 3) {
            case 1: {
                    message.message = reader.string();
                    break;
                }
            case 2: {
                    message.timestamp = reader.int64();
                    break;
                }
            case 3: {
                    message.level = reader.int32();
                    break;
                }
            default:
                reader.skipType(tag & 7);
                break;
            }
        }
        return message;
    };

    /**
     * Decodes a Logging message from the specified reader or buffer, length delimited.
     * @function decodeDelimited
     * @memberof Logging
     * @static
     * @param {$protobuf.Reader|Uint8Array} reader Reader or buffer to decode from
     * @returns {Logging} Logging
     * @throws {Error} If the payload is not a reader or valid buffer
     * @throws {$protobuf.util.ProtocolError} If required fields are missing
     */
    Logging.decodeDelimited = function decodeDelimited(reader) {
        if (!(reader instanceof $Reader))
            reader = new $Reader(reader);
        return this.decode(reader, reader.uint32());
    };

    /**
     * Verifies a Logging message.
     * @function verify
     * @memberof Logging
     * @static
     * @param {Object.<string,*>} message Plain object to verify
     * @returns {string|null} `null` if valid, otherwise the reason why it is not
     */
    Logging.verify = function verify(message) {
        if (typeof message !== "object" || message === null)
            return "object expected";
        if (message.message != null && message.hasOwnProperty("message"))
            if (!$util.isString(message.message))
                return "message: string expected";
        if (message.timestamp != null && message.hasOwnProperty("timestamp"))
            if (!$util.isInteger(message.timestamp) && !(message.timestamp && $util.isInteger(message.timestamp.low) && $util.isInteger(message.timestamp.high)))
                return "timestamp: integer|Long expected";
        if (message.level != null && message.hasOwnProperty("level"))
            if (!$util.isInteger(message.level))
                return "level: integer expected";
        return null;
    };

    /**
     * Creates a Logging message from a plain object. Also converts values to their respective internal types.
     * @function fromObject
     * @memberof Logging
     * @static
     * @param {Object.<string,*>} object Plain object
     * @returns {Logging} Logging
     */
    Logging.fromObject = function fromObject(object) {
        if (object instanceof $root.Logging)
            return object;
        var message = new $root.Logging();
        if (object.message != null)
            message.message = String(object.message);
        if (object.timestamp != null)
            if ($util.Long)
                (message.timestamp = $util.Long.fromValue(object.timestamp)).unsigned = false;
            else if (typeof object.timestamp === "string")
                message.timestamp = parseInt(object.timestamp, 10);
            else if (typeof object.timestamp === "number")
                message.timestamp = object.timestamp;
            else if (typeof object.timestamp === "object")
                message.timestamp = new $util.LongBits(object.timestamp.low >>> 0, object.timestamp.high >>> 0).toNumber();
        if (object.level != null)
            message.level = object.level | 0;
        return message;
    };

    /**
     * Creates a plain object from a Logging message. Also converts values to other types if specified.
     * @function toObject
     * @memberof Logging
     * @static
     * @param {Logging} message Logging
     * @param {$protobuf.IConversionOptions} [options] Conversion options
     * @returns {Object.<string,*>} Plain object
     */
    Logging.toObject = function toObject(message, options) {
        if (!options)
            options = {};
        var object = {};
        if (options.defaults) {
            object.message = "";
            if ($util.Long) {
                var long = new $util.Long(0, 0, false);
                object.timestamp = options.longs === String ? long.toString() : options.longs === Number ? long.toNumber() : long;
            } else
                object.timestamp = options.longs === String ? "0" : 0;
            object.level = 0;
        }
        if (message.message != null && message.hasOwnProperty("message"))
            object.message = message.message;
        if (message.timestamp != null && message.hasOwnProperty("timestamp"))
            if (typeof message.timestamp === "number")
                object.timestamp = options.longs === String ? String(message.timestamp) : message.timestamp;
            else
                object.timestamp = options.longs === String ? $util.Long.prototype.toString.call(message.timestamp) : options.longs === Number ? new $util.LongBits(message.timestamp.low >>> 0, message.timestamp.high >>> 0).toNumber() : message.timestamp;
        if (message.level != null && message.hasOwnProperty("level"))
            object.level = message.level;
        return object;
    };

    /**
     * Converts this Logging to JSON.
     * @function toJSON
     * @memberof Logging
     * @instance
     * @returns {Object.<string,*>} JSON object
     */
    Logging.prototype.toJSON = function toJSON() {
        return this.constructor.toObject(this, $protobuf.util.toJSONOptions);
    };

    /**
     * Gets the default type url for Logging
     * @function getTypeUrl
     * @memberof Logging
     * @static
     * @param {string} [typeUrlPrefix] your custom typeUrlPrefix(default "type.googleapis.com")
     * @returns {string} The default type url
     */
    Logging.getTypeUrl = function getTypeUrl(typeUrlPrefix) {
        if (typeUrlPrefix === undefined) {
            typeUrlPrefix = "type.googleapis.com";
        }
        return typeUrlPrefix + "/Logging";
    };

    return Logging;
})();

module.exports = $root;
