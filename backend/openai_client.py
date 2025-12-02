"""
OpenAI API client for image analysis and song recommendation
"""
import os
import base64
import logging
from typing import Dict, Optional
from openai import OpenAI

logger = logging.getLogger(__name__)


class OpenAIClient:
    def __init__(self, api_key: str):
        self.client = OpenAI(api_key=api_key)
    
    def analyze_image_and_recommend_song(
        self, 
        image_path: str, 
        location_data: Dict, 
        weather_data: Dict
    ) -> Dict:
        """
        Analyze image with location and weather context, then recommend a song
        """
        # Read and encode image
        import mimetypes
        with open(image_path, "rb") as image_file:
            image_data = base64.b64encode(image_file.read()).decode('utf-8')
        
        # Detect image MIME type
        mime_type, _ = mimetypes.guess_type(image_path)
        if not mime_type or not mime_type.startswith('image/'):
            mime_type = 'image/jpeg'  # Default to JPEG
        
        # Build context from location and weather
        location_context = self._build_location_context(location_data)
        weather_context = self._build_weather_context(weather_data)
        
        # Create the prompt
        system_prompt = """You are a music recommendation expert. Analyze the provided image along with the location and weather context, and recommend a single, specific song that would perfectly match this moment and atmosphere.

Consider:
- The visual elements in the image (mood, setting, time of day, activities)
- The location context (city, type of place, nearby venues)
- The weather conditions (temperature, conditions, how it affects the mood)
- The overall atmosphere and vibe

Return a JSON object with:
- "song_title": The exact title of the song
- "artist": The artist name
- "reasoning": A brief explanation (2-3 sentences) of why this song fits
- "mood": The mood/atmosphere this song creates (e.g., "energetic", "relaxed", "nostalgic", "uplifting")
- "genre": The genre of the song

Be specific - recommend actual songs, not just genres or moods."""

        user_prompt = f"""Analyze this image and recommend a song.

Location Context:
{location_context}

Weather Context:
{weather_context}

Please recommend a specific song that would enhance this moment."""

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",  # GPT-4 with vision capabilities
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": [
                        {"type": "text", "text": user_prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{image_data}"
                            }
                        }
                    ]}
                ],
                response_format={"type": "json_object"},
                temperature=0.7,
                max_tokens=500
            )
            
            import json
            result = json.loads(response.choices[0].message.content)
            return result
            
        except Exception as e:
            raise Exception(f"OpenAI API error: {str(e)}")
    
    def _build_location_context(self, location_data: Dict) -> str:
        """Build a readable location context string"""
        parts = []
        if location_data.get("formatted_address"):
            parts.append(f"Address: {location_data['formatted_address']}")
        if location_data.get("city"):
            parts.append(f"City: {location_data['city']}")
        if location_data.get("state"):
            parts.append(f"State/Region: {location_data['state']}")
        if location_data.get("country"):
            parts.append(f"Country: {location_data['country']}")
        
        return "\n".join(parts) if parts else "Location: Unknown"
    
    def _build_weather_context(self, weather_data: Dict) -> str:
        """Build a readable weather context string"""
        parts = []
        if "temperature" in weather_data:
            unit = weather_data.get("temperature_unit", "CELSIUS")
            temp_symbol = "°C" if unit == "CELSIUS" else "°F"
            parts.append(f"Temperature: {weather_data['temperature']}{temp_symbol}")
        if "condition" in weather_data:
            parts.append(f"Condition: {weather_data['condition']}")
        if "description" in weather_data:
            parts.append(f"Description: {weather_data['description']}")
        if "feels_like" in weather_data:
            unit = weather_data.get("temperature_unit", "CELSIUS")
            temp_symbol = "°C" if unit == "CELSIUS" else "°F"
            parts.append(f"Feels Like: {weather_data['feels_like']}{temp_symbol}")
        if "wind_speed" in weather_data:
            wind_unit = weather_data.get("wind_speed_unit", "")
            parts.append(f"Wind Speed: {weather_data['wind_speed']} {wind_unit}")
        if "humidity" in weather_data:
            parts.append(f"Humidity: {weather_data['humidity']}%")
        if "cloud_cover" in weather_data:
            parts.append(f"Cloud Cover: {weather_data['cloud_cover']}%")
        
        return "\n".join(parts) if parts else "Weather: Unknown"
    
    def recommend_song_from_context(
        self,
        user_selections: list[str],
        location_data: Dict,
        weather_data: Dict
    ) -> Dict:
        """
        Recommend song based on user selections, location, and weather
        (No image needed for MVP)
        """
        logger.info("[OpenAI] Starting song recommendation from context")
        logger.info(f"[OpenAI] User selections: {user_selections}")
        
        # Build context
        location_context = self._build_location_context(location_data)
        weather_context = self._build_weather_context(weather_data)
        selections_context = f"User selected: {', '.join(user_selections)}" if user_selections else ""
        
        logger.info(f"[OpenAI] Location context: {location_context[:100]}...")
        logger.info(f"[OpenAI] Weather context: {weather_context[:100]}...")
        
        system_prompt = """You are a music recommendation expert. Based on the user's music preferences, location, and weather context, recommend a single, specific song that would perfectly match this moment.

Consider:
- The user's selected genres/instruments/vibes
- The location context (city, type of place, nearby venues)
- The weather conditions (temperature, conditions, how it affects the mood)
- The overall atmosphere and vibe

Return a JSON object with:
- "song_title": The exact title of the song
- "artist": The artist name
- "reasoning": A brief explanation (2-3 sentences) of why this song fits
- "mood": The mood/atmosphere this song creates
- "genre": The genre of the song

Be specific - recommend actual songs, not just genres or moods."""

        user_prompt = f"""Recommend a song based on:

User Preferences:
{selections_context}

Location Context:
{location_context}

Weather Context:
{weather_context}

Please recommend a specific song that would enhance this moment."""

        try:
            logger.info("[OpenAI] Calling GPT-4o API for song recommendation...")
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.7,
                max_tokens=500
            )
            
            import json
            result = json.loads(response.choices[0].message.content)
            logger.info(f"[OpenAI] ✓ Recommendation received: {result.get('song_title', 'N/A')} by {result.get('artist', 'N/A')}")
            return result
            
        except Exception as e:
            logger.error(f"[OpenAI] ERROR: {str(e)}")
            raise Exception(f"OpenAI API error: {str(e)}")

