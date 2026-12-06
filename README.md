# RFID Attendance Management System

An automated **RFID Attendance Management System** featuring a responsive web dashboard, an interactive virtual gate scanner, a zero-dependency Python + SQLite backend API, and ESP32 (`MFRC522`) microcontroller firmware.

Designed to track **81 enrolled students** (Roll Numbers `2025DAMBT11059` to `2025DAMBT11139` across **Section A** and **Section B**) with real-time check-in/check-out logging, late-arrival detection, analytics charts, and exportable attendance reports.

---

## ✨ Key Features

- **Live Attendance Dashboard:** Real-time counters for Class Strength (`81`), Present Today, On-Time Entry, Late Arrivals, Absent/Pending, and Total Gate Swipes, plus a live activity feed.
- **Interactive Virtual Gate Scanner:** Test card swipes directly in the browser without hardware—accepts an RFID Hex UID (e.g., `E28011059`), full Roll Number (`2025DAMBT11059`), or 5-digit suffix (`11059`), with `AUTO (IN/OUT)`, `FORCE IN`, and `FORCE OUT` modes.
- **Synthesized Audio & Visual Feedback:** Built-in Web Audio API buzzer tones (confirmation chime vs. error buzz) and terminal OLED/LED status simulation.
- **Class Roster & Filtering:** Searchable directory of all 81 students (`2025DAMBT11059`–`2025DAMBT11139`) with filters for Section A/B and attendance status (`Present`, `Late`, `Absent`).
- **Analytics & Reports:** Hourly check-in/check-out traffic bar chart and Section A vs. Section B turnout doughnut chart (powered by Chart.js), one-click **CSV Export**, and a **Print-Ready** attendance sheet.
- **Dual Persistence Mode:** Works **100% standalone** in the browser via `localStorage` (ideal for GitHub Pages / Netlify) or connected to the local Python + SQLite backend (`server.py`).
- **Configurable Shift Timings:** Customize start time, late grace cutoff (`09:30` default), and closing time.

---

## 📂 Project Structure

```text
├── index.html                        # Web dashboard, virtual RFID terminal, charts & roster UI
├── assets.js                         # Preloaded 81-student roster & embedded fallback images
├── students.json                     # Student dataset (2025DAMBT11059 to 2025DAMBT11139)
├── server.py                         # Zero-dependency Python REST API & SQLite backend
├── generate_data.py                  # Script to regenerate students.json and assets.js
├── firmware/
│   └── esp32_rfid_attendance.ino     # ESP32 + MFRC522 Arduino sketch
├── assets/                           # Campus background & logo images
└── .gitignore                        # Ignores local cache and runtime SQLite DB
```

---

## 🚀 How to Run This Project

### Option 1: View Online via GitHub Pages (Recommended for Sharing)
Since `index.html` runs completely in the browser with `localStorage` fallback, you can host it directly from GitHub:
1. Open your repository on GitHub and go to **Settings → Pages**.
2. Under **Build and deployment**, select **Deploy from a branch**, choose `main` (and `/ (root)`), and click **Save**.
3. Open the generated GitHub Pages URL in any browser to use the dashboard and virtual scanner immediately.

### Option 2: Download & Open in Browser (No Installation Required)
1. Clone or download this repository as a ZIP and extract it.
2. Open `index.html` in any modern browser (Chrome, Edge, Firefox, Safari).

### Option 3: Run Locally with Python Backend + Hardware API
To test the SQLite database (`attendance.db`) and connect a physical ESP32 reader, run the included Python server on your own machine (uses Python's standard library—no `pip install` needed):

```bash
git clone <your-repository-url>
cd <repository-folder>
python server.py
```

Once running on your machine, open **`http://localhost:8000`** in your browser.

---

## 🔌 Hardware Setup (ESP32 + MFRC522)

### Wiring (SPI Interface)

| MFRC522 Pin | ESP32 GPIO | Notes |
| :--- | :--- | :--- |
| **3.3V** | **3V3** | Power (**do not connect to 5V**) |
| **RST** | **GPIO 22** | Reset |
| **GND** | **GND** | Ground |
| **MISO** | **GPIO 19** | SPI Master In Slave Out |
| **MOSI** | **GPIO 23** | SPI Master Out Slave In |
| **SCK** | **GPIO 18** | SPI Clock |
| **SDA (SS)** | **GPIO 21** | SPI Chip Select |
| **Buzzer (+)** | **GPIO 4** | Audio feedback buzzer |
| **Green LED** | **GPIO 2** | Scan accepted indicator |
| **Red LED** | **GPIO 15** | Access denied / error indicator |

### Flashing the Firmware
1. Open `firmware/esp32_rfid_attendance.ino` in the **Arduino IDE**.
2. Install the **MFRC522** library from the Arduino Library Manager.
3. Update `WIFI_SSID`, `WIFI_PASSWORD`, and `SERVER_ENDPOINT` (using the local IP address of the PC running `server.py`, e.g. `http://<YOUR_PC_LAN_IP>:8000/api/scan`).
4. Select **ESP32 Dev Module** and upload the sketch.

---

## 📡 Backend REST API Reference

When `server.py` is running locally, the following endpoints are available:

| Method & Endpoint | Description |
| :--- | :--- |
| `POST /api/scan` | Logs a scan using `uid`, `rfid`, or `roll` (auto-toggles `IN`/`OUT` and evaluates `ON_TIME`/`LATE`). |
| `GET /api/users` | Returns all 81 enrolled students ordered by roll number (`GET /api/students` is also supported). |
| `GET /api/attendance` | Returns attendance logs (supports `?date=YYYY-MM-DD` or `?date=all`). |
| `GET /api/stats` | Returns live attendance totals, turnout percentage, and Section A/B counts. |
| `GET /api/settings` | Returns configured timing rules. |
| `POST /api/clear_logs` | Clears recorded attendance logs in SQLite. |

### Example Scan Request (`POST /api/scan`)
```json
{
  "uid": "E28011059"
}
```
*(You can also send `"roll": "2025DAMBT11059"` or `"force_type": "IN"` / `"OUT"`.)*

---

## 🛠️ Tech Stack

- **Frontend:** HTML5, Tailwind CSS, JavaScript (ES6+), Chart.js, FontAwesome, Web Audio API, LocalStorage
- **Backend:** Python (`http.server`, `sqlite3`, `json`)
- **Hardware / Firmware:** ESP32, MFRC522 RFID Reader (`WiFi.h`, `HTTPClient.h`, `SPI.h`, `MFRC522.h`)
