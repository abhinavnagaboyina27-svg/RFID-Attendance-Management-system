/*
 * ============================================================================
 * RFID Attendance Management System - ESP32 Firmware
 * Hardware: ESP32 DevKit V1 + RC522 (MFRC522) RFID Reader + Buzzer + LED
 * ============================================================================
 *
 * WIRING DIAGRAM (ESP32 to MFRC522):
 * -------------------------------------------------------------
 *  MFRC522 Pin  | ESP32 GPIO Pin | Description
 * -------------------------------------------------------------
 *  3.3V         | 3V3            | Power (DO NOT connect to 5V!)
 *  RST          | GPIO 22        | Reset
 *  GND          | GND            | Ground
 *  MISO         | GPIO 19        | SPI Master In Slave Out
 *  MOSI         | GPIO 23        | SPI Master Out Slave In
 *  SCK          | GPIO 18        | SPI Clock
 *  SDA (SS)     | GPIO 21        | SPI Slave Select / Chip Select
 * -------------------------------------------------------------
 *  Buzzer (+)   | GPIO 4         | Active/Passive Buzzer for Audio Beeps
 *  Buzzer (-)   | GND            |
 *  Green LED    | GPIO 2         | Success Indicator (Onboard LED or external)
 *  Red LED      | GPIO 15        | Denied / Error Indicator
 * -------------------------------------------------------------
 */

#include <WiFi.h>
#include <HTTPClient.h>
#include <SPI.h>
#include <MFRC522.h>

// --- NETWORK CONFIGURATION ---
const char* WIFI_SSID     = "YOUR_WIFI_NAME";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";

// Replace with your computer's local LAN IP (e.g., run 'ipconfig' on Windows)
const char* SERVER_ENDPOINT = "http://192.168.1.100:8000/api/scan";

// --- PIN DEFINITIONS ---
#define SS_PIN     21
#define RST_PIN    22
#define BUZZER_PIN  4
#define LED_GREEN   2
#define LED_RED    15

MFRC522 mfrc522(SS_PIN, RST_PIN);

void setup() {
  Serial.begin(115200);
  delay(1000);
  Serial.println("\n--- Initializing RFID Attendance Terminal ---");

  // Initialize Pins
  pinMode(BUZZER_PIN, OUTPUT);
  pinMode(LED_GREEN, OUTPUT);
  pinMode(LED_RED, OUTPUT);
  digitalWrite(BUZZER_PIN, LOW);
  digitalWrite(LED_GREEN, LOW);
  digitalWrite(LED_RED, LOW);

  // Initialize SPI & MFRC522
  SPI.begin();
  mfrc522.PCD_Init();
  delay(50);
  mfrc522.PCD_DumpVersionToSerial();

  // Connect to Wi-Fi
  Serial.print("Connecting to Wi-Fi SSID: ");
  Serial.println(WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  while (WiFi.status() != WL_CONNECTED) {
    digitalWrite(LED_RED, HIGH);
    delay(250);
    digitalWrite(LED_RED, LOW);
    delay(250);
    Serial.print(".");
  }

  Serial.println("\n[OK] Wi-Fi Connected!");
  Serial.print("ESP32 IP Address: ");
  Serial.println(WiFi.localIP());

  // Startup audio indicator (2 short beeps)
  beep(80);
  delay(80);
  beep(80);
  digitalWrite(LED_GREEN, HIGH);
  delay(400);
  digitalWrite(LED_GREEN, LOW);

  Serial.println("System Ready. Please present an RFID card to the reader...\n");
}

void loop() {
  // Check if a new card is present
  if (!mfrc522.PICC_IsNewCardPresent() || !mfrc522.PICC_ReadCardSerial()) {
    delay(50);
    return;
  }

  // Format Card UID as Hex string (e.g. "E280689A")
  String uidString = "";
  for (byte i = 0; i < mfrc522.uid.size; i++) {
    if (mfrc522.uid.uidByte[i] < 0x10) {
      uidString += "0";
    }
    uidString += String(mfrc522.uid.uidByte[i], HEX);
  }
  uidString.toUpperCase();

  Serial.println("----------------------------------------");
  Serial.print("[CARD DETECTED] UID: ");
  Serial.println(uidString);

  // Send UID to Backend Server
  sendAttendanceScan(uidString);

  // Halt card communication and clear crypto state
  mfrc522.PICC_HaltA();
  mfrc522.PCD_StopCrypto1();

  // Debounce cooldown so the same card isn't registered repeatedly
  delay(2000);
}

void sendAttendanceScan(String cardUid) {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("[ERROR] Wi-Fi Disconnected. Reconnecting...");
    WiFi.reconnect();
    errorAlert();
    return;
  }

  HTTPClient http;
  http.begin(SERVER_ENDPOINT);
  http.addHeader("Content-Type", "application/json");

  // Construct JSON body
  String jsonBody = "{\"uid\":\"" + cardUid + "\"}";

  Serial.print("Sending POST request to: ");
  Serial.println(SERVER_ENDPOINT);
  int httpResponseCode = http.POST(jsonBody);

  if (httpResponseCode > 0) {
    String response = http.getString();
    Serial.print("Response Code: ");
    Serial.println(httpResponseCode);
    Serial.println("Response Payload: " + response);

    if (httpResponseCode == 200) {
      // Authorized & logged
      successAlert();
    } else {
      // Unregistered card or warning (404, 400)
      deniedAlert();
    }
  } else {
    Serial.print("[HTTP ERROR] Failed to connect. Code: ");
    Serial.println(httpResponseCode);
    errorAlert();
  }

  http.end();
}

// Visual & Audio Indicator Helpers
void beep(int durationMs) {
  digitalWrite(BUZZER_PIN, HIGH);
  delay(durationMs);
  digitalWrite(BUZZER_PIN, LOW);
}

void successAlert() {
  digitalWrite(LED_GREEN, HIGH);
  beep(150); // Crisp single confirmation beep
  digitalWrite(LED_GREEN, LOW);
}

void deniedAlert() {
  digitalWrite(LED_RED, HIGH);
  for (int i = 0; i < 2; i++) {
    beep(80);
    delay(80);
  }
  digitalWrite(LED_RED, LOW);
}

void errorAlert() {
  digitalWrite(LED_RED, HIGH);
  for (int i = 0; i < 3; i++) {
    beep(50);
    delay(50);
  }
  digitalWrite(LED_RED, LOW);
}
