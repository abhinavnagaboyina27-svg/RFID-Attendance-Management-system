#!/usr/bin/env python3
"""
VVIT University - RFID Attendance Management System Backend
Vasireddy Venkatadri International Technological University
Class Roster: 2025DAMBT11059 to 2025DAMBT11139 (81 Students)
Zero external dependencies (uses standard library: http.server, sqlite3, json)
"""

import sys
import os
import json
import sqlite3
import datetime
from http.server import HTTPServer, SimpleHTTPRequestHandler
import urllib.parse

PORT = 8000
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(BASE_DIR, "attendance.db")
STUDENTS_FILE = os.path.join(BASE_DIR, "students.json")

def get_db():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    
    # Students table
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
    
    # Attendance logs table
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
    
    # Settings table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )
    """)
    
    default_settings = [
        ('organization_name', 'VVIT University - Vasireddy Venkatadri International Technological University'),
        ('department_name', 'Department of DAMBT (Batch 2025)'),
        ('class_range', '2025DAMBT11059 - 2025DAMBT11139'),
        ('work_start', '09:00'),
        ('late_cutoff', '09:30'),
        ('work_end', '16:30')
    ]
    for k, v in default_settings:
        cursor.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (k, v))
        
    # Populate the 81 VVIT DAMBT students if table has fewer than 81
    cursor.execute("SELECT COUNT(*) FROM users")
    count = cursor.fetchone()[0]
    
    if count < 81 and os.path.exists(STUDENTS_FILE):
        cursor.execute("DELETE FROM users") # Clean refresh with new roll numbers
        with open(STUDENTS_FILE, 'r') as f:
            students = json.load(f)
        for s in students:
            cursor.execute("""
                INSERT OR IGNORE INTO users (roll, uid, name, email, department, section, role)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (s['roll'], s['uid'], s['name'], s['email'], s['department'], s['section'], s['role']))
            
        # Seed realistic today's attendance for demo (e.g. 52 on time, 8 late)
        cursor.execute("DELETE FROM attendance")
        today = datetime.date.today().isoformat()
        sample_logs = []
        for i, s in enumerate(students[:60]):
            is_late = (i % 7 == 0)
            hour = 9
            minute = (35 + (i % 15)) if is_late else (i % 25 + 5)
            second = (i * 7) % 60
            ts = f"{today} {hour:02d}:{minute:02d}:{second:02d}"
            status = "LATE" if is_late else "ON_TIME"
            sample_logs.append((s['roll'], s['uid'], s['name'], s['department'], s['section'], 'IN', status, ts, today))
            
            # A few checkouts around noon
            if i in [3, 8, 14]:
                out_ts = f"{today} 13:05:{second:02d}"
                sample_logs.append((s['roll'], s['uid'], s['name'], s['department'], s['section'], 'OUT', 'REGULAR', out_ts, today))

        cursor.executemany("""
            INSERT INTO attendance (roll, uid, user_name, department, section, scan_type, status, timestamp, date_str)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, sample_logs)
        
    conn.commit()
    conn.close()

class VVITAttendanceHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=BASE_DIR, **kwargs)

    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, DELETE, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()

    def send_json(self, data, status_code=200):
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(data, default=str).encode('utf-8'))

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        
        if path == "/api/users" or path == "/api/students":
            conn = get_db()
            users = [dict(row) for row in conn.execute("SELECT * FROM users ORDER BY roll ASC").fetchall()]
            conn.close()
            return self.send_json({"success": True, "users": users, "count": len(users)})
            
        elif path == "/api/attendance":
            params = urllib.parse.parse_qs(parsed.query)
            date_filter = params.get('date', [datetime.date.today().isoformat()])[0]
            
            conn = get_db()
            if date_filter == "all":
                logs = [dict(row) for row in conn.execute("SELECT * FROM attendance ORDER BY timestamp DESC LIMIT 300").fetchall()]
            else:
                logs = [dict(row) for row in conn.execute("SELECT * FROM attendance WHERE date_str = ? ORDER BY timestamp DESC", (date_filter,)).fetchall()]
            conn.close()
            return self.send_json({"success": True, "logs": logs, "date": date_filter})
            
        elif path == "/api/stats":
            today = datetime.date.today().isoformat()
            conn = get_db()
            total_students = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
            
            present_today = conn.execute("SELECT COUNT(DISTINCT roll) FROM attendance WHERE date_str = ? AND scan_type = 'IN'", (today,)).fetchone()[0]
            late_today = conn.execute("SELECT COUNT(DISTINCT roll) FROM attendance WHERE date_str = ? AND scan_type = 'IN' AND status = 'LATE'", (today,)).fetchone()[0]
            total_scans = conn.execute("SELECT COUNT(*) FROM attendance WHERE date_str = ?", (today,)).fetchone()[0]
            
            # Section Breakdown (Section A vs Section B)
            section_stats = [dict(row) for row in conn.execute("""
                SELECT u.section, COUNT(DISTINCT a.roll) as present_count, COUNT(DISTINCT u.roll) as total_count
                FROM users u
                LEFT JOIN attendance a ON u.roll = a.roll AND a.date_str = ?
                GROUP BY u.section
            """, (today,)).fetchall()]
            
            conn.close()
            return self.send_json({
                "success": True,
                "stats": {
                    "total_users": total_students,
                    "present_today": present_today,
                    "late_today": late_today,
                    "on_time_today": max(0, present_today - late_today),
                    "absent_today": max(0, total_students - present_today),
                    "total_scans_today": total_scans,
                    "attendance_rate": round((present_today / total_students * 100), 1) if total_students > 0 else 0,
                    "sections": section_stats
                }
            })
            
        elif path == "/api/settings":
            conn = get_db()
            settings = {row['key']: row['value'] for row in conn.execute("SELECT * FROM settings").fetchall()}
            conn.close()
            return self.send_json({"success": True, "settings": settings})
            
        return super().do_GET()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length) if content_length > 0 else b"{}"
        
        try:
            payload = json.loads(body.decode('utf-8'))
        except Exception:
            payload = {}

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
            
            # Check last scan today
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

        elif path == "/api/clear_logs":
            conn = get_db()
            conn.execute("DELETE FROM attendance")
            conn.commit()
            conn.close()
            return self.send_json({"success": True, "message": "Attendance logs reset"})
            
        return self.send_json({"success": False, "message": "Endpoint not found"}, 404)

def run():
    init_db()
    server_address = ('', PORT)
    httpd = HTTPServer(server_address, VVITAttendanceHandler)
    print("=" * 70)
    print(" VVIT UNIVERSITY - RFID CAMPUS ATTENDANCE SYSTEM")
    print(f" Web Dashboard: http://localhost:{PORT}")
    print(f" Hardware API:  POST http://localhost:{PORT}/api/scan")
    print(f" Enrolled Students: 2025DAMBT11059 to 2025DAMBT11139 (81 Students)")
    print("=" * 70)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
        sys.exit(0)

if __name__ == "__main__":
    run()
