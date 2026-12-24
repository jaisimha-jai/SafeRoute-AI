
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import sqlite3
from pathlib import Path
from datetime import datetime

app = Flask(__name__)
CORS(app)

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "saferoute.db"

# Demo contacts: simulation only, no real SMS or calls.
EMERGENCY_CONTACTS = [
    {"label": "Emergency Contact 1", "recipient": "Demo Contact 1"},
    {"label": "Emergency Contact 2", "recipient": "Demo Contact 2"}
]


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS incidents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            incident_code TEXT UNIQUE,
            vehicle_id TEXT,
            severity TEXT,
            latitude REAL,
            longitude REAL,
            location TEXT,
            source TEXT,
            status TEXT DEFAULT 'NEW',
            detected_at TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS vehicles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vehicle_id TEXT UNIQUE,
            latitude REAL,
            longitude REAL,
            location TEXT,
            status TEXT DEFAULT 'ONLINE',
            last_updated TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS emergency_notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            incident_code TEXT,
            contact_label TEXT,
            channel TEXT,
            recipient TEXT,
            status TEXT,
            message TEXT,
            created_at TEXT
        )
    """)

    conn.commit()
    conn.close()


def generate_demo_notifications(incident):
    """Create demo SMS and voice-call records. No real notifications are sent."""
    conn = get_db()
    cursor = conn.cursor()

    incident_code = incident["incident_code"]

    cursor.execute(
        "SELECT COUNT(*) FROM emergency_notifications WHERE incident_code = ?",
        (incident_code,)
    )

    if cursor.fetchone()[0] > 0:
        conn.close()
        return

    message = (
        f"DEMO ALERT: Accident detected for vehicle "
        f"{incident['vehicle_id']} at {incident['location']}. "
        f"Severity: {incident['severity']}."
    )

    for contact in EMERGENCY_CONTACTS:
        for channel in ["SMS", "VOICE CALL"]:
            cursor.execute("""
                INSERT INTO emergency_notifications
                (incident_code, contact_label, channel, recipient,
                 status, message, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                incident_code,
                contact["label"],
                channel,
                contact["recipient"],
                "SIMULATED",
                message,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ))

    conn.commit()
    conn.close()


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/health")
def health():
    return jsonify({
        "status": "online",
        "project": "SafeRoute AI",
        "version": "Phase 4.2 - Emergency Simulation",
        "notification_mode": "DEMO SIMULATION",
        "emergency_endpoints": [
            "/api/emergency/status",
            "/api/emergency/history",
            "/api/emergency/simulate"
        ]
    })


@app.route("/api/dashboard")
def dashboard():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM incidents")
    total_accidents = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*) FROM incidents
        WHERE severity = 'Critical'
    """)
    critical_incidents = cursor.fetchone()[0]

    cursor.execute("""
        SELECT COUNT(*) FROM vehicles
        WHERE status = 'ONLINE'
    """)
    vehicles_online = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM vehicles")
    vehicles_total = cursor.fetchone()[0]

    today = datetime.now().strftime("%Y-%m-%d")

    cursor.execute("""
        SELECT COUNT(*) FROM incidents
        WHERE detected_at LIKE ?
    """, (today + "%",))
    alerts_today = cursor.fetchone()[0]

    conn.close()

    return jsonify({
        "total_accidents": total_accidents,
        "critical_incidents": critical_incidents,
        "vehicles_online": vehicles_online,
        "vehicles_total": vehicles_total,
        "alerts_today": alerts_today
    })


@app.route("/api/incidents", methods=["GET", "POST"])
def incidents():
    conn = get_db()
    cursor = conn.cursor()

    if request.method == "GET":
        cursor.execute("""
            SELECT * FROM incidents
            ORDER BY id DESC
        """)
        rows = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return jsonify(rows)

    data = request.get_json(silent=True) or {}

    vehicle_id = data.get("vehicle_id", "SR-001")
    severity = data.get("severity", "High")
    latitude = data.get("latitude", 13.6288)
    longitude = data.get("longitude", 79.4192)
    location = data.get("location", "Unknown location")
    source = data.get("source", "manual")

    detected_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute("""
        INSERT INTO incidents
        (vehicle_id, severity, latitude, longitude,
         location, source, status, detected_at)
        VALUES (?, ?, ?, ?, ?, ?, 'NEW', ?)
    """, (
        vehicle_id,
        severity,
        latitude,
        longitude,
        location,
        source,
        detected_at
    ))

    incident_id = cursor.lastrowid
    incident_code = f"ACC-{incident_id:04d}"

    cursor.execute("""
        UPDATE incidents
        SET incident_code = ?
        WHERE id = ?
    """, (incident_code, incident_id))

    cursor.execute(
        "SELECT * FROM incidents WHERE id = ?",
        (incident_id,)
    )

    incident = dict(cursor.fetchone())
    conn.commit()
    conn.close()

    if severity.lower() in ["high", "critical"]:
        generate_demo_notifications(incident)

    return jsonify({
        "message": "Incident stored successfully",
        "incident": incident
    }), 201


@app.route("/api/vehicles", methods=["GET"])
def vehicles():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM vehicles
        ORDER BY vehicle_id ASC
    """)

    rows = [dict(row) for row in cursor.fetchall()]

    conn.close()

    return jsonify(rows)

@app.route("/api/vehicles/location", methods=["POST"])
def update_vehicle_location():
    data = request.get_json(silent=True) or {}

    vehicle_id = data.get("vehicle_id", "SR-001")
    latitude = data.get("latitude")
    longitude = data.get("longitude")
    location = data.get("location", "Unknown location")

    if latitude is None or longitude is None:
        return jsonify({"error": "Latitude and longitude are required"}), 400

    updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO vehicles
        (vehicle_id, latitude, longitude, location, status, last_updated)
        VALUES (?, ?, ?, ?, 'ONLINE', ?)
        ON CONFLICT(vehicle_id) DO UPDATE SET
            latitude = excluded.latitude,
            longitude = excluded.longitude,
            location = excluded.location,
            status = 'ONLINE',
            last_updated = excluded.last_updated
    """, (
        vehicle_id,
        latitude,
        longitude,
        location,
        updated_at
    ))

    conn.commit()
    conn.close()

    return jsonify({
        "message": "Vehicle location updated",
        "vehicle_id": vehicle_id
    })


@app.route("/api/emergency/status")
def emergency_status():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM emergency_notifications")
    notification_count = cursor.fetchone()[0]

    conn.close()

    return jsonify({
        "mode": "DEMO SIMULATION",
        "sms_enabled": False,
        "voice_enabled": False,
        "contacts_configured": True,
        "notifications_generated": notification_count,
        "message": "Demo notification simulation is active. No real SMS or calls are sent."
    })


@app.route("/api/emergency/simulate", methods=["POST"])
def simulate_emergency():
    data = request.get_json(silent=True) or {}
    incident_id = data.get("incident_id")

    conn = get_db()
    cursor = conn.cursor()

    if incident_id:
        cursor.execute(
            "SELECT * FROM incidents WHERE id = ?",
            (incident_id,)
        )
    else:
        cursor.execute("""
            SELECT * FROM incidents
            ORDER BY id DESC LIMIT 1
        """)

    row = cursor.fetchone()
    conn.close()

    if row is None:
        return jsonify({"error": "No incident found"}), 404

    incident = dict(row)
    generate_demo_notifications(incident)

    return jsonify({
        "message": "Demo notifications generated",
        "incident_code": incident["incident_code"],
        "simulated_sms": 2,
        "simulated_voice_calls": 2,
        "real_notifications_sent": False
    })


@app.route("/api/emergency/history")
def emergency_history():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT * FROM emergency_notifications
        ORDER BY id DESC
        LIMIT 100
    """)

    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()

    return jsonify(rows)


# Initialize database tables
init_db()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
