from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field


class SensorPayload(BaseModel):
    soil_moisture: float = Field(..., ge=0)
    temperature: float = Field(..., ge=-40, le=80)
    humidity: float = Field(..., ge=0, le=100)


class SensorReadingResponse(SensorPayload):
    timestamp: float


class PredictionRequest(BaseModel):
    crop: str
    soil_moisture: float
    temperature: float
    humidity: float
    rainfall: float
    area_hectares: float
    soil_ph: float = Field(default=6.5, ge=4.0, le=9.0, description="Soil pH level (typically 4.0-9.0)")
    language: Optional[str] = Field(default="en", description="Language code for TTS (e.g., 'en', 'hi', 'te', 'ta', 'kn')")


class PredictionResponse(BaseModel):
    crop: str
    predicted_yield: float
    meets_threshold: bool
    audio_url: Optional[str] = None


class RecommendationRequest(PredictionRequest):
    top_n: int = Field(default=3, ge=1)


class RecommendationItem(BaseModel):
    crop: str
    predicted_yield: float
    suitability_score: float = Field(default=0.0, ge=0.0, le=1.0, description="Overall suitability score based on pH and weather (0.0-1.0)")
    ph_suitability: float = Field(default=0.0, ge=0.0, le=1.0, description="pH suitability score (0.0-1.0)")
    weather_suitability: float = Field(default=0.0, ge=0.0, le=1.0, description="Weather suitability score (0.0-1.0)")


class RecommendationResponse(BaseModel):
    baseline_crop: str
    baseline_yield: float
    alternatives: List[RecommendationItem]
    audio_url: Optional[str] = None


class PumpCommandRequest(BaseModel):
    state: Optional[bool] = None
    toggle: bool = False


class PumpCommandResponse(BaseModel):
    pump_state: bool


class SensorSnapshotResponse(BaseModel):
    latest: Optional[SensorReadingResponse]
    pump_state: bool


class SensorHistoryResponse(BaseModel):
    readings: List[SensorReadingResponse]


class WeatherResponse(BaseModel):
    temperature: Optional[float]
    humidity: Optional[float]

