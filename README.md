# SafeRoute AI — Phase 2 (Flask + SQLite)

This version connects the SafeRoute AI dashboard to a local Python Flask API and SQLite database.

## Requirements
- Python 3.10 or newer
- Visual Studio Code
- Internet access for the Leaflet/OpenStreetMap map tiles (optional; API and tables still work without map tiles)

## Run in VS Code

Open the `SafeRoute_AI_Phase2` folder in VS Code, then open the terminal.

### Windows PowerShell
```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

If PowerShell blocks activation, use Command Prompt:
```bat
py -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
python app.py
```

Then open:
- Website: http://127.0.0.1:5000
- API health: http://127.0.0.1:5000/api/health
- Accident records: http://127.0.0.1:5000/api/incidents
- Vehicles: http://127.0.0.1:5000/api/vehicles

The database file `saferoute.db` is created automatically the first time the server starts.

## Test the accident API

PowerShell:
```powershell
$body = @{
  vehicle_id = "SR-001"
  severity = "High"
  latitude = 13.6288
  longitude = 79.4192
  location = "Wokwi test event"
  source = "manual_test"
} | ConvertTo-Json

Invoke-RestMethod -Uri http://127.0.0.1:5000/api/incidents -Method Post -ContentType "application/json" -Body $body
```

Or use the dashboard's **Simulate incident** button.

## API summary

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | API status |
| GET | `/api/dashboard` | Dashboard counters |
| GET | `/api/incidents` | Read accident records |
| POST | `/api/incidents` | Save a new accident event |
| GET | `/api/vehicles` | Read vehicle positions/status |
| POST | `/api/vehicles/location` | Update vehicle GPS position |

### Example POST `/api/incidents`
```json
{
  "vehicle_id": "SR-001",
  "severity": "High",
  "latitude": 13.6288,
  "longitude": 79.4192,
  "location": "Wokwi test event",
  "source": "esp32_simulation"
}
```

## Current limitations / honest demo notes
- The initial records and vehicle positions are labelled demo seed data.
- The "Simulate incident" button creates a local database record; it does not represent a real accident.
- No real ESP32, GPS receiver, trained AI model, SMS service or emergency service is connected yet.
- The API accepts sensor-side event data, but accident classification will be implemented in the AI phase.
- Do not use this prototype for real emergency response.

## Next phase
Create the Wokwi ESP32 simulation, read accelerometer/gyroscope data, and send test events to this Flask API. Later, replace local SQLite with a cloud database if required.
