from __future__ import annotations

import asyncio
import time
from collections import deque
from dataclasses import dataclass, field, asdict
from typing import Deque, Dict, List, Optional


@dataclass
class SensorReading:
    soil_moisture: float
    temperature: float
    humidity: float
    timestamp: float = field(default_factory=lambda: time.time())

    def to_dict(self) -> Dict[str, float]:
        return asdict(self)


class SensorDataStore:
    """
    Async-safe store for live IoT sensor data, irrigation state, and history.
    """

    def __init__(self, maxlen: int = 500) -> None:
        self._latest: Optional[SensorReading] = None
        self._pump_state: bool = False
        self._history: Deque[SensorReading] = deque(maxlen=maxlen)
        self._lock = asyncio.Lock()

    async def update_reading(
        self, soil_moisture: float, temperature: float, humidity: float
    ) -> SensorReading:
        reading = SensorReading(
            soil_moisture=soil_moisture,
            temperature=temperature,
            humidity=humidity,
        )
        async with self._lock:
            self._latest = reading
            self._history.append(reading)
        return reading

    async def set_pump_state(self, state: bool) -> None:
        async with self._lock:
            self._pump_state = state

    async def toggle_pump(self) -> bool:
        async with self._lock:
            self._pump_state = not self._pump_state
            return self._pump_state

    async def get_snapshot(self) -> Dict[str, Optional[float]]:
        async with self._lock:
            latest = self._latest.to_dict() if self._latest else None
            pump_state = self._pump_state
        return {
            "latest": latest,
            "pump_state": pump_state,
        }

    async def get_history(self) -> List[Dict[str, float]]:
        async with self._lock:
            return [reading.to_dict() for reading in self._history]


