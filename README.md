# Smart Agriculture IoT + ML Platform

End-to-end smart farming system that combines field sensors, predictive ML, and an interactive dashboard to forecast crop yield and recommend better alternatives based on soil pH and weather conditions.

## Architecture Overview

- **IoT Layer (Arduino + ESP8266):** Reads soil moisture, temperature, and humidity; publishes via MQTT; receives pump control commands to toggle irrigation.
- **Backend (FastAPI + scikit-learn):** Ingests IoT telemetry, fetches weather data, predicts yield using a Random Forest model, generates crop recommendations, and provides text-to-speech feedback.
- **Frontend (Streamlit):** Live dashboard with sensor metrics, irrigation control, weather snapshot, yield predictions, and recommendation audio playback.

```
project/
├── iot_code/
│   └── smart_agri_node.ino
├── backend/
│   ├── app.py
│   ├── config.py
│   ├── requirements.txt
│   ├── schemas.py
│   ├── ml_model/
│   │   ├── __init__.py
│   │   └── model.py
│   └── services/
│       ├── data_store.py
│       ├── mqtt_client.py
│       ├── tts.py
│       └── weather.py
├── frontend/
│   ├── app.py
│   └── requirements.txt
├── dataset/
│   └── sample_crop_data.csv
└── README.md
```

## Dataset & Model

- `dataset/sample_crop_data.csv` is a sample dataset with soil, weather, area, and observed yield for various crops.
- The backend trains a `RandomForestRegressor` (stored in `backend/ml_model/crop_yield_model.joblib`) and metadata for consistent predictions.
- Alternative crop recommendations test the same environmental conditions against all known crops and rank by predicted yield.

## Backend Setup

1. **Create virtual environment & install dependencies**
   ```bash
   cd backend
   python -m venv .venv
   .venv\Scripts\activate  # Windows
   # source .venv/bin/activate  # macOS/Linux
   pip install -r requirements.txt
   ```

2. **Configure environment (optional)**
   Create `backend/.env` to override defaults:
   ```
   OPENWEATHER_API_KEY=your_api_key
   DEFAULT_LATITUDE=12.9716
   DEFAULT_LONGITUDE=77.5946
   MQTT_BROKER_HOST=192.168.1.50
   MQTT_SENSOR_TOPIC=farm/sensors
   MQTT_COMMAND_TOPIC=farm/commands
   YIELD_THRESHOLD=6.5
   ```

3. **Run API server**
   Open a terminal/PowerShell and run:
   ```bash
   cd "C:\Users\chandan.m\Desktop\Major Project"
   backend\.venv\Scripts\Activate
   python -m uvicorn backend.app:app --reload
   ```
   
   ⚠️ **Important:** Wait until you see `INFO: Application startup complete.` before starting the frontend.
   
   The server will start at `http://localhost:8000`
   
   Key endpoints:
   - `POST /predict` – Yield estimation for the submitted crop conditions.
   - `POST /recommend` – Ranked alternative crops based on pH and weather suitability.
   - `POST /control` / `GET /control/state` – Irrigation control via MQTT.
   - `GET /sensors/latest`, `/sensors/history` – Live/archived sensor data.
   - `GET /weather` – Weather snapshot (requires OpenWeatherMap API key).

4. **Text-to-Speech Output**
   Audio files generated via Google TTS are stored under `backend/static/tts/` and served at `/static/tts/<file>.mp3`.

## IoT Node (ESP8266)

- Sketch located at `iot_code/smart_agri_node.ino`.
- Hardware requirements: ESP8266 (NodeMCU), soil moisture sensor (analog), DHT22, relay module.
- Update Wi-Fi and MQTT credentials at the top of the sketch.
- Publishes sensor payload to `farm/sensors` and listens for pump commands on `farm/commands`.
- Expected MQTT message formats:
  - **Sensor publish:** `{"soil_moisture": 43.5, "temperature": 27.8, "humidity": 61.2}`
  - **Pump command:** `{"pump_state": true}` (active LOW relay control handled in code).

## Frontend Dashboard (Streamlit)

1. **Install dependencies**
   ```bash
   cd frontend
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Run Streamlit**
   ⚠️ **Important:** Make sure backend is running first (see Backend Setup step 3).
   
   Open a **new terminal/PowerShell window** and run:
   ```bash
   cd "C:\Users\chandan.m\Desktop\Major Project"
   cd frontend
   .venv\Scripts\Activate
   streamlit run app.py
   ```
   
   The dashboard will open at `http://localhost:8501`
   
   **If you see connection errors:** The backend must be started first and fully running.

3. **Configure backend URL**
   - Default backend endpoint: `http://localhost:8000`.
   - Adjust via the sidebar input if running on another host/port.

4. **Features**
   - Live sensor metrics and historical trend charts.
   - Irrigation control buttons (ON/OFF) linked to the FastAPI backend.
   - Current weather snapshot (if configured).
   - Yield prediction form with **soil pH input** and crop recommendations based on pH and weather suitability.
   - Audio alerts in regional languages for crop recommendations.

## MQTT Broker

Any MQTT broker (e.g., Mosquitto) reachable by both the ESP8266 and backend is supported. Configure host/port in `.env`. The backend publishes pump state updates, while the IoT node streams sensor data.

## Next Steps & Extensions

- Add authentication for API endpoints.
- Expand dataset with agronomic records for the target region.
- Deploy using containers (Docker) for reproducible environments.
- Integrate automated irrigation logic based on soil thresholds and prediction confidence.

