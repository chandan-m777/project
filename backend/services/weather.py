import logging
from typing import Dict, Optional

import requests

LOGGER = logging.getLogger(__name__)


class OpenWeatherClient:
    BASE_URL = "https://api.openweathermap.org/data/2.5/weather"

    def __init__(self, api_key: str, units: str = "metric") -> None:
        self.api_key = api_key
        self.units = units

    def fetch_weather(self, latitude: float, longitude: float) -> Optional[Dict[str, float]]:
        """
        Retrieve temperature and humidity for given geo coordinates.
        """
        params = {
            "lat": latitude,
            "lon": longitude,
            "appid": self.api_key,
            "units": self.units,
        }
        try:
            response = requests.get(self.BASE_URL, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            main = data.get("main", {})
            weather = {
                "temperature": main.get("temp"),
                "humidity": main.get("humidity"),
            }
            return weather
        except requests.RequestException as exc:
            LOGGER.error("Failed to fetch weather data: %s", exc)
        return None


