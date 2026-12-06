# RFID Attendance Management System

A modern, full-featured **RFID Attendance Management System** complete with a real-time responsive web dashboard, interactive hardware terminal simulator, SQLite backend server, and ready-to-flash ESP32 microcontroller firmware.

---

## 🚀 Quick Start Options

You can run this project in either of two ways:

### Option 1: Standalone Web App (Instant, No Setup Required)
Simply open `index.html` in any modern web browser (Google Chrome, Microsoft Edge, Firefox, Brave):
* Features full in-browser persistence using `localStorage`.
* Synthesized realistic hardware beeper sounds via Web Audio API.
* Interactive RFID terminal emulator to test swipes without physical hardware.

### Option 2: Live Server with REST API & Microcontroller Support
Run the included Python backend (uses standard library only — zero `pip install` required):

```powershell
cd C:\Users\abhin\.gemini\antigravity\scratch\rfid-attendance-system
python server.py
```

* **Web Dashboard:** Open [http://localhost:8000](http://localhost:8000)
* **Hardware Scan Endpoint:** `POST http://localhost:8000/api/scan`

---

## 📦 Project Architecture

```
rfid-attendance-system/
├── index.html                 # Modern responsive dashboard & virtual terminal
├── server.py                  # Python backend + REST API + SQLite persistence
├── attendance.db              # Auto-created SQLite database for users & logs
├── firmware/
│   └── esp32_rfid_attendance.ino  # Production ESP32 + RC522 C++ Arduino sketch
└── README.md                  # Documentation and hardware wiring guide
```

---

## ✨ Features

1. **Live Attendance Dashboard:**
   - Real-time stat counters: Total Enrolled, Present Today, On-Time, Late Arrivals, Absent, and Attendance Rate.
   - Live stream of card swipes with color-coded badges (Green `IN`, Indigo `OUT`, Amber `LATE`).
   - Interactive footfall traffic distribution chart (hourly check-ins vs check-outs).
   - Department-wise attendance breakdown (doughnut chart).

2. **Virtual RFID Reader / Simulator:**
   - Visual hardware terminal mockup with animated RF coil sensing area.
   - Audio feedback using Web Audio API (crisp confirmation tone for valid scans, error buzz for rejected cards).
   - Pre-registered cards list for quick 1-click test tapping.
   - Custom UID hex input to test unregistered / unknown cards.
   - Mode toggles: `AUTO (IN/OUT alternate)`, `FORCE IN`, or `FORCE OUT`.

3. **User & Card Enrollment:**
   - Directory with member name, department, role, email, and card UID.
   - Auto-fill UID feature from the last scanned unknown card.
   - Filter and search by name, UID, or department.
   - Add, edit, or delete registered cards.

4. **Attendance Audit Logs & Reports:**
   - Filter logs by status (`IN`, `OUT`, `LATE`), department, and keyword.
   - One-click **Export to CSV** for spreadsheets (Excel, Google Sheets).
   - Print-ready stylesheet for physical reports.

5. **Shift Timing Rules:**
   - Configurable work start time, late cutoff grace period, and closing time.
   - Real-time evaluation of whether a check-in is considered `ON_TIME` or `LATE`.

---

## 🔌 Hardware Setup (ESP32 + MFRC522)

### Wiring Diagram (SPI Mode):
| MFRC522 Pin | ESP32 GPIO | Description |
| :--- | :--- | :--- |
| **3.3V (VCC)** | **3V3** | Power (⚠️ **Never connect to 5V!**) |
| **RST** | **GPIO 22** | Reset |
| **GND** | **GND** | Ground |
| **MISO** | **GPIO 19** | SPI Master In Slave Out |
| **MOSI** | **GPIO 23** | SPI Master Out Slave In |
| **SCK** | **GPIO 18** | SPI Clock |
| **SDA (SS)** | **GPIO 21** | SPI Chip Select |
| **Buzzer (+)** | **GPIO 4** | Positive lead of 5V/3.3V buzzer |
| **LED Green** | **GPIO 2** | Onboard/External Success Indicator |
| **LED Red** | **GPIO 15** | Access Denied / Warning Indicator |

### Microcontroller Firmware:
1. Open `firmware/esp32_rfid_attendance.ino` in the Arduino IDE.
2. Install the **MFRC522** library by GithubCommunity via Arduino Library Manager.
3. Update `WIFI_SSID`, `WIFI_PASSWORD`, and `SERVER_ENDPOINT` (e.g. `http://<YOUR_PC_IP>:8000/api/scan`).
4. Select board **ESP32 Dev Module** and flash!

---

## 📡 REST API Documentation

### 1. RFID Card Scan (Microcontroller Webhook)
* **Endpoint:** `POST /api/scan`
* **Request Body:**
  ```json
  {
    "uid": "E280689A"
  }
  ```
* **Response (200 OK):**
  ```json
  {
    "success": true,
    "registered": true,
    "uid": "E280689A",
    "user": { "name": "Sarah Jenkins", "department": "Engineering" },
    "scan_type": "IN",
    "status": "ON_TIME",
    "timestamp": "2026-11-22 09:15:30"
  }
  ```

### 2. User Management
* `GET /api/users` - Fetch list of registered users.
* `POST /api/users` - Register a new user (`{ "uid", "name", "email", "department", "role" }`).
* `DELETE /api/users/<uid>` - Unregister a card.

### 3. Attendance Logs
* `GET /api/attendance?date=YYYY-MM-DD` - Fetch attendance logs for a specific day or `date=all`.
* `GET /api/stats` - Fetch real-time metrics and department breakdown.
