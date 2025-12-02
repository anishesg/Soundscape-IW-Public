"""
Google Cloud APIs helper for location and places data
"""
import os
import requests
import logging
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class GoogleAPIs:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://maps.googleapis.com/maps/api"
    
    def reverse_geocode(self, latitude: float, longitude: float) -> Dict:
        """
        Get location information from coordinates using Geocoding API
        """
        logger.info(f"[GoogleAPIs] Reverse geocoding coordinates: ({latitude}, {longitude})")
        url = f"{self.base_url}/geocode/json"
        params = {
            "latlng": f"{latitude},{longitude}",
            "key": self.api_key
        }
        
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        
        if data.get("status") != "OK":
            logger.error(f"[GoogleAPIs] Geocoding API error: {data.get('status')}")
            raise Exception(f"Geocoding API error: {data.get('status')}")
        
        result = data.get("results", [{}])[0]
        
        # Extract useful location data
        location_data = {
            "formatted_address": result.get("formatted_address", ""),
            "address_components": result.get("address_components", []),
            "place_id": result.get("place_id", ""),
            "geometry": result.get("geometry", {})
        }
        
        # Extract city, state, country
        address_components = result.get("address_components", [])
        for component in address_components:
            types = component.get("types", [])
            if "locality" in types:
                location_data["city"] = component.get("long_name", "")
            elif "administrative_area_level_1" in types:
                location_data["state"] = component.get("long_name", "")
            elif "country" in types:
                location_data["country"] = component.get("long_name", "")
        
        logger.info(f"[GoogleAPIs] ✓ Location: {location_data.get('formatted_address', 'N/A')}")
        logger.info(f"[GoogleAPIs] City: {location_data.get('city', 'N/A')}, State: {location_data.get('state', 'N/A')}, Country: {location_data.get('country', 'N/A')}")
        
        return location_data
    
    def get_nearby_places(self, latitude: float, longitude: float, radius: int = 1000, place_type: str = None) -> Dict:
        """
        Get nearby places using Places API
        """
        url = f"{self.base_url}/place/nearbysearch/json"
        params = {
            "location": f"{latitude},{longitude}",
            "radius": radius,
            "key": self.api_key
        }
        
        if place_type:
            params["type"] = place_type
        
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        
        if data.get("status") not in ["OK", "ZERO_RESULTS"]:
            raise Exception(f"Places API error: {data.get('status')}")
        
        places = []
        for item in data.get("results", [])[:5]:  # Limit to top 5
            places.append({
                "name": item.get("name", ""),
                "types": item.get("types", []),
                "vicinity": item.get("vicinity", ""),
                "rating": item.get("rating", 0)
            })
        
        return {
            "places": places,
            "count": len(places)
        }
    
    def get_place_details(self, place_id: str) -> Dict:
        """
        Get detailed information about a specific place
        """
        url = f"{self.base_url}/place/details/json"
        params = {
            "place_id": place_id,
            "fields": "name,formatted_address,types,rating,user_ratings_total,photos",
            "key": self.api_key
        }
        
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        
        if data.get("status") != "OK":
            raise Exception(f"Place Details API error: {data.get('status')}")
        
        return data.get("result", {})

