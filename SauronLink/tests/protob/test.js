// Note this should be pasted into the main.js to test, and needs imports

console.log("=== Protobuf self-test start ===");

// ---- TELEMETRICS TEST ----
const telemInput = {
  batteryLevel: 87.5,
  dribblerSpeed: 1200.0,
  lineSensorValues: Uint8Array.from([0b10101010]),
  overallDirection: 183.4,
  imuYaw: -12.75,
};

const telemErr = Telemetrics.verify(telemInput);
if (telemErr) {
  throw new Error("Telemetrics verify failed: " + telemErr);
}

const telemEncoded = Telemetrics.encode(
  Telemetrics.create(telemInput)
).finish();

const telemDecoded = Telemetrics.decode(telemEncoded);
const telemObj = Telemetrics.toObject(telemDecoded, {
  defaults: true,
  arrays: true,
});

console.log("Telemetrics input:", telemInput);
console.log("Telemetrics decoded:", telemObj);

// ---- LOGGING TEST ----
const logInput = {
  message: "Robot boot sequence complete",
  timestamp: Date.now(),
  level: 2,
};

const logErr = Logging.verify(logInput);
if (logErr) {
  throw new Error("Logging verify failed: " + logErr);
}

const logEncoded = Logging.encode(
  Logging.create(logInput)
).finish();

const logDecoded = Logging.decode(logEncoded);
const logObj = Logging.toObject(logDecoded, {
  defaults: true,
});

console.log("Logging input:", logInput);
console.log("Logging decoded:", logObj);

console.log("=== Protobuf self-test OK ===");
