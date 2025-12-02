"""
Test script to make a sample request to the Soundscape API
Uses coordinates from dummy_data.txt
"""
import requests
import json
import os
from pathlib import Path

# Configuration
API_URL = "http://localhost:8080"
LATITUDE = 40.35  # From dummy_data.txt
LONGITUDE = -74.66  # From dummy_data.txt

# Create a simple test image (1x1 pixel PNG) if no image is available
# In a real scenario, you'd use an actual image file
def create_test_image():
    """Create a minimal test image"""
    from PIL import Image
    img = Image.new('RGB', (100, 100), color='lightblue')
    test_image_path = Path("test_image.png")
    img.save(test_image_path)
    return test_image_path

def test_health_check():
    """Test the health check endpoint"""
    print("=" * 60)
    print("Testing /health endpoint...")
    print("=" * 60)
    try:
        response = requests.get(f"{API_URL}/health")
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.status_code == 200
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_analyze_endpoint(image_path):
    """Test the /analyze endpoint"""
    print("\n" + "=" * 60)
    print("Testing /analyze endpoint...")
    print("=" * 60)
    print(f"Using coordinates: {LATITUDE}, {LONGITUDE}")
    print(f"Using image: {image_path}")
    
    try:
        with open(image_path, "rb") as image_file:
            files = {"image": image_file}
            data = {
                "latitude": LATITUDE,
                "longitude": LONGITUDE,
                "download_mp3": False  # Set to True if you want to download MP3
            }
            
            print("\nSending request...")
            response = requests.post(f"{API_URL}/analyze", files=files, data=data, timeout=120)
            
            print(f"\nStatus Code: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print("\n" + "=" * 60)
                print("SUCCESS! Response:")
                print("=" * 60)
                print(json.dumps(result, indent=2))
                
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
                
                if "youtube_url" in result:
                    print(f"\nYouTube URL: {result['youtube_url']}")
                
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
                    print(f"Feels Like: {weather.get('feels_like', 'N/A')} {weather.get('temperature_unit', '')}")
                    print(f"Humidity: {weather.get('humidity', 'N/A')}%")
                    print(f"Wind Speed: {weather.get('wind_speed', 'N/A')} {weather.get('wind_speed_unit', '')}")
                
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
    print("Soundscape API Test Script")
    print("=" * 60)
    
    # Test health check first
    if not test_health_check():
        print("\n❌ Health check failed. Is the server running?")
        print("Start the server with: cd backend && source ../venv/bin/activate && python main.py")
        exit(1)
    
    # Check for test image or create one
    test_image_path = Path("test_image.png")
    if not test_image_path.exists():
        print("\nCreating test image...")
        try:
            from PIL import Image
            test_image_path = create_test_image()
            print(f"Created test image: {test_image_path}")
        except ImportError:
            print("PIL/Pillow not installed. Please provide an image file named 'test_image.png'")
            print("Or install Pillow: pip install Pillow")
            exit(1)
    
    # Test analyze endpoint
    success = test_analyze_endpoint(test_image_path)
    
    print("\n" + "=" * 60)
    if success:
        print("✅ Test completed successfully!")
    else:
        print("❌ Test failed. Check the errors above.")
    print("=" * 60)

