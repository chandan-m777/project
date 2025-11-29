import os
from typing import Any, Dict, Optional

import pandas as pd
import requests
import streamlit as st


BACKEND_URL_DEFAULT = os.environ.get("BACKEND_URL", "http://localhost:8000")


def get_backend_url() -> str:
    return st.session_state.get("backend_url", BACKEND_URL_DEFAULT).rstrip("/")


def fetch_json(endpoint: str) -> Optional[Dict[str, Any]]:
    try:
        response = requests.get(f"{get_backend_url()}{endpoint}", timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as exc:
        st.error(f"Request to {endpoint} failed: {exc}")
    return None


def post_json(endpoint: str, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    try:
        response = requests.post(f"{get_backend_url()}{endpoint}", json=payload, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as exc:
        st.error(f"Request to {endpoint} failed: {exc}")
    return None


def render_sensor_panel() -> None:
    st.subheader("Live Sensor Readings")
    snapshot = fetch_json("/sensors/latest")
    if snapshot and snapshot.get("latest"):
        latest = snapshot["latest"]
        col1, col2, col3 = st.columns(3)
        col1.metric("Soil Moisture (%)", f"{latest['soil_moisture']:.1f}")
        col2.metric("Temperature (°C)", f"{latest['temperature']:.1f}")
        col3.metric("Humidity (%)", f"{latest['humidity']:.1f}")
        st.caption(f"Timestamp: {latest['timestamp']:.0f}")
    else:
        st.info("No sensor data available yet.")

    history = fetch_json("/sensors/history")
    if history and history.get("readings"):
        history_df = pd.DataFrame(history["readings"])
        history_df = history_df.sort_values("timestamp")
        history_df["Timestamp"] = pd.to_datetime(history_df["timestamp"], unit="s")
        history_df = history_df.set_index("Timestamp")

        st.line_chart(history_df[["soil_moisture", "temperature", "humidity"]])

    st.subheader("Irrigation Control")
    current_state = snapshot.get("pump_state") if snapshot else None
    if current_state is not None:
        st.write(f"Pump State: **{'ON' if current_state else 'OFF'}**")

    col_a, col_b = st.columns(2)
    if col_a.button("Turn Pump ON"):
        result = post_json("/control", {"state": True})
        if result:
            st.success("Pump turned ON")
    if col_b.button("Turn Pump OFF"):
        result = post_json("/control", {"state": False})
        if result:
            st.success("Pump turned OFF")


def render_prediction_panel() -> None:
    st.subheader("Yield Prediction & Crop Recommendation")
    with st.form("prediction_form"):
        crop = st.selectbox(
            "Crop",
            options=["Wheat", "Rice", "Maize", "Soybean", "Cotton", "Barley", "Sugarcane"],
        )
        col1, col2 = st.columns(2)
        with col1:
            soil_moisture = st.slider("Soil Moisture (%)", min_value=0.0, max_value=100.0, value=40.0)
            temperature = st.slider("Temperature (°C)", min_value=0.0, max_value=50.0, value=28.0)
            humidity = st.slider("Humidity (%)", min_value=0.0, max_value=100.0, value=60.0)
        with col2:
            soil_ph = st.slider("Soil pH", min_value=4.0, max_value=9.0, value=6.5, step=0.1, 
                               help="Soil pH level (4.0=very acidic, 7.0=neutral, 9.0=very alkaline)")
            rainfall = st.number_input("Rainfall (mm)", min_value=0.0, value=150.0)
            area = st.number_input("Area (hectares)", min_value=0.1, value=2.0)
        
        # Language selector for regional language support
        language_options = {
            "English": "en",
            "हिंदी (Hindi)": "hi",
            "తెలుగు (Telugu)": "te",
            "தமிழ் (Tamil)": "ta",
            "ಕನ್ನಡ (Kannada)": "kn",
            "मराठी (Marathi)": "mr",
            "বাংলা (Bengali)": "bn",
            "ગુજરાતી (Gujarati)": "gu",
            "ਪੰਜਾਬੀ (Punjabi)": "pa",
            "മലയാളം (Malayalam)": "ml",
            "اردو (Urdu)": "ur",
        }
        selected_language_name = st.selectbox(
            "Voice Language (for audio alerts)",
            options=list(language_options.keys()),
            index=0,
        )
        language_code = language_options[selected_language_name]
        
        submitted = st.form_submit_button("Predict & Recommend")

    if submitted:
        payload = {
            "crop": crop,
            "soil_moisture": soil_moisture,
            "temperature": temperature,
            "humidity": humidity,
            "rainfall": rainfall,
            "area_hectares": area,
            "soil_ph": soil_ph,
            "language": language_code,
            "top_n": 3,
        }

        prediction = post_json("/predict", payload)
        recommendation = post_json("/recommend", payload)

        if prediction:
            st.metric(
                "Predicted Yield (tonnes)",
                f"{prediction['predicted_yield']:.2f}",
                "Meets target" if prediction["meets_threshold"] else "Below target",
            )
            if prediction.get("audio_url"):
                st.write("**Audio Alert:**")
                audio_url_full = f"{get_backend_url()}{prediction['audio_url']}"
                st.audio(audio_url_full)
                st.caption(f"Audio URL: {audio_url_full}")
            else:
                st.info("ℹ️ No audio was generated for this prediction.")

        if recommendation:
            st.write(f"Baseline Crop: **{recommendation['baseline_crop']}**")
            st.write(f"Baseline Yield: **{recommendation['baseline_yield']:.2f} tonnes**")
            st.write("**Top Alternative Crops (ranked by yield + suitability):**")
            
            # Display recommendations with suitability scores
            for index, item in enumerate(recommendation["alternatives"], start=1):
                suitability = item.get("suitability_score", 0.0)
                ph_score = item.get("ph_suitability", 0.0)
                weather_score = item.get("weather_suitability", 0.0)
                
                # Color indicator for suitability
                if suitability >= 0.7:
                    suitability_indicator = "🟢"
                    suitability_text = "Highly Suitable"
                elif suitability >= 0.5:
                    suitability_indicator = "🟡"
                    suitability_text = "Moderately Suitable"
                else:
                    suitability_indicator = "🔴"
                    suitability_text = "Less Suitable"
                
                with st.expander(f"{index}. {item['crop']} — {item['predicted_yield']:.2f} tonnes {suitability_indicator}"):
                    st.write(f"**Overall Suitability:** {suitability_text} ({suitability:.2f}/1.0)")
                    st.write(f"• pH Suitability: {ph_score:.2f}/1.0")
                    st.write(f"• Weather Suitability: {weather_score:.2f}/1.0")
                    st.write(f"• Predicted Yield: {item['predicted_yield']:.2f} tonnes")
            if recommendation.get("audio_url"):
                st.write("**Audio Recommendation:**")
                audio_url_full = f"{get_backend_url()}{recommendation['audio_url']}"
                st.audio(audio_url_full)
                st.caption(f"Audio URL: {audio_url_full}")
            else:
                st.info("ℹ️ No audio recommendation was generated.")


def render_weather_panel() -> None:
    st.subheader("Local Weather Snapshot")
    weather = fetch_json("/weather")
    if weather:
        col1, col2 = st.columns(2)
        col1.metric("Temperature (°C)", weather.get("temperature", "—"))
        col2.metric("Humidity (%)", weather.get("humidity", "—"))
    else:
        st.info("Weather service not configured.")


def main() -> None:
    st.set_page_config(page_title="Smart Agriculture Dashboard", layout="wide")
    st.title("Smart Agriculture Monitoring & Advisory")
    st.session_state.setdefault("backend_url", BACKEND_URL_DEFAULT)

    with st.sidebar:
        st.header("Settings")
        backend_url_default = get_backend_url()
        backend_url_input = st.text_input("Backend URL", backend_url_default)
        if backend_url_input and backend_url_input != backend_url_default:
            st.session_state["backend_url"] = backend_url_input

    col_left, col_right = st.columns((2, 1))
    with col_left:
        render_sensor_panel()
    with col_right:
        render_weather_panel()

    st.markdown("---")
    render_prediction_panel()


if __name__ == "__main__":
    main()

