#include <Wire.h>

#define MPU_ADDR 0x68

#define SDA_PIN 21
#define SCL_PIN 22

#define PIEZO_PIN 34

#define SAMPLE_INTERVAL_MS 10
#define RECORDING_TIME_MS 3000

const char* phrases[] = {
  "HELLO",
  "YES",
  "NO",
  "I NEED WATER",
  "I NEED HELP"
};

const int NUM_PHRASES = 5;


// ============================================================
// SETUP
// ============================================================

void setup() {

  Serial.begin(115200);

  Wire.begin(SDA_PIN, SCL_PIN);

  analogReadResolution(12);

  // Wake up MPU6050
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(0x6B);
  Wire.write(0x00);

  byte error = Wire.endTransmission();

  delay(500);

  Serial.println();
  Serial.println("ESP32_READY");

  if (error == 0) {
    Serial.println("MPU6050_OK");
  }
  else {
    Serial.println("MPU6050_ERROR");
  }

  Serial.println("SYSTEM_READY");
}


// ============================================================
// READ MPU6050
// ============================================================

bool readMPU6050(
  float &ax,
  float &ay,
  float &az,
  float &gx,
  float &gy,
  float &gz
) {

  Wire.beginTransmission(MPU_ADDR);

  Wire.write(0x3B);

  if (Wire.endTransmission(false) != 0) {
    return false;
  }

  Wire.requestFrom(MPU_ADDR, 14, true);

  if (Wire.available() < 14) {
    return false;
  }

  int16_t accelX =
    Wire.read() << 8 | Wire.read();

  int16_t accelY =
    Wire.read() << 8 | Wire.read();

  int16_t accelZ =
    Wire.read() << 8 | Wire.read();

  // Temperature bytes — not used
  Wire.read();
  Wire.read();

  int16_t gyroX =
    Wire.read() << 8 | Wire.read();

  int16_t gyroY =
    Wire.read() << 8 | Wire.read();

  int16_t gyroZ =
    Wire.read() << 8 | Wire.read();


  // Accelerometer ±2g
  ax = accelX / 16384.0;
  ay = accelY / 16384.0;
  az = accelZ / 16384.0;

  // Gyroscope ±250 deg/s
  gx = gyroX / 131.0;
  gy = gyroY / 131.0;
  gz = gyroZ / 131.0;

  return true;
}


// ============================================================
// COUNTDOWN
// ============================================================

void countdown() {

  Serial.println("COUNTDOWN_3");
  delay(1000);

  Serial.println("COUNTDOWN_2");
  delay(1000);

  Serial.println("COUNTDOWN_1");
  delay(1000);

  Serial.println("RECORDING_START");
}


// ============================================================
// RECORD ONE PHRASE
// ============================================================

void recordPhrase(int phraseNumber) {

  const char* phrase = phrases[phraseNumber];


  // ----------------------------------------------------------
  // Tell Python which phrase is coming
  // ----------------------------------------------------------

  Serial.print("PHRASE_START:");
  Serial.println(phrase);


  // ----------------------------------------------------------
  // Countdown
  // ----------------------------------------------------------

  countdown();


  // ----------------------------------------------------------
  // CSV header
  // ----------------------------------------------------------

  Serial.println(
    "DATA_HEADER"
  );

  Serial.println(
    "phrase,time,ax,ay,az,gx,gy,gz,piezo"
  );


  // ----------------------------------------------------------
  // Recording
  // ----------------------------------------------------------

  unsigned long startTime = millis();

  unsigned long nextSampleTime =
    startTime;


  while (
    millis() - startTime <
    RECORDING_TIME_MS
  ) {

    while (
      millis() <
      nextSampleTime
    ) {

      delayMicroseconds(100);
    }

    nextSampleTime += SAMPLE_INTERVAL_MS;


    // --------------------------------------------------------
    // Read sensors
    // --------------------------------------------------------

    float ax, ay, az;
    float gx, gy, gz;

    bool mpuOK =
      readMPU6050(
        ax,
        ay,
        az,
        gx,
        gy,
        gz
      );


    int piezoValue =
      analogRead(PIEZO_PIN);


    unsigned long timestamp =
      millis() - startTime;


    // --------------------------------------------------------
    // Send data to Python
    // --------------------------------------------------------

    if (mpuOK) {

      Serial.print(phraseNumber + 1);
      Serial.print(",");

      Serial.print(timestamp);
      Serial.print(",");

      Serial.print(ax, 4);
      Serial.print(",");

      Serial.print(ay, 4);
      Serial.print(",");

      Serial.print(az, 4);
      Serial.print(",");

      Serial.print(gx, 4);
      Serial.print(",");

      Serial.print(gy, 4);
      Serial.print(",");

      Serial.print(gz, 4);
      Serial.print(",");

      Serial.println(piezoValue);
    }
  }


  // ----------------------------------------------------------
  // Tell Python recording is finished
  // ----------------------------------------------------------

  Serial.println("RECORDING_END");

  delay(1000);
}


// ============================================================
// MAIN RECORDING SESSION
// ============================================================

void runRecordingSession() {

  Serial.println();
  Serial.println("SESSION_START");


  for (
    int i = 0;
    i < NUM_PHRASES;
    i++
  ) {

    // Give Python/user a little preparation time
    Serial.print("PREPARE:");
    Serial.println(phrases[i]);

    delay(2000);


    // Record phrase
    recordPhrase(i);


    // Short pause between phrases
    delay(1000);
  }


  Serial.println("SESSION_END");

  Serial.println("READY_FOR_NEXT_SESSION");
}


// ============================================================
// LOOP
// ============================================================

void loop() {

  // Wait for Python to send START
  if (Serial.available()) {

    String command =
      Serial.readStringUntil('\n');

    command.trim();


    if (command == "START") {

      runRecordingSession();
    }
  }
}