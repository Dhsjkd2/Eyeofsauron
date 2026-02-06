import * as $protobuf from "protobufjs";
import Long = require("long");
/** Properties of a Telemetrics. */
export interface ITelemetrics {

    /** Telemetrics batteryLevel */
    batteryLevel?: (number|null);

    /** Telemetrics dribblerSpeed */
    dribblerSpeed?: (number|null);

    /** Telemetrics lineSensorValues */
    lineSensorValues?: (Uint8Array|null);

    /** Telemetrics overallDirection */
    overallDirection?: (number|null);

    /** Telemetrics imuYaw */
    imuYaw?: (number|null);
}

/** Represents a Telemetrics. */
export class Telemetrics implements ITelemetrics {

    /**
     * Constructs a new Telemetrics.
     * @param [properties] Properties to set
     */
    constructor(properties?: ITelemetrics);

    /** Telemetrics batteryLevel. */
    public batteryLevel: number;

    /** Telemetrics dribblerSpeed. */
    public dribblerSpeed: number;

    /** Telemetrics lineSensorValues. */
    public lineSensorValues: Uint8Array;

    /** Telemetrics overallDirection. */
    public overallDirection: number;

    /** Telemetrics imuYaw. */
    public imuYaw: number;

    /**
     * Creates a new Telemetrics instance using the specified properties.
     * @param [properties] Properties to set
     * @returns Telemetrics instance
     */
    public static create(properties?: ITelemetrics): Telemetrics;

    /**
     * Encodes the specified Telemetrics message. Does not implicitly {@link Telemetrics.verify|verify} messages.
     * @param message Telemetrics message or plain object to encode
     * @param [writer] Writer to encode to
     * @returns Writer
     */
    public static encode(message: ITelemetrics, writer?: $protobuf.Writer): $protobuf.Writer;

    /**
     * Encodes the specified Telemetrics message, length delimited. Does not implicitly {@link Telemetrics.verify|verify} messages.
     * @param message Telemetrics message or plain object to encode
     * @param [writer] Writer to encode to
     * @returns Writer
     */
    public static encodeDelimited(message: ITelemetrics, writer?: $protobuf.Writer): $protobuf.Writer;

    /**
     * Decodes a Telemetrics message from the specified reader or buffer.
     * @param reader Reader or buffer to decode from
     * @param [length] Message length if known beforehand
     * @returns Telemetrics
     * @throws {Error} If the payload is not a reader or valid buffer
     * @throws {$protobuf.util.ProtocolError} If required fields are missing
     */
    public static decode(reader: ($protobuf.Reader|Uint8Array), length?: number): Telemetrics;

    /**
     * Decodes a Telemetrics message from the specified reader or buffer, length delimited.
     * @param reader Reader or buffer to decode from
     * @returns Telemetrics
     * @throws {Error} If the payload is not a reader or valid buffer
     * @throws {$protobuf.util.ProtocolError} If required fields are missing
     */
    public static decodeDelimited(reader: ($protobuf.Reader|Uint8Array)): Telemetrics;

    /**
     * Verifies a Telemetrics message.
     * @param message Plain object to verify
     * @returns `null` if valid, otherwise the reason why it is not
     */
    public static verify(message: { [k: string]: any }): (string|null);

    /**
     * Creates a Telemetrics message from a plain object. Also converts values to their respective internal types.
     * @param object Plain object
     * @returns Telemetrics
     */
    public static fromObject(object: { [k: string]: any }): Telemetrics;

    /**
     * Creates a plain object from a Telemetrics message. Also converts values to other types if specified.
     * @param message Telemetrics
     * @param [options] Conversion options
     * @returns Plain object
     */
    public static toObject(message: Telemetrics, options?: $protobuf.IConversionOptions): { [k: string]: any };

    /**
     * Converts this Telemetrics to JSON.
     * @returns JSON object
     */
    public toJSON(): { [k: string]: any };

    /**
     * Gets the default type url for Telemetrics
     * @param [typeUrlPrefix] your custom typeUrlPrefix(default "type.googleapis.com")
     * @returns The default type url
     */
    public static getTypeUrl(typeUrlPrefix?: string): string;
}

/** Properties of a Logging. */
export interface ILogging {

    /** Logging message */
    message?: (string|null);

    /** Logging timestamp */
    timestamp?: (number|Long|null);

    /** Logging level */
    level?: (number|null);
}

/** Represents a Logging. */
export class Logging implements ILogging {

    /**
     * Constructs a new Logging.
     * @param [properties] Properties to set
     */
    constructor(properties?: ILogging);

    /** Logging message. */
    public message: string;

    /** Logging timestamp. */
    public timestamp: (number|Long);

    /** Logging level. */
    public level: number;

    /**
     * Creates a new Logging instance using the specified properties.
     * @param [properties] Properties to set
     * @returns Logging instance
     */
    public static create(properties?: ILogging): Logging;

    /**
     * Encodes the specified Logging message. Does not implicitly {@link Logging.verify|verify} messages.
     * @param message Logging message or plain object to encode
     * @param [writer] Writer to encode to
     * @returns Writer
     */
    public static encode(message: ILogging, writer?: $protobuf.Writer): $protobuf.Writer;

    /**
     * Encodes the specified Logging message, length delimited. Does not implicitly {@link Logging.verify|verify} messages.
     * @param message Logging message or plain object to encode
     * @param [writer] Writer to encode to
     * @returns Writer
     */
    public static encodeDelimited(message: ILogging, writer?: $protobuf.Writer): $protobuf.Writer;

    /**
     * Decodes a Logging message from the specified reader or buffer.
     * @param reader Reader or buffer to decode from
     * @param [length] Message length if known beforehand
     * @returns Logging
     * @throws {Error} If the payload is not a reader or valid buffer
     * @throws {$protobuf.util.ProtocolError} If required fields are missing
     */
    public static decode(reader: ($protobuf.Reader|Uint8Array), length?: number): Logging;

    /**
     * Decodes a Logging message from the specified reader or buffer, length delimited.
     * @param reader Reader or buffer to decode from
     * @returns Logging
     * @throws {Error} If the payload is not a reader or valid buffer
     * @throws {$protobuf.util.ProtocolError} If required fields are missing
     */
    public static decodeDelimited(reader: ($protobuf.Reader|Uint8Array)): Logging;

    /**
     * Verifies a Logging message.
     * @param message Plain object to verify
     * @returns `null` if valid, otherwise the reason why it is not
     */
    public static verify(message: { [k: string]: any }): (string|null);

    /**
     * Creates a Logging message from a plain object. Also converts values to their respective internal types.
     * @param object Plain object
     * @returns Logging
     */
    public static fromObject(object: { [k: string]: any }): Logging;

    /**
     * Creates a plain object from a Logging message. Also converts values to other types if specified.
     * @param message Logging
     * @param [options] Conversion options
     * @returns Plain object
     */
    public static toObject(message: Logging, options?: $protobuf.IConversionOptions): { [k: string]: any };

    /**
     * Converts this Logging to JSON.
     * @returns JSON object
     */
    public toJSON(): { [k: string]: any };

    /**
     * Gets the default type url for Logging
     * @param [typeUrlPrefix] your custom typeUrlPrefix(default "type.googleapis.com")
     * @returns The default type url
     */
    public static getTypeUrl(typeUrlPrefix?: string): string;
}
