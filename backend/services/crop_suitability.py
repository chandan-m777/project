"""
Crop suitability service that evaluates crops based on soil pH and weather conditions.
Provides optimal pH ranges and weather preferences for different crops.
"""

from typing import Dict, List, Optional, Tuple


class CropSuitabilityService:
    """
    Service to evaluate crop suitability based on soil pH and weather conditions.
    """

    # Optimal soil pH ranges for different crops (min, max)
    # Based on agricultural research and best practices
    CROP_PH_RANGES: Dict[str, Tuple[float, float]] = {
        "Wheat": (6.0, 7.5),  # Prefers neutral to slightly alkaline
        "Rice": (5.0, 7.5),  # Tolerates slightly acidic to neutral
        "Maize": (5.8, 7.0),  # Prefers slightly acidic to neutral
        "Soybean": (6.0, 7.0),  # Prefers neutral
        "Cotton": (5.5, 8.0),  # Wide tolerance range
        "Barley": (6.5, 8.0),  # Prefers neutral to alkaline
        "Sugarcane": (6.0, 7.5),  # Prefers neutral to slightly alkaline
    }

    # Optimal temperature ranges (°C) for different crops
    CROP_TEMPERATURE_RANGES: Dict[str, Tuple[float, float]] = {
        "Wheat": (15, 25),  # Cool season crop
        "Rice": (20, 35),  # Warm season crop
        "Maize": (18, 27),  # Moderate temperatures
        "Soybean": (20, 30),  # Warm season
        "Cotton": (21, 30),  # Warm season
        "Barley": (15, 22),  # Cool season
        "Sugarcane": (26, 32),  # Hot, tropical
    }

    # Optimal rainfall ranges (mm) for different crops
    CROP_RAINFALL_RANGES: Dict[str, Tuple[float, float]] = {
        "Wheat": (300, 900),  # Moderate rainfall
        "Rice": (1000, 2000),  # High rainfall (flooded)
        "Maize": (500, 800),  # Moderate to high
        "Soybean": (450, 700),  # Moderate
        "Cotton": (400, 1000),  # Moderate to high
        "Barley": (300, 700),  # Moderate
        "Sugarcane": (1500, 2500),  # Very high rainfall
    }

    @classmethod
    def get_ph_suitability_score(cls, crop: str, soil_ph: float) -> float:
        """
        Calculate pH suitability score for a crop (0.0 to 1.0).
        Returns 1.0 if pH is optimal, decreasing as it moves away from optimal range.
        """
        if crop not in cls.CROP_PH_RANGES:
            return 0.5  # Neutral score for unknown crops

        ph_min, ph_max = cls.CROP_PH_RANGES[crop]
        ph_optimal = (ph_min + ph_max) / 2.0

        if ph_min <= soil_ph <= ph_max:
            # Within optimal range
            distance_from_optimal = abs(soil_ph - ph_optimal)
            range_width = ph_max - ph_min
            # Score decreases as distance from optimal increases
            score = 1.0 - (distance_from_optimal / (range_width / 2))
            return max(0.5, score)  # Minimum score of 0.5 if within range
        else:
            # Outside optimal range
            if soil_ph < ph_min:
                distance = ph_min - soil_ph
            else:
                distance = soil_ph - ph_max
            # Score decreases exponentially with distance
            score = 1.0 / (1.0 + distance * 2)
            return max(0.0, min(0.5, score))

    @classmethod
    def get_weather_suitability_score(
        cls, crop: str, temperature: float, rainfall: float
    ) -> float:
        """
        Calculate weather suitability score based on temperature and rainfall.
        Returns a score from 0.0 to 1.0.
        """
        if crop not in cls.CROP_TEMPERATURE_RANGES:
            return 0.5

        # Temperature suitability
        temp_min, temp_max = cls.CROP_TEMPERATURE_RANGES[crop]
        temp_optimal = (temp_min + temp_max) / 2.0

        if temp_min <= temperature <= temp_max:
            temp_distance = abs(temperature - temp_optimal)
            temp_range = temp_max - temp_min
            temp_score = 1.0 - (temp_distance / (temp_range / 2))
            temp_score = max(0.5, temp_score)
        else:
            if temperature < temp_min:
                temp_distance = temp_min - temperature
            else:
                temp_distance = temperature - temp_max
            temp_score = 1.0 / (1.0 + temp_distance * 0.5)
            temp_score = max(0.0, min(0.5, temp_score))

        # Rainfall suitability
        if crop in cls.CROP_RAINFALL_RANGES:
            rain_min, rain_max = cls.CROP_RAINFALL_RANGES[crop]
            rain_optimal = (rain_min + rain_max) / 2.0

            if rain_min <= rainfall <= rain_max:
                rain_distance = abs(rainfall - rain_optimal)
                rain_range = rain_max - rain_min
                rain_score = 1.0 - (rain_distance / (rain_range / 2))
                rain_score = max(0.5, rain_score)
            else:
                if rainfall < rain_min:
                    rain_distance = rain_min - rainfall
                else:
                    rain_distance = rainfall - rain_max
                rain_score = 1.0 / (1.0 + rain_distance / 100)
                rain_score = max(0.0, min(0.5, rain_score))
        else:
            rain_score = 0.5

        # Combined weather score (weighted average)
        return (temp_score * 0.6 + rain_score * 0.4)

    @classmethod
    def calculate_overall_suitability(
        cls,
        crop: str,
        soil_ph: float,
        temperature: float,
        rainfall: float,
    ) -> float:
        """
        Calculate overall suitability score combining pH and weather factors.
        Returns a score from 0.0 to 1.0.
        """
        ph_score = cls.get_ph_suitability_score(crop, soil_ph)
        weather_score = cls.get_weather_suitability_score(crop, temperature, rainfall)

        # Weighted combination: pH (40%) + Weather (60%)
        overall_score = (ph_score * 0.4) + (weather_score * 0.6)
        return overall_score

    @classmethod
    def get_optimal_ph_range(cls, crop: str) -> Optional[Tuple[float, float]]:
        """Get optimal pH range for a crop."""
        return cls.CROP_PH_RANGES.get(crop)

    @classmethod
    def is_ph_suitable(cls, crop: str, soil_ph: float, tolerance: float = 1.0) -> bool:
        """
        Check if soil pH is suitable for a crop within a tolerance range.
        """
        if crop not in cls.CROP_PH_RANGES:
            return True  # Assume suitable if unknown

        ph_min, ph_max = cls.CROP_PH_RANGES[crop]
        # Expand range by tolerance
        return (ph_min - tolerance) <= soil_ph <= (ph_max + tolerance)




