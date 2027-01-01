#include <Servo.h>

Servo arm_1;
const int TEMP_PIN = A0;      // Thermistor for "fever"
const int STRESS_PIN = A1;    // Current sensor for "pain"
const int BATT_PIN = A2;      // Battery level for "hunger"

void setup() {
  Serial.begin(9600);
  arm_1.attach(9);
  pinMode(13, OUTPUT); // Status LED
}

void loop() {
  // 1. Check Sensory Inputs
  int rawTemp = analogRead(TEMP_PIN);
  int rawStress = analogRead(STRESS_PIN);
  int rawBatt = analogRead(BATT_PIN);

  // 2. Report to Akasha Mind (JSON format)
  // This is what the proprioception_mod.py reads
  Serial.print("{\"status\":\"ok\", \"temp\":");
  Serial.print(map(rawTemp, 0, 1023, 0, 100));
  Serial.print(", \"load\":");
  Serial.print(rawStress / 1023.0); 
  Serial.print(", \"battery\":");
  Serial.print(map(rawBatt, 0, 1023, 0, 100));
  Serial.println("}");

  // 3. Listen for Motor Cortex Commands
  if (Serial.available() > 0) {
    String cmd = Serial.readStringUntil('\n');
    if (cmd == "MOVE_ARM_EXTEND") {
      arm_1.write(160);
      digitalWrite(13, HIGH);
    } else if (cmd == "MOVE_ARM_IDLE") {
      arm_1.write(90);
      digitalWrite(13, LOW);
    }
  }
  
  delay(500); // 2Hz Heartbeat
}