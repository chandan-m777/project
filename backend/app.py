from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import Settings, load_settings
from .ml_model.model import CropYieldModel
from .schemas import (
    PredictionRequest,
    PredictionResponse,
    RecommendationItem,
    RecommendationRequest,
    RecommendationResponse,
    SensorHistoryResponse,
    SensorPayload,
    SensorReadingResponse,
    SensorSnapshotResponse,
    PumpCommandRequest,
    PumpCommandResponse,
    WeatherResponse,
)
from .services.crop_suitability import CropSuitabilityService
from .services.data_store import SensorDataStore, SensorReading
from .services.mqtt_client import MQTTClient
from .services.tts import TextToSpeechService
from .services.weather import OpenWeatherClient


LOGGER = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


def get_read_only_settings() -> Settings:
    return settings


settings = load_settings()
sensor_store = SensorDataStore()
tts_service = TextToSpeechService(output_dir=settings.tts_output_dir, language=settings.tts_language)
model = CropYieldModel(dataset_path=settings.dataset_path, model_dir=settings.model_dir)
weather_client: Optional[OpenWeatherClient] = (
    OpenWeatherClient(settings.openweather_api_key) if settings.openweather_api_key else None
)
mqtt_client: Optional[MQTTClient] = None

STATIC_DIR = settings.base_dir / "backend" / "static"


def _serialize_reading(reading_dict: Dict[str, Any]) -> SensorReadingResponse:
    return SensorReadingResponse(
        soil_moisture=reading_dict["soil_moisture"],
        temperature=reading_dict["temperature"],
        humidity=reading_dict["humidity"],
        timestamp=reading_dict["timestamp"],
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    model.ensure_model()

    loop = asyncio.get_running_loop()

    def handle_sensor_payload(payload: Dict[str, Any]) -> None:
        try:
            reading = SensorPayload(**payload)
        except Exception as exc:  # pylint: disable=broad-except
            LOGGER.error("Invalid sensor payload via MQTT: %s", exc)
            return

        coroutine = sensor_store.update_reading(
            soil_moisture=reading.soil_moisture,
            temperature=reading.temperature,
            humidity=reading.humidity,
        )
        asyncio.run_coroutine_threadsafe(coroutine, loop)

    global mqtt_client  # pylint: disable=global-statement
    if settings.mqtt_broker_host:
        mqtt_client = MQTTClient(
            broker_host=settings.mqtt_broker_host,
            broker_port=settings.mqtt_broker_port,
            sensor_topic=settings.mqtt_sensor_topic,
            command_topic=settings.mqtt_command_topic,
            on_sensor_payload=handle_sensor_payload,
        )
        mqtt_client.start()

    try:
        yield
    finally:
        if mqtt_client:
            mqtt_client.stop()


app = FastAPI(title="Smart Agriculture Backend", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount(
    "/static",
    StaticFiles(directory=STATIC_DIR),
    name="static",
)


@app.get("/health", tags=["system"])
async def health_check() -> Dict[str, str]:
    return {"status": "ok"}


@app.post(
    "/sensors/ingest",
    response_model=SensorReadingResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["sensors"],
)
async def ingest_sensor_payload(payload: SensorPayload) -> SensorReadingResponse:
    reading = await sensor_store.update_reading(
        soil_moisture=payload.soil_moisture,
        temperature=payload.temperature,
        humidity=payload.humidity,
    )
    return _serialize_reading(reading.to_dict())


@app.get("/sensors/latest", response_model=SensorSnapshotResponse, tags=["sensors"])
async def get_latest_sensor_snapshot() -> SensorSnapshotResponse:
    snapshot = await sensor_store.get_snapshot()
    latest = snapshot["latest"]
    return SensorSnapshotResponse(
        latest=_serialize_reading(latest) if latest else None,
        pump_state=snapshot["pump_state"],
    )


@app.get("/sensors/history", response_model=SensorHistoryResponse, tags=["sensors"])
async def get_sensor_history() -> SensorHistoryResponse:
    history = await sensor_store.get_history()
    readings = [_serialize_reading(entry) for entry in history]
    return SensorHistoryResponse(readings=readings)


@app.get("/weather", response_model=WeatherResponse, tags=["weather"])
async def get_weather(settings: Settings = Depends(get_read_only_settings)) -> WeatherResponse:
    if not weather_client:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Weather service not configured")
    latitude = settings.default_latitude
    longitude = settings.default_longitude
    if latitude is None or longitude is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Default location not configured",
        )
    result = weather_client.fetch_weather(latitude=latitude, longitude=longitude)
    if result is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Failed to fetch weather data")
    return WeatherResponse(**result)


@app.post("/predict", response_model=PredictionResponse, tags=["ml"])
async def predict_yield(request: PredictionRequest) -> PredictionResponse:
    payload = request.dict()
    language = payload.pop("language", "en")
    predicted = model.predict(payload)
    meets_threshold = predicted >= settings.yield_threshold

    audio_url = None
    # Generate audio alert when yield is below threshold
    if not meets_threshold:
        message = (
            f"The predicted yield for {request.crop} is {predicted:.2f} tonnes, "
            f"which is below the threshold of {settings.yield_threshold:.2f}."
        )
        audio_url = _synthesize_message(message, language=language)
        if audio_url is None:
            LOGGER.warning("Failed to generate TTS audio for prediction warning")
    # Also generate a success message when yield meets threshold (optional)
    else:
        message = (
            f"Good news! The predicted yield for {request.crop} is {predicted:.2f} tonnes, "
            f"which meets the threshold of {settings.yield_threshold:.2f}."
        )
        audio_url = _synthesize_message(message, language=language)
        if audio_url is None:
            LOGGER.warning("Failed to generate TTS audio for prediction success")

    return PredictionResponse(
        crop=request.crop,
        predicted_yield=predicted,
        meets_threshold=meets_threshold,
        audio_url=audio_url,
    )


@app.post("/recommend", response_model=RecommendationResponse, tags=["ml"])
async def recommend_crops(request: RecommendationRequest) -> RecommendationResponse:
    request_payload = request.dict()
    top_n = request_payload.pop("top_n")
    language = request_payload.pop("language", "en")
    baseline_payload = request_payload

    # Extract pH, temperature, and rainfall for suitability analysis
    soil_ph = baseline_payload.get("soil_ph", 6.5)
    temperature = baseline_payload.get("temperature", 25.0)
    rainfall = baseline_payload.get("rainfall", 150.0)

    baseline_yield = model.predict(baseline_payload)
    
    # Get all alternative crops with yield predictions
    alternatives_raw = model.recommend_alternatives(baseline_payload, top_n=10)  # Get more candidates
    
    # Calculate suitability scores and combine with yield predictions
    scored_crops = []
    for crop_name, yield_value in alternatives_raw:
        # Calculate suitability scores
        ph_score = CropSuitabilityService.get_ph_suitability_score(crop_name, soil_ph)
        weather_score = CropSuitabilityService.get_weather_suitability_score(
            crop_name, temperature, rainfall
        )
        overall_suitability = CropSuitabilityService.calculate_overall_suitability(
            crop_name, soil_ph, temperature, rainfall
        )
        
        # Combined score: 60% yield prediction + 40% suitability
        # Normalize yield to 0-1 scale (assuming max yield ~15 tonnes for scoring)
        normalized_yield = min(yield_value / 15.0, 1.0)
        combined_score = (normalized_yield * 0.6) + (overall_suitability * 0.4)
        
        scored_crops.append({
            "crop": crop_name,
            "predicted_yield": yield_value,
            "suitability_score": overall_suitability,
            "ph_suitability": ph_score,
            "weather_suitability": weather_score,
            "combined_score": combined_score,
        })
    
    # Sort by combined score (yield + suitability) and take top N
    scored_crops.sort(key=lambda x: x["combined_score"], reverse=True)
    top_crops = scored_crops[:top_n]
    
    # Build recommendation items
    alternatives = [
        RecommendationItem(
            crop=item["crop"],
            predicted_yield=item["predicted_yield"],
            suitability_score=round(item["suitability_score"], 2),
            ph_suitability=round(item["ph_suitability"], 2),
            weather_suitability=round(item["weather_suitability"], 2),
        )
        for item in top_crops
    ]

    audio_url = None
    if baseline_yield < settings.yield_threshold and alternatives:
        best = alternatives[0]
        ph_range = CropSuitabilityService.get_optimal_ph_range(best.crop)
        ph_info = f" (optimal pH: {ph_range[0]}-{ph_range[1]})" if ph_range else ""
        message = (
            f"Consider switching to {best.crop}{ph_info}. "
            f"It is expected to yield approximately {best.predicted_yield:.2f} tonnes "
            f"with a suitability score of {best.suitability_score:.2f} based on your soil pH and weather conditions."
        )
        audio_url = _synthesize_message(message, language=language)

    return RecommendationResponse(
        baseline_crop=request.crop,
        baseline_yield=baseline_yield,
        alternatives=alternatives,
        audio_url=audio_url,
    )


@app.post("/control", response_model=PumpCommandResponse, tags=["control"])
async def control_irrigation(command: PumpCommandRequest) -> PumpCommandResponse:
    if command.toggle:
        state = await sensor_store.toggle_pump()
    elif command.state is not None:
        await sensor_store.set_pump_state(command.state)
        state = command.state
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either state or toggle must be provided.",
        )

    if mqtt_client:
        mqtt_client.publish_command({"pump_state": state})

    return PumpCommandResponse(pump_state=state)


@app.get("/control/state", response_model=PumpCommandResponse, tags=["control"])
async def get_pump_state() -> PumpCommandResponse:
    snapshot = await sensor_store.get_snapshot()
    return PumpCommandResponse(pump_state=snapshot["pump_state"])


def _synthesize_message(message: str, language: str = "en") -> Optional[str]:
    try:
        audio_path = tts_service.synthesize(message=message, language=language)
        rel_path = audio_path.relative_to(STATIC_DIR)
        return f"/static/{rel_path.as_posix()}"
    except Exception as exc:  # pylint: disable=broad-except
        LOGGER.error("Failed to generate TTS audio: %s", exc)
    return None


def create_app() -> FastAPI:
    return app

