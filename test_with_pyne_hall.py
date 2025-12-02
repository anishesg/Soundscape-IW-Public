"""
Test script using the pyne_hall.jpeg image
"""
import requests
import json
import os
from pathlib import Path

# Configuration
API_URL = "http://localhost:8080"
LATITUDE = 40.35  # From dummy_data.txt
LONGITUDE = -74.66  # From dummy_data.txt
IMAGE_PATH = Path("dummy_data/pyne_hall.jpeg")

def test_analyze_with_pyne_hall():
    """Test the /analyze endpoint with pyne_hall.jpeg"""
    print("=" * 60)
    print("Testing /analyze endpoint with pyne_hall.jpeg")
    print("=" * 60)
    print(f"Using coordinates: {LATITUDE}, {LONGITUDE}")
    print(f"Using image: {IMAGE_PATH}")
    
    if not IMAGE_PATH.exists():
        print(f"❌ Error: Image file not found at {IMAGE_PATH}")
        return False
    
    try:
        with open(IMAGE_PATH, "rb") as image_file:
            files = {"image": image_file}
            data = {
                "latitude": LATITUDE,
                "longitude": LONGITUDE
            }
            
            print("\nSending request...")
            print("This may take a minute (downloading MP3)...")
            response = requests.post(f"{API_URL}/analyze", files=files, data=data, timeout=300)
            
            print(f"\nStatus Code: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print("\n" + "=" * 60)
                print("SUCCESS! Response:")
                print("=" * 60)
                
                # Print key information
                if "song_recommendation" in result:
                    rec = result["song_recommendation"]
                    print("\n" + "-" * 60)
                    print("SONG RECOMMENDATION:")
                    print("-" * 60)
                    print(f"Song: {rec.get('song_title', 'N/A')}")
                    print(f"Artist: {rec.get('artist', 'N/A')}")
                    print(f"Mood: {rec.get('mood', 'N/A')}")
                    print(f"Genre: {rec.get('genre', 'N/A')}")
                    print(f"Reasoning: {rec.get('reasoning', 'N/A')}")
                
                if "mp3_path" in result:
                    print("\n" + "-" * 60)
                    print("MP3 FILE:")
                    print("-" * 60)
                    print(f"Path: {result['mp3_path']}")
                    print(f"Filename: {result.get('mp3_filename', 'N/A')}")
                    print(f"URL: {result.get('mp3_url', 'N/A')}")
                    
                    # Check if file exists
                    mp3_path = Path(result['mp3_path'])
                    if mp3_path.exists():
                        file_size = mp3_path.stat().st_size / (1024 * 1024)  # Size in MB
                        print(f"✅ File exists! Size: {file_size:.2f} MB")
                    else:
                        print(f"❌ File not found at {mp3_path}")
                
                if "location_data" in result:
                    loc = result["location_data"]
                    print("\n" + "-" * 60)
                    print("LOCATION DATA:")
                    print("-" * 60)
                    print(f"Address: {loc.get('formatted_address', 'N/A')}")
                    print(f"City: {loc.get('city', 'N/A')}")
                    print(f"State: {loc.get('state', 'N/A')}")
                    print(f"Country: {loc.get('country', 'N/A')}")
                
                if "weather_data" in result:
                    weather = result["weather_data"]
                    print("\n" + "-" * 60)
                    print("WEATHER DATA:")
                    print("-" * 60)
                    print(f"Temperature: {weather.get('temperature', 'N/A')} {weather.get('temperature_unit', '')}")
                    print(f"Condition: {weather.get('condition', 'N/A')}")
                    print(f"Description: {weather.get('description', 'N/A')}")
                
                return True
            else:
                print(f"\nError Response: {response.text}")
                return False
                
    except requests.exceptions.Timeout:
        print("\nRequest timed out. The API might be processing...")
        return False
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("Soundscape API Test - Pyne Hall Image")
    print("=" * 60)
    
    # Test health check first
    try:
        response = requests.get(f"{API_URL}/health")
        if response.status_code != 200:
            print("\n❌ Health check failed. Is the server running?")
            print("Start the server with: cd backend && source ../venv/bin/activate && python main.py")
            exit(1)
    except Exception as e:
        print(f"\n❌ Cannot connect to server: {e}")
        print("Start the server with: cd backend && source ../venv/bin/activate && python main.py")
        exit(1)
    
    # Test analyze endpoint
    success = test_analyze_with_pyne_hall()
    
    print("\n" + "=" * 60)
    if success:
        print("✅ Test completed successfully!")
    else:
        print("❌ Test failed. Check the errors above.")
    print("=" * 60)
