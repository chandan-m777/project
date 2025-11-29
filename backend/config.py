from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from pydantic import BaseSettings, Field


class Settings(BaseSettings):
    """
    Runtime configuration loaded from environment variables or .env file.
    """

    base_dir: Path = Field(default_factory=lambda: Path(__file__).resolve().parents[1])

    # Model & dataset configuration
    dataset_path: Path = Field(default=None)
    model_dir: Path = Field(default=None)
    yield_threshold: float = Field(default=6.0)

    # Weather API
    openweather_api_key: Optional[str] = Field(default=None)
    default_latitude: Optional[float] = Field(default=None)
    default_longitude: Optional[float] = Field(default=None)

    # MQTT
    mqtt_broker_host: Optional[str] = Field(default=None)
    mqtt_broker_port: int = Field(default=1883)
    mqtt_sensor_topic: str = Field(default="farm/sensors")
    mqtt_command_topic: str = Field(default="farm/commands")

    # Text-to-Speech
    tts_language: str = Field(default="en")
    tts_output_dir: Path = Field(default=None)

    class Config:
        env_file = Path(__file__).parent / ".env"
        env_file_encoding = "utf-8"

    def populate_defaults(self) -> None:
        """
        Fill derived defaults that depend on base_dir.
        """
        if self.dataset_path is None:
            self.dataset_path = self.base_dir / "dataset" / "sample_crop_data.csv"
        if self.model_dir is None:
            self.model_dir = self.base_dir / "backend" / "ml_model"
        if self.tts_output_dir is None:
            self.tts_output_dir = self.base_dir / "backend" / "static" / "tts"


def load_settings() -> Settings:
    settings = Settings()
    settings.populate_defaults()
    # Ensure resolved paths exist
    os.makedirs(settings.tts_output_dir, exist_ok=True)
    os.makedirs(settings.model_dir, exist_ok=True)
    return settings

