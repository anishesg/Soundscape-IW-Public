"""
Simple test script for the Soundscape API
Tests the /analyze endpoint with dummy data
"""
import requests
import json
import os

# Test configuration
API_URL = "http://localhost:8080"
TEST_IMAGE_PATH = "../dummy_data/test_image.jpg"  # You'll need to add a test image
LATITUDE = 40.35  # From dummy_data.txt
LONGITUDE = -74.66  # From dummy_data.txt


def test_health_check():
    """Test the health check endpoint"""
    print("Testing /health endpoint...")
    try:
        response = requests.get(f"{API_URL}/health")
        print(f"Status: {response.status_code}")
        print(f"Response: {response.json()}")
        return response.status_code == 200
    except Exception as e:
        print(f"Error: {e}")
        return False


def test_analyze_endpoint(image_path: str):
    """Test the /analyze endpoint"""
    print("\nTesting /analyze endpoint...")
    
    if not os.path.exists(image_path):
        print(f"Warning: Test image not found at {image_path}")
        print("Please add a test image to test this endpoint")
        return False
    
    try:
        with open(image_path, "rb") as image_file:
            files = {"image": image_file}
            data = {
                "latitude": LATITUDE,
                "longitude": LONGITUDE,
                "download_mp3": False
            }
            
            print(f"Sending request with coordinates: {LATITUDE}, {LONGITUDE}")
            response = requests.post(f"{API_URL}/analyze", files=files, data=data)
            
            print(f"Status: {response.status_code}")
            if response.status_code == 200:
                result = response.json()
                print("\nResponse:")
                print(json.dumps(result, indent=2))
                return True
            else:
                print(f"Error: {response.text}")
                return False
                
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_song_endpoint(image_path: str):
    """Test the /song endpoint"""
    print("\nTesting /song endpoint...")
    
    if not os.path.exists(image_path):
        print(f"Warning: Test image not found at {image_path}")
        return False
    
    try:
        with open(image_path, "rb") as image_file:
            files = {"image": image_file}
            data = {
                "latitude": LATITUDE,
                "longitude": LONGITUDE
            }
            
            response = requests.post(f"{API_URL}/song", files=files, data=data)
            
            print(f"Status: {response.status_code}")
            if response.status_code == 200:
                result = response.json()
                print("\nResponse:")
                print(json.dumps(result, indent=2))
                return True
            else:
                print(f"Error: {response.text}")
                return False
                
    except Exception as e:
        print(f"Error: {e}")
        return False


if __name__ == "__main__":
    print("=" * 50)
    print("Soundscape API Test Script")
    print("=" * 50)
    
    # Test health check
    if not test_health_check():
        print("\nHealth check failed. Is the server running?")
        print("Start the server with: cd backend && python main.py")
        exit(1)
    
    # Test analyze endpoint
    # Note: You'll need to add a test image file
    # test_analyze_endpoint(TEST_IMAGE_PATH)
    
    # Test song endpoint
    # test_song_endpoint(TEST_IMAGE_PATH)
    
    print("\n" + "=" * 50)
    print("Tests completed!")
    print("=" * 50)

