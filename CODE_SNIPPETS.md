# Source Code Snippets — RFID Attendance Management System

A clean reference collection of the core code snippets from each component of the project (Frontend, Backend, Database, Firmware, and Data Generator).

---

## 1. Frontend Theme & Campus Background (`index.html`)

Configures the custom coral palette (`#e77e69`) in Tailwind CSS and the full-page background layer.

```html
<script>
  tailwind.config = {
    darkMode: 'class',
    theme: {
      extend: {
        fontFamily: {
          sans: ['"Plus Jakarta Sans"', 'sans-serif'],
          mono: ['"JetBrains Mono"', 'monospace'],
        },
        colors: {
          vvit: {
            50: '#fdf6f4',
            100: '#fbece7',
            200: '#f8d9d1',
            300: '#f1b8aa',
            400: '#e9917d',
            500: '#e77e69', /* Exact Logo Coral */
            600: '#d75a42',
            700: '#b4442e',
            800: '#943b29',
            900: '#7a3426',
            950: '#421710',
          }
        }
      }
    }
  }
</script>

<!-- Full-Page Campus Background -->
<div id="fullPageCampusBg" class="fixed inset-0 z-[-1] pointer-events-none overflow-hidden no-print">
  <img id="campusFullBgImg" src="assets/campus.jpg" alt="VVIT University Campus Background"
       class="w-full h-full object-cover object-center filter contrast-[1.05] brightness-[1.0] transition-all duration-700"
       onerror="this.onerror=null; if(typeof CAMPUS_IMG_B64 !== 'undefined') this.src=CAMPUS_IMG_B64;">
  <div id="bgOverlayTint" class="absolute inset-0 bg-gradient-to-b from-white/20 via-white/30 to-white/45 transition-all duration-300"></div>
</div>
```

---

## 2. Frontend RFID / Roll Number Scan Logic (`index.html`)

Matches an input against RFID UID, full Roll Number, or 5-digit suffix; sends to `/api/scan` when `server.py` is running, or falls back to `localStorage` in standalone mode.

```javascript
async function triggerCardScan(identifier) {
  identifier = String(identifier).trim().toUpperCase();
  const now = new Date();
  const todayStr = now.toISOString().split('T')[0];
  const timeStr = now.toTimeString().split(' ')[0].substring(0, 5);
  const fullTimestamp = `${todayStr} ${now.toTimeString().split(' ')[0]}`;

  if (appState.isBackendConnected) {
    try {
      const res = await fetch('/api/scan', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          uid: identifier,
          force_type: appState.scanMode === 'AUTO' ? null : appState.scanMode
        })
      });
      const data = await res.json();
      if (res.ok && data.success) {
        handleScanSuccess(data.user, data.scan_type, data.status, identifier);
      } else {
        handleScanFailure(identifier, data.message || "Unregistered Student");
      }
      await syncFromBackend();
      renderAll();
      return;
    } catch (e) {
      console.warn("Backend error, falling back to local mode:", e);
    }
  }

  const student = appState.students.find(s =>
    s.uid === identifier ||
    s.roll.toUpperCase() === identifier ||
    s.roll.endsWith(identifier)
  );

  if (!student) {
    handleScanFailure(identifier, "Unregistered Card / Roll No.");
    return;
  }

  let scanType = "IN";
  if (appState.scanMode !== 'AUTO') {
    scanType = appState.scanMode;
  } else {
    const studentTodayLogs = appState.logs.filter(l => l.roll === student.roll && l.date_str === todayStr);
    if (studentTodayLogs.length > 0) {
      const lastLog = studentTodayLogs[0];
      scanType = lastLog.scan_type === "IN" ? "OUT" : "IN";
    }
  }

  let status = "REGULAR";
  if (scanType === "IN") {
    const lateThreshold = appState.settings.late_cutoff || "09:30";
    status = timeStr > lateThreshold ? "LATE" : "ON_TIME";
  }

  const newLog = {
    roll: student.roll,
    uid: student.uid,
    user_name: student.name,
    department: student.department,
    section: student.section,
    scan_type: scanType,
    status: status,
    timestamp: fullTimestamp,
    date_str: todayStr
  };

  appState.logs.unshift(newLog);
  saveLocal();
  handleScanSuccess(student, scanType, status, identifier);
  renderAll();
}
```

---

## 3. Web Audio API Hardware Buzzer (`index.html`)

Generates realistic confirmation chimes and error buzzes directly in the browser without external audio files.

```javascript
const audioCtx = new (window.AudioContext || window.webkitAudioContext)();

function playBuzzer(isSuccess) {
  if (!document.getElementById('soundToggle').checked) return;
  if (audioCtx.state === 'suspended') audioCtx.resume();

  if (isSuccess) {
    const osc = audioCtx.createOscillator();
    const gain = audioCtx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(880, audioCtx.currentTime);
    osc.frequency.exponentialRampToValueAtTime(1760, audioCtx.currentTime + 0.12);
    gain.gain.setValueAtTime(0.2, audioCtx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.01, audioCtx.currentTime + 0.15);
    osc.connect(gain);
    gain.connect(audioCtx.destination);
    osc.start();
    osc.stop(audioCtx.currentTime + 0.15);
  } else {
    const osc = audioCtx.createOscillator();
    const gain = audioCtx.createGain();
    osc.type = 'sawtooth';
    osc.frequency.setValueAtTime(220, audioCtx.currentTime);
    gain.gain.setValueAtTime(0.25, audioCtx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.01, audioCtx.currentTime + 0.3);
    osc.connect(gain);
    gain.connect(audioCtx.destination);
    osc.start();
    osc.stop(audioCtx.currentTime + 0.3);
  }
}
```

---

## 4. Chart.js Live Analytics (`index.html`)

Updates the hourly check-in/check-out bar chart and Section A vs. Section B doughnut chart dynamically from today's logs.

```javascript
function updateCharts() {
  if (!trafficChartInstance || !sectionChartInstance) return;
  const todayStr = new Date().toISOString().split('T')[0];
  const todayLogs = appState.logs.filter(l => l.date_str === todayStr);

  const inCounts = new Array(9).fill(0);
  const outCounts = new Array(9).fill(0);

  todayLogs.forEach(log => {
    try {
      const hour = parseInt(log.timestamp.split(' ')[1].split(':')[0], 10);
      const index = hour - 8;
      if (index >= 0 && index < 9) {
        if (log.scan_type === 'IN') inCounts[index]++;
        else outCounts[index]++;
      }
    } catch(e) {}
  });

  trafficChartInstance.data.datasets[0].data = inCounts;
  trafficChartInstance.data.datasets[1].data = outCounts;
  trafficChartInstance.update();

  const secA_present = new Set(todayLogs.filter(l => l.scan_type === 'IN' && l.section === 'Section A').map(l => l.roll)).size;
  const secB_present = new Set(todayLogs.filter(l => l.scan_type === 'IN' && l.section === 'Section B').map(l => l.roll)).size;
  const totalPresent = secA_present + secB_present;
  const totalAbsent = Math.max(0, 81 - totalPresent);

  sectionChartInstance.data.datasets[0].data = [secA_present, secB_present, totalAbsent];
  sectionChartInstance.update();
}
```

---

## 5. CSV Report Export (`index.html`)

Exports all recorded attendance logs to a downloadable `.csv` spreadsheet.

```javascript
function exportLogsToCSV() {
  if (appState.logs.length === 0) {
    showToast("No attendance logs to export", "warning");
    return;
  }
  const headers = ["Timestamp", "Date", "Roll Number", "Student Name", "Branch", "Section", "Scan Type", "Status"];
  const rows = appState.logs.map(l => [
    `"${l.timestamp}"`,
    `"${l.date_str}"`,
    `"${l.roll}"`,
    `"${l.user_name || ''}"`,
    `"${l.department || 'DAMBT'}"`,
    `"${l.section || ''}"`,
    `"${l.scan_type}"`,
    `"${l.status}"`
  ]);

  const csvContent = "data:text/csv;charset=utf-8," + [headers.join(","), ...rows.map(e => e.join(","))].join("\n");
  const encodedUri = encodeURI(csvContent);
  const link = document.createElement("a");
  link.setAttribute("href", encodedUri);
  link.setAttribute("download", `VVIT_DAMBT_Attendance_${new Date().toISOString().split('T')[0]}.csv`);
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  showToast("VVIT DAMBT Attendance CSV downloaded", "success");
}
```

---

## 6. SQLite Database Schema (`server.py`)

Creates the `users`, `attendance`, and `settings` tables using Python's built-in `sqlite3` module.

```python
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    roll TEXT UNIQUE NOT NULL,
    uid TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    email TEXT,
    department TEXT DEFAULT 'DAMBT',
    section TEXT DEFAULT 'Section A',
    role TEXT DEFAULT 'Student',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS attendance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    roll TEXT NOT NULL,
    uid TEXT NOT NULL,
    user_name TEXT,
    department TEXT,
    section TEXT,
    scan_type TEXT NOT NULL, /* IN or OUT */
    status TEXT NOT NULL,    /* ON_TIME, LATE, REGULAR */
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    date_str TEXT NOT NULL
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
)
""")
```

---

## 7. Python REST API Scan Handler (`server.py`)

Processes `POST /api/scan` calls from both the web frontend and ESP32 microcontrollers.

```python
if path == "/api/scan":
    # Accepts UID OR Roll Number! (e.g. "E28011059" or "2025DAMBT11059" or "11059")
    identifier = payload.get("uid") or payload.get("rfid") or payload.get("roll")
    if not identifier:
        return self.send_json({"success": False, "message": "Missing RFID UID or Roll Number"}, 400)

    identifier = str(identifier).strip().upper()
    now = datetime.datetime.now()
    today_str = now.date().isoformat()
    time_now_str = now.strftime("%H:%M")
    timestamp_str = now.strftime("%Y-%m-%d %H:%M:%S")

    conn = get_db()
    cursor = conn.cursor()

    # Search by UID, full Roll Number, or short 5-digit roll suffix
    user = cursor.execute("""
        SELECT * FROM users 
        WHERE uid = ? OR roll = ? OR roll LIKE ?
    """, (identifier, identifier, f"%{identifier}")).fetchone()

    if not user:
        conn.close()
        return self.send_json({
            "success": False,
            "registered": False,
            "identifier": identifier,
            "message": f"Card UID / Roll [{identifier}] not registered in VVIT roster"
        }, 404)

    user = dict(user)
    roll = user["roll"]
    uid = user["uid"]
    name = user["name"]
    department = user["department"]
    section = user["section"]

    last_scan = cursor.execute("""
        SELECT scan_type FROM attendance 
        WHERE roll = ? AND date_str = ? 
        ORDER BY timestamp DESC LIMIT 1
    """, (roll, today_str)).fetchone()

    force_type = payload.get("force_type")
    if force_type in ["IN", "OUT"]:
        scan_type = force_type
    else:
        scan_type = "OUT" if (last_scan and last_scan["scan_type"] == "IN") else "IN"

    status = "REGULAR"
    if scan_type == "IN":
        settings = {row['key']: row['value'] for row in cursor.execute("SELECT * FROM settings").fetchall()}
        late_cutoff = settings.get("late_cutoff", "09:30")
        status = "LATE" if time_now_str > late_cutoff else "ON_TIME"

    cursor.execute("""
        INSERT INTO attendance (roll, uid, user_name, department, section, scan_type, status, timestamp, date_str)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (roll, uid, name, department, section, scan_type, status, timestamp_str, today_str))

    conn.commit()
    conn.close()

    return self.send_json({
        "success": True,
        "registered": True,
        "user": user,
        "scan_type": scan_type,
        "status": status,
        "timestamp": timestamp_str,
        "message": f"Welcome {name} ({roll})! Attendance logged: {scan_type} ({status})" if scan_type == "IN" else f"Goodbye {name} ({roll})! Checked OUT."
    })
```

---

## 8. ESP32 + MFRC522 Firmware (`firmware/esp32_rfid_attendance.ino`)

Reads the RFID tag UID via SPI, posts JSON to the Python server over Wi-Fi, and drives the buzzer and status LEDs.

```cpp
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

  sendAttendanceScan(uidString);

  mfrc522.PICC_HaltA();
  mfrc522.PCD_StopCrypto1();
  delay(2000);
}

void sendAttendanceScan(String cardUid) {
  if (WiFi.status() != WL_CONNECTED) {
    WiFi.reconnect();
    errorAlert();
    return;
  }

  HTTPClient http;
  http.begin(SERVER_ENDPOINT);
  http.addHeader("Content-Type", "application/json");

  String jsonBody = "{\"uid\":\"" + cardUid + "\"}";
  int httpResponseCode = http.POST(jsonBody);

  if (httpResponseCode > 0) {
    if (httpResponseCode == 200) {
      successAlert();
    } else {
      deniedAlert();
    }
  } else {
    errorAlert();
  }

  http.end();
}
```

---

## 9. Student Roster Generator (`generate_data.py`)

Generates the 81 student records (`2025DAMBT11059` to `2025DAMBT11139`) across Sections A & B and writes `students.json` and `assets.js`.

```python
students = []
for i in range(11059, 11140):
    idx = i - 11059
    first = first_names[idx % len(first_names)]
    last = last_names[(idx * 3 + 7) % len(last_names)]
    full_name = first if any(x in first for x in ['Reddy', 'Chowdary', 'Varma', 'Naidu']) else f"{first} {last}"
    roll = f"2025DAMBT{i}"
    uid = f"E280{i}"
    email = f"{roll.lower()}@vvit.net"
    sec = "Section A" if i <= 11099 else "Section B"
    students.append({
        "roll": roll,
        "uid": uid,
        "name": full_name,
        "email": email,
        "department": "DAMBT",
        "section": sec,
        "role": "Student"
    })

with open('students.json', 'w') as f:
    json.dump(students, f, indent=2)
```
