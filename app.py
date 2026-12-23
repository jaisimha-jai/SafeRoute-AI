from flask import Flask, jsonify, request, render_template
from flask_cors import CORS
from datetime import datetime, timezone
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "saferoute.db"

app = Flask(__name__)
CORS(app)


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS incidents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_code TEXT UNIQUE,
                vehicle_id TEXT NOT NULL,
                detected_at TEXT NOT NULL,
                location TEXT NOT NULL,
                severity TEXT NOT NULL,
                latitude REAL,
                longitude REAL,
                source TEXT NOT NULL DEFAULT 'manual_demo',
                status TEXT NOT NULL DEFAULT 'NEW'
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS vehicles (
                vehicle_id TEXT PRIMARY KEY,
                vehicle_name TEXT NOT NULL,
                latitude REAL,
                longitude REAL,
                status TEXT NOT NULL DEFAULT 'OFFLINE',
                last_seen TEXT
            )
        """)
        count = conn.execute("SELECT COUNT(*) FROM incidents").fetchone()[0]
        if count == 0:
            demo_rows = [
                ("ACC-0012", "SR-001", "2026-12-23 10:42:00", "Central Road (demo)", "High", 13.6288, 79.4192, "seed_demo", "NEW"),
                ("ACC-0011", "SR-003", "2026-12-23 09:18:00", "North Zone (demo)", "Medium", 13.6350, 79.4100, "seed_demo", "REVIEW"),
                ("ACC-0010", "SR-002", "2026-12-22 18:25:00", "East Zone (demo)", "High", 13.6200, 79.4300, "seed_demo", "NEW"),
                ("ACC-0009", "SR-001", "2026-12-21 14:07:00", "South Road (demo)", "Low", 13.6150, 79.4150, "seed_demo", "CLOSED")
            ]
            conn.executemany("""
                INSERT INTO incidents
                (incident_code, vehicle_id, detected_at, location, severity, latitude, longitude, source, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, demo_rows)
        conn.executemany("""
            INSERT OR IGNORE INTO vehicles
            (vehicle_id, vehicle_name, latitude, longitude, status, last_seen)
            VALUES (?, ?, ?, ?, ?, ?)
        """, [
            ("SR-001", "Test vehicle 01", 13.6320, 79.4250, "ONLINE", "Demo seed"),
            ("SR-002", "Test vehicle 02", 13.6240, 79.4070, "ONLINE", "Demo seed"),
            ("SR-003", "Test vehicle 03", 13.6400, 79.4320, "OFFLINE", "Demo seed")
        ])


def row_to_dict(row):
    return dict(row)


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "service": "SafeRoute AI API",
        "database": "SQLite",
        "timestamp": datetime.now(timezone.utc).isoformat()
    })


@app.get("/api/dashboard")
def dashboard():
    with get_db() as conn:
        total = conn.execute("SELECT COUNT(*) FROM incidents").fetchone()[0]
        critical = conn.execute(
            "SELECT COUNT(*) FROM incidents WHERE severity = 'High'"
        ).fetchone()[0]
        online = conn.execute(
            "SELECT COUNT(*) FROM vehicles WHERE status = 'ONLINE'"
        ).fetchone()[0]
        vehicles_total = conn.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0]
        today = datetime.now().date().isoformat()
        alerts_today = conn.execute(
            "SELECT COUNT(*) FROM incidents WHERE substr(detected_at, 1, 10) = ?",
            (today,)
        ).fetchone()[0]
    return jsonify({
        "total_accidents": total,
        "critical_incidents": critical,
        "vehicles_online": online,
        "vehicles_total": vehicles_total,
        "alerts_today": alerts_today
    })


@app.get("/api/incidents")
def list_incidents():
    severity = request.args.get("severity", "all")
    search = request.args.get("q", "").strip()
    sql = "SELECT * FROM incidents WHERE 1=1"
    params = []
    if severity in ("High", "Medium", "Low"):
        sql += " AND severity = ?"
        params.append(severity)
    if search:
        sql += " AND (incident_code LIKE ? OR vehicle_id LIKE ? OR location LIKE ?)"
        term = f"%{search}%"
        params.extend([term, term, term])
    sql += " ORDER BY id DESC"
    with get_db() as conn:
        rows = conn.execute(sql, params).fetchall()
    return jsonify([row_to_dict(row) for row in rows])


@app.post("/api/incidents")
def create_incident():
    data = request.get_json(silent=True) or {}
    required = ["vehicle_id", "severity", "latitude", "longitude"]
    missing = [field for field in required if field not in data]
    if missing:
        return jsonify({"error": "Missing required fields", "missing": missing}), 400

    severity = str(data["severity"]).capitalize()
    if severity not in ("High", "Medium", "Low"):
        return jsonify({"error": "severity must be High, Medium, or Low"}), 400

    try:
        latitude = float(data["latitude"])
        longitude = float(data["longitude"])
    except (TypeError, ValueError):
        return jsonify({"error": "latitude and longitude must be numbers"}), 400

    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        return jsonify({"error": "GPS coordinates are outside valid ranges"}), 400

    vehicle_id = str(data["vehicle_id"]).strip()
    if not vehicle_id:
        return jsonify({"error": "vehicle_id cannot be empty"}), 400

    detected_at = str(data.get("detected_at") or datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    location = str(data.get("location") or "GPS location received")
    source = str(data.get("source") or "api")

    with get_db() as conn:
        cur = conn.execute("""
            INSERT INTO incidents
            (incident_code, vehicle_id, detected_at, location, severity, latitude, longitude, source, status)
            VALUES (NULL, ?, ?, ?, ?, ?, ?, ?, 'NEW')
        """, (vehicle_id, detected_at, location, severity, latitude, longitude, source))
        incident_id = cur.lastrowid
        incident_code = f"ACC-{incident_id:04d}"
        conn.execute("UPDATE incidents SET incident_code = ? WHERE id = ?", (incident_code, incident_id))
        conn.execute("""
            INSERT INTO vehicles (vehicle_id, vehicle_name, latitude, longitude, status, last_seen)
            VALUES (?, ?, ?, ?, 'ONLINE', ?)
            ON CONFLICT(vehicle_id) DO UPDATE SET
                latitude=excluded.latitude,
                longitude=excluded.longitude,
                status='ONLINE',
                last_seen=excluded.last_seen
        """, (vehicle_id, vehicle_id, latitude, longitude, detected_at))
        row = conn.execute("SELECT * FROM incidents WHERE id = ?", (incident_id,)).fetchone()

    return jsonify({"message": "Incident stored successfully", "incident": row_to_dict(row)}), 201


@app.get("/api/vehicles")
def list_vehicles():
    with get_db() as conn:
        rows = conn.execute("SELECT * FROM vehicles ORDER BY vehicle_id").fetchall()
    return jsonify([row_to_dict(row) for row in rows])


@app.post("/api/vehicles/location")
def update_vehicle_location():
    data = request.get_json(silent=True) or {}
    try:
        vehicle_id = str(data["vehicle_id"]).strip()
        latitude = float(data["latitude"])
        longitude = float(data["longitude"])
    except (KeyError, TypeError, ValueError):
        return jsonify({"error": "Provide vehicle_id, numeric latitude and longitude"}), 400
    if not vehicle_id or not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        return jsonify({"error": "Invalid vehicle ID or GPS coordinates"}), 400
    seen = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_db() as conn:
        conn.execute("""
            INSERT INTO vehicles (vehicle_id, vehicle_name, latitude, longitude, status, last_seen)
            VALUES (?, ?, ?, ?, 'ONLINE', ?)
            ON CONFLICT(vehicle_id) DO UPDATE SET
                latitude=excluded.latitude, longitude=excluded.longitude,
                status='ONLINE', last_seen=excluded.last_seen
        """, (vehicle_id, vehicle_id, latitude, longitude, seen))
        row = conn.execute("SELECT * FROM vehicles WHERE vehicle_id = ?", (vehicle_id,)).fetchone()
    return jsonify({"message": "Vehicle location updated", "vehicle": row_to_dict(row)})


@app.errorhandler(404)
def not_found(_):
    return jsonify({"error": "Endpoint not found"}), 404

# Initialize database when the application starts
init_db()

if __name__ == "__main__":
    print("\nSafeRoute AI server: http://127.0.0.1:5000")
    print("API health check:    http://127.0.0.1:5000/api/health\n")
    app.run(debug=True, host="0.0.0.0", port=5000)