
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

    # ==========================================
    # PHASE 6.2 - INTELLIGENT RISK ENGINE
    # ==========================================

    cursor.execute("PRAGMA table_info(incidents)")

    existing_columns = {
        row["name"] for row in cursor.fetchall()
    }

    new_columns = {
        "acceleration_g": "REAL",
        "risk_score": "INTEGER",
        "risk_level": "TEXT",
        "emergency_priority": "TEXT"
    }

    for column_name, column_type in new_columns.items():

        if column_name not in existing_columns:

            cursor.execute(
                f"ALTER TABLE incidents "
                f"ADD COLUMN {column_name} {column_type}"
            )

    print("Phase 6.2 risk database ready!")


    conn.commit()
    conn.close()
# ======================================================
# SAFEROUTE AI - PHASE 6.2
# INTELLIGENT ACCIDENT RISK SCORING ENGINE
# ======================================================

import math


def calculate_risk_assessment(
    acceleration_g=None,
    severity="Low",
    source="unknown"
):

    score = 0
    factors = []
    recommendations = []

    severity = str(severity or "Low").strip().lower()
    source = str(source or "unknown").strip().lower()

    # ==========================================
    # 1. ACCELERATION ANALYSIS
    # ==========================================

    acceleration = None

    if acceleration_g is not None:

        try:

            acceleration = float(acceleration_g)

            if (
                not math.isfinite(acceleration)
                or acceleration < 0
            ):

                acceleration = None

        except (TypeError, ValueError):

            acceleration = None

    if acceleration is None:

        score += 10

        factors.append(
            "Acceleration data unavailable"
        )

        recommendations.append(
            "Verify sensor data"
        )

    elif acceleration < 1.50:

        score += 5

        factors.append(
            "Low acceleration"
        )

    elif acceleration < 2.70:

        score += 20

        factors.append(
            "Moderate acceleration"
        )

    elif acceleration < 3.20:

        score += 45

        factors.append(
            "Significant impact detected"
        )

        recommendations.append(
            "Inspect vehicle condition"
        )

    elif acceleration < 4.00:

        score += 60

        factors.append(
            "High-impact acceleration"
        )

        recommendations.append(
            "Immediate operator verification"
        )

    else:

        score += 75

        factors.append(
            "Extreme acceleration detected"
        )

        recommendations.append(
            "Urgent emergency verification"
        )

    # ==========================================
    # 2. DETECTION SOURCE ANALYSIS
    # ==========================================

    if "manual_sos" in source:

        score += 25

        factors.append(
            "Manual SOS activated"
        )

        recommendations.append(
            "Contact vehicle occupants"
        )

    elif "mpu6050" in source or "automatic" in source:

        score += 5

        factors.append(
            "Automatic sensor-based detection"
        )

        recommendations.append(
            "Verify detected accident"
        )

    else:

        factors.append(
            "Other detection source"
        )

    # ==========================================
    # 3. SEVERITY ANALYSIS
    # ==========================================

    if severity == "critical":

        score += 15

        factors.append(
            "Critical severity reported"
        )

    elif severity == "high":

        score += 7

        factors.append(
            "High severity reported"
        )

    elif severity == "medium":

        score += 3

        factors.append(
            "Medium severity reported"
        )

    elif severity == "low":

        factors.append(
            "Low severity reported"
        )

    else:

        factors.append(
            "Unrecognized severity"
        )

        recommendations.append(
            "Review severity classification"
        )

    # ==========================================
    # 4. NORMALIZE SCORE
    # ==========================================

    score = min(max(score, 0), 100)

    # ==========================================
    # 5. EMERGENCY PRIORITY CLASSIFICATION
    # ==========================================

    if score >= 80:

        risk_level = "CRITICAL"

        priority = "P1"

        priority_label = "IMMEDIATE"

        color = "#ef4444"

        action = (
            "Immediate operator verification "
            "and emergency response"
        )

    elif score >= 60:

        risk_level = "HIGH"

        priority = "P2"

        priority_label = "URGENT"

        color = "#f97316"

        action = (
            "Urgent incident verification "
            "and response preparation"
        )

    elif score >= 30:

        risk_level = "MEDIUM"

        priority = "P3"

        priority_label = "MONITOR"

        color = "#eab308"

        action = (
            "Inspect incident and monitor vehicle"
        )

    else:

        risk_level = "LOW"

        priority = "P4"

        priority_label = "NORMAL"

        color = "#22c55e"

        action = (
            "Review incident and continue monitoring"
        )

    # ==========================================
    # 6. REMOVE DUPLICATE RECOMMENDATIONS
    # ==========================================

    recommendations = list(
        dict.fromkeys(recommendations)
    )

    # ==========================================
    # 7. FINAL INTELLIGENT ASSESSMENT
    # ==========================================

    assessment = {

        "risk_score": score,

        "risk_level": risk_level,

        "emergency_priority": priority,

        "priority_label": priority_label,

        "risk_color": color,

        "acceleration_g": acceleration,

        "severity": severity.upper(),

        "source": source,

        "factors": factors,

        "recommended_action": action,

        "recommendations": recommendations,

        "assessment_type": (
            "Explainable rule-based scoring"
        ),

        "model_version": "SafeRoute-Risk-v1.0",

        "automated_decision": True,

        "human_verification_required": True,

        "real_emergency_service_contacted": False
    }

    return assessment


# ======================================================
# INCIDENT INTELLIGENCE HELPER
# ======================================================

def attach_risk_assessment(incident):

    incident = dict(incident)

    assessment = calculate_risk_assessment(

        acceleration_g=incident.get(
            "acceleration_g"
        ),

        severity=incident.get(
            "severity"
        ),

        source=incident.get(
            "source"
        )
    )

    incident["risk_assessment"] = assessment

    return incident


# ======================================================
# RISK ENGINE STARTUP MESSAGE
# ======================================================

print("========================================")
print("SAFEROUTE AI INTELLIGENCE ENGINE")
print("Phase 6.2")
print("Risk Engine: ENABLED")
print("Explainable Scoring: ENABLED")
print("Priority Classification: ENABLED")
print("Model: SafeRoute-Risk-v1.0")
print("========================================")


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
        "version": "Phase 5.2 - Emergency Lifecycle Management",
        "notification_mode": "DEMO SIMULATION",
                "intelligence_engine": (
            "SafeRoute-Risk-v1.0"
        ),

        "risk_engine_status": "ACTIVE",

        "phase_6_2": True,

        "emergency_endpoints": [

            "/api/emergency/status",

            "/api/emergency/history",

            "/api/emergency/simulate"
        ],

        "intelligence_endpoints": [

            "/api/intelligence/status",

            "/api/intelligence/analytics",

            "/api/incidents/<id>/risk"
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
        WHERE LOWER(severity) IN ('high', 'critical')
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

    vehicle_id = data.get(
    "vehicle_id", "SR-001"
    )

    severity = str(
        data.get("severity", "High")
    ).strip().title()

    latitude = data.get(
        "latitude", 13.6288
    )

    longitude = data.get(
        "longitude", 79.4192
    )

    location = data.get(
        "location", "Unknown location"
    )

    source = str(
        data.get("source", "manual")
    ).strip()

    # ==========================================
    # PHASE 6.2 - SENSOR DATA
    # ==========================================

    acceleration_g = data.get(
        "acceleration_g"
    )

    if acceleration_g is not None:

        try:

            acceleration_g = float(
                acceleration_g
            )

            if (
                not math.isfinite(acceleration_g)
                or acceleration_g < 0
            ):

                conn.close()

                return jsonify({

                    "error": (
                        "Invalid acceleration value"
                    )

                }), 400

        except (TypeError, ValueError):

            conn.close()

            return jsonify({

                "error": (
                    "Acceleration must be numeric"
                )

            }), 400

    # ==========================================
    # INTELLIGENT RISK CALCULATION
    # ==========================================

    risk_assessment = calculate_risk_assessment(

        acceleration_g=acceleration_g,

        severity=severity,

        source=source
    )

    risk_score = risk_assessment[
        "risk_score"
    ]

    risk_level = risk_assessment[
        "risk_level"
    ]

    emergency_priority = risk_assessment[
        "emergency_priority"
    ]

    # ==========================================
    # INTELLIGENCE ENGINE LOGS
    # ==========================================

    print("\n====================================")

    print("SAFEROUTE AI RISK ASSESSMENT")

    print("====================================")

    print("Vehicle:", vehicle_id)

    print("Acceleration:", acceleration_g)

    print("Severity:", severity)

    print("Source:", source)

    print("Risk Score:", risk_score)

    print("Risk Level:", risk_level)

    print(
        "Emergency Priority:",
        emergency_priority
    )

    print(
        "Recommended Action:",
        risk_assessment["recommended_action"]
    )

    print("====================================\n")

    detected_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute("""

        INSERT INTO incidents
        (
            vehicle_id,
            severity,
            latitude,
            longitude,
            location,
            source,
            status,
            detected_at,
            acceleration_g,
            risk_score,
            risk_level,
            emergency_priority
        )

        VALUES (
            ?, ?, ?, ?, ?, ?,
            'NEW', ?, ?, ?, ?, ?
        )

    """, (

        vehicle_id,

        severity,

        latitude,

        longitude,

        location,

        source,

        detected_at,

        acceleration_g,

        risk_score,

        risk_level,

        emergency_priority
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

        "message": (
            "Incident stored successfully"
        ),

        "incident": incident,

        "risk_assessment": risk_assessment,

        "intelligence_engine": {

            "status": "ACTIVE",

            "version": "6.2",

            "model": "SafeRoute-Risk-v1.0",

            "explainable": True
        }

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



# Phase 5.2 — emergency lifecycle (SQLite demo)
from datetime import timezone

TRANSITIONS = {
    "NEW": "ACKNOWLEDGED",
    "ACKNOWLEDGED": "INVESTIGATING",
    "INVESTIGATING": "RESOLVED",
    "RESOLVED": None
}

def p52_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

def p52_init():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS incident_timeline (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_id INTEGER NOT NULL,
                event_type TEXT NOT NULL,
                previous_status TEXT,
                new_status TEXT,
                operator TEXT,
                message TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (incident_id) REFERENCES incidents(id)
            )
        """)
        conn.execute("""
            CREATE INDEX IF NOT EXISTS p52_timeline_incident
            ON incident_timeline(incident_id, id)
        """)
        conn.execute("""
            INSERT INTO incident_timeline
                (incident_id,event_type,new_status,operator,message,created_at)
            SELECT i.id,'DETECTED','NEW','SYSTEM',
                   'Incident recorded by SafeRoute AI',i.detected_at
            FROM incidents i
            WHERE NOT EXISTS (
                SELECT 1 FROM incident_timeline t
                WHERE t.incident_id=i.id AND t.event_type='DETECTED'
            )
        """)

def p52_detect(conn, incident):
    conn.execute("""
        INSERT INTO incident_timeline
            (incident_id,event_type,new_status,operator,message,created_at)
        SELECT ?, 'DETECTED', 'NEW', 'SYSTEM',
               'Incident recorded by SafeRoute AI', ?
        WHERE NOT EXISTS (
            SELECT 1 FROM incident_timeline
            WHERE incident_id=? AND event_type='DETECTED'
        )
    """, (incident["id"], incident["detected_at"], incident["id"]))

@app.get("/api/incidents/<int:incident_id>")
def p52_incident(incident_id):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM incidents WHERE id=?", (incident_id,)).fetchone()
    if row is None:
        return jsonify(error="Incident not found"), 404
    return jsonify(dict(row))

@app.patch("/api/incidents/<int:incident_id>/status")
def p52_status(incident_id):
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict) or not isinstance(data.get("status"), str):
        return jsonify(error="Status must be a string"), 400
    status = data["status"].strip().upper()
    if status not in TRANSITIONS:
        return jsonify(error="Invalid status"), 400
    operator = str(data.get("operator") or "Demo Operator").strip()[:100]
    message = str(data.get("message") or "").strip()[:500]
    with get_db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        incident = conn.execute("SELECT * FROM incidents WHERE id=?", (incident_id,)).fetchone()
        if incident is None:
            return jsonify(error="Incident not found"), 404
        current = str(incident["status"] or "NEW").upper()
        if current == status:
            return jsonify(message="Incident already has this status", incident=dict(incident))
        if TRANSITIONS.get(current) != status:
            return jsonify(error="Invalid status transition", current_status=current,
                           allowed_next=TRANSITIONS.get(current)), 409
        p52_detect(conn, incident)
        conn.execute("UPDATE incidents SET status=? WHERE id=?", (status, incident_id))
        conn.execute("""
            INSERT INTO incident_timeline
                (incident_id,event_type,previous_status,new_status,operator,message,created_at)
            VALUES (?, 'STATUS_CHANGE', ?, ?, ?, ?, ?)
        """, (incident_id,current,status,operator,
              message or f"Incident marked {status}",p52_now()))
        updated = conn.execute("SELECT * FROM incidents WHERE id=?", (incident_id,)).fetchone()
    return jsonify(message="Incident status updated", incident=dict(updated))

@app.post("/api/incidents/<int:incident_id>/notes")
def p52_note(incident_id):
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict) or not isinstance(data.get("note"), str):
        return jsonify(error="Note must be a string"), 400
    note = data["note"].strip()
    if not 1 <= len(note) <= 500:
        return jsonify(error="Note must contain 1–500 characters"), 400
    operator = str(data.get("operator") or "Demo Operator").strip()[:100]
    with get_db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        incident = conn.execute("SELECT * FROM incidents WHERE id=?", (incident_id,)).fetchone()
        if incident is None:
            return jsonify(error="Incident not found"), 404
        p52_detect(conn, incident)
        cur = conn.execute("""
            INSERT INTO incident_timeline
                (incident_id,event_type,previous_status,new_status,operator,message,created_at)
            VALUES (?, 'OPERATOR_NOTE', ?, ?, ?, ?, ?)
        """, (incident_id,incident["status"],incident["status"],operator,note,p52_now()))
        note_id = cur.lastrowid
    return jsonify(message="Operator note saved", note_id=note_id), 201

@app.get("/api/incidents/<int:incident_id>/timeline")
def p52_timeline(incident_id):
    with get_db() as conn:
        incident = conn.execute("SELECT * FROM incidents WHERE id=?", (incident_id,)).fetchone()
        if incident is None:
            return jsonify(error="Incident not found"), 404
        rows = [dict(r) for r in conn.execute(
            "SELECT * FROM incident_timeline WHERE incident_id=? ORDER BY id", (incident_id,))]
    if not any(r["event_type"] == "DETECTED" for r in rows):
        rows.insert(0, dict(event_type="DETECTED",operator="SYSTEM",
                            message="Incident recorded by SafeRoute AI",
                            created_at=incident["detected_at"]))
    return jsonify(incident_code=incident["incident_code"],
                   current_status=incident["status"],timeline=rows)

@app.get("/api/emergency/analytics")
def p52_analytics():
    with get_db() as conn:
        row = conn.execute("""
            SELECT COUNT(*) AS total,
              COALESCE(SUM(CASE WHEN LOWER(severity) IN ('high','critical') THEN 1 ELSE 0 END),0) AS high_critical,
              COALESCE(SUM(CASE WHEN LOWER(severity)='medium' THEN 1 ELSE 0 END),0) AS medium,
              COALESCE(SUM(CASE WHEN LOWER(severity)='low' THEN 1 ELSE 0 END),0) AS low,
              COALESCE(SUM(CASE WHEN UPPER(status) IN ('NEW','ACKNOWLEDGED','INVESTIGATING') THEN 1 ELSE 0 END),0) AS active,
              COALESCE(SUM(CASE WHEN UPPER(status)='RESOLVED' THEN 1 ELSE 0 END),0) AS resolved
            FROM incidents
        """).fetchone()
    return jsonify(dict(row))

# ======================================================
# PHASE 6.2 - INCIDENT RISK ASSESSMENT API
# ======================================================

@app.get("/api/incidents/<int:incident_id>/risk")
def incident_risk_assessment(incident_id):

    conn = get_db()

    incident = conn.execute("""

        SELECT *
        FROM incidents
        WHERE id = ?

    """, (incident_id,)).fetchone()

    conn.close()

    if incident is None:

        return jsonify({

            "error": "Incident not found"

        }), 404

    incident = dict(incident)

    assessment = calculate_risk_assessment(

        acceleration_g=incident.get(
            "acceleration_g"
        ),

        severity=incident.get(
            "severity"
        ),

        source=incident.get(
            "source"
        )
    )

    return jsonify({

        "project": "SafeRoute AI",

        "phase": "6.2",

        "incident_id": incident["id"],

        "incident_code": incident["incident_code"],

        "vehicle_id": incident["vehicle_id"],

        "incident_status": incident["status"],

        "detected_at": incident["detected_at"],

        "assessment": assessment

    })


# ======================================================
# PHASE 6.2 - RISK ENGINE STATUS
# ======================================================

@app.get("/api/intelligence/status")
def intelligence_status():

    return jsonify({

        "project": "SafeRoute AI",

        "phase": "6.2",

        "engine": "Intelligent Risk Scoring",

        "status": "ACTIVE",

        "model_version": "SafeRoute-Risk-v1.0",

        "model_type": (
            "Explainable rule-based scoring"
        ),

        "minimum_score": 0,

        "maximum_score": 100,

        "supported_inputs": [

            "Acceleration",

            "Severity",

            "Detection source"
        ],

        "supported_priorities": {

            "P1": "CRITICAL",

            "P2": "HIGH",

            "P3": "MEDIUM",

            "P4": "LOW"
        },

        "real_notifications": False,

        "human_verification_required": True

    })


# ======================================================
# PHASE 6.2 - RISK ANALYTICS API
# ======================================================

@app.get("/api/intelligence/analytics")
def intelligence_analytics():

    conn = get_db()

    incidents = conn.execute("""

        SELECT
            id,
            incident_code,
            vehicle_id,
            severity,
            source,
            status,
            detected_at,
            acceleration_g
        FROM incidents

        ORDER BY id DESC

    """).fetchall()

    conn.close()

    total = len(incidents)

    critical = 0
    high = 0
    medium = 0
    low = 0

    total_score = 0

    assessments = []

    for row in incidents:

        incident = dict(row)

        assessment = calculate_risk_assessment(

            acceleration_g=incident.get(
                "acceleration_g"
            ),

            severity=incident.get(
                "severity"
            ),

            source=incident.get(
                "source"
            )
        )

        level = assessment["risk_level"]

        score = assessment["risk_score"]

        total_score += score

        if level == "CRITICAL":

            critical += 1

        elif level == "HIGH":

            high += 1

        elif level == "MEDIUM":

            medium += 1

        else:

            low += 1

        assessments.append({

            "incident_id": incident["id"],

            "incident_code": (
                incident["incident_code"]
            ),

            "vehicle_id": (
                incident["vehicle_id"]
            ),

            "risk_score": score,

            "risk_level": level,

            "priority": (
                assessment[
                    "emergency_priority"
                ]
            ),

            "acceleration_g": (
                assessment["acceleration_g"]
            )
        })

    average_score = (

        round(total_score / total, 2)

        if total > 0

        else 0
    )

    return jsonify({

        "project": "SafeRoute AI",

        "phase": "6.2",

        "total_assessed_incidents": total,

        "critical_risk": critical,

        "high_risk": high,

        "medium_risk": medium,

        "low_risk": low,

        "average_risk_score": average_score,

        "assessments": assessments[:20]

    })

# Initialize database tables
init_db()
p52_init()



if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
