"""
Weather API helper - using Google Weather API
"""
import os
import requests
import logging
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class WeatherAPI:
    def __init__(self, api_key: str):
        """
        Initialize WeatherAPI with Google API key
        
        Args:
            api_key: Google API key (same as used for other Google services)
        """
        if not api_key:
            raise ValueError("Google API key is required for weather API")
        self.api_key = api_key
        self.base_url = "https://weather.googleapis.com/v1"
    
    def get_weather(self, latitude: float, longitude: float, units_system: str = "METRIC") -> Dict:
        """
        Get current weather data from coordinates using Google Weather API
        
        Args:
            latitude: Latitude coordinate
            longitude: Longitude coordinate
            units_system: "METRIC" or "IMPERIAL" (default: METRIC)
        
        Returns:
            Dictionary with weather data
        """
        logger.info(f"[WeatherAPI] Getting weather for coordinates: ({latitude}, {longitude})")
        url = f"{self.base_url}/currentConditions:lookup"
        params = {
            "key": self.api_key,
            "location.latitude": latitude,
            "location.longitude": longitude,
            "unitsSystem": units_system
        }
        
        try:
            response = requests.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            logger.info("[WeatherAPI] Weather data received from API")
            
            # Extract and format weather data
            weather_condition = data.get("weatherCondition", {})
            temperature = data.get("temperature", {})
            feels_like = data.get("feelsLikeTemperature", {})
            wind = data.get("wind", {})
            precipitation = data.get("precipitation", {})
            air_pressure = data.get("airPressure", {})
            visibility = data.get("visibility", {})
            
            weather_result = {
                "temperature": temperature.get("degrees", 0),
                "temperature_unit": temperature.get("unit", "CELSIUS"),
                "condition": weather_condition.get("type", ""),
                "description": weather_condition.get("description", {}).get("text", ""),
                "feels_like": feels_like.get("degrees", 0),
                "humidity": data.get("relativeHumidity", 0),
                "wind_speed": wind.get("speed", {}).get("value", 0),
                "wind_speed_unit": wind.get("speed", {}).get("unit", ""),
                "wind_direction": wind.get("direction", {}).get("cardinal", ""),
                "wind_gust": wind.get("gust", {}).get("value", 0) if wind.get("gust") else None,
                "pressure": air_pressure.get("meanSeaLevelMillibars", 0),
                "visibility": visibility.get("distance", 0),
                "visibility_unit": visibility.get("unit", ""),
                "cloud_cover": data.get("cloudCover", 0),
                "uv_index": data.get("uvIndex", 0),
                "precipitation_probability": precipitation.get("probability", {}).get("percent", 0),
                "is_daytime": data.get("isDaytime", True),
                "time_zone": data.get("timeZone", {}).get("id", "")
            }
            logger.info(f"[WeatherAPI] ✓ Weather: {weather_result.get('condition', 'N/A')}, {weather_result.get('temperature', 'N/A')}°C, Humidity: {weather_result.get('humidity', 'N/A')}%")
            return weather_result
        except requests.exceptions.HTTPError as e:
            error_msg = f"Weather API HTTP error: {e}"
            if e.response is not None:
                try:
                    error_data = e.response.json()
                    error_msg += f" - {error_data}"
                except:
                    error_msg += f" - {e.response.text}"
            print(error_msg)
            raise Exception(error_msg)
        except Exception as e:
            error_msg = f"Weather API error: {str(e)}"
            print(error_msg)
            raise Exception(error_msg)

