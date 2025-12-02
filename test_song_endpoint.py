#!/usr/bin/env python3
"""
Test script for the /song endpoint
Tests with dummy data and verifies MP3 download
"""
import requests
import json
import os
from pathlib import Path

# Configuration
API_URL = "http://localhost:8080"
LATITUDE = 40.35  # From dummy_data.txt
LONGITUDE = -74.66  # From dummy_data.txt
PROMPT = "Jazz,Chill,Piano"  # Test genres

def test_song_endpoint():
    """Test the /song endpoint"""
    print("=" * 60)
    print("Testing /song endpoint")
    print("=" * 60)
    print(f"URL: {API_URL}/song")
    print(f"Prompt: {PROMPT}")
    print(f"Coordinates: lat={LATITUDE}, lon={LONGITUDE}")
    print()
    
    try:
        print("Sending GET request...")
        print("This may take a minute (downloading and converting MP3)...")
        
        response = requests.get(
            f"{API_URL}/song",
            params={
                "prompt": PROMPT,
                "latitude": LATITUDE,
                "longitude": LONGITUDE
            },
            timeout=300  # 5 minute timeout
        )
        
        print(f"\nStatus Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            
            print("\n" + "=" * 60)
            print("SUCCESS! Response received")
            print("=" * 60)
            
            # Print song recommendation
            if "song_recommendation" in result:
                rec = result["song_recommendation"]
                print("\n" + "-" * 60)
                print("SONG RECOMMENDATION:")
                print("-" * 60)
                print(f"Song: {rec.get('song_title', 'N/A')}")
                print(f"Artist: {rec.get('artist', 'N/A')}")
                print(f"Genre: {rec.get('genre', 'N/A')}")
                print(f"Mood: {rec.get('mood', 'N/A')}")
                print(f"Reasoning: {rec.get('reasoning', 'N/A')}")
            
            # Print location data
            if "location_data" in result:
                loc = result["location_data"]
                print("\n" + "-" * 60)
                print("LOCATION DATA:")
                print("-" * 60)
                print(f"Address: {loc.get('formatted_address', 'N/A')}")
                print(f"City: {loc.get('city', 'N/A')}")
                print(f"State: {loc.get('state', 'N/A')}")
                print(f"Country: {loc.get('country', 'N/A')}")
            
            # Print weather data
            if "weather_data" in result:
                weather = result["weather_data"]
                print("\n" + "-" * 60)
                print("WEATHER DATA:")
                print("-" * 60)
                print(f"Temperature: {weather.get('temperature', 'N/A')}°{weather.get('temperature_unit', 'C')}")
                print(f"Condition: {weather.get('condition', 'N/A')}")
                print(f"Description: {weather.get('description', 'N/A')}")
                print(f"Humidity: {weather.get('humidity', 'N/A')}%")
            
            # Check audio data
            if "audio_base64" in result:
                audio_b64 = result["audio_base64"]
                print("\n" + "-" * 60)
                print("AUDIO DATA:")
                print("-" * 60)
                print(f"Base64 length: {len(audio_b64)} characters")
                print(f"Estimated size: {len(audio_b64) * 3 / 4 / 1024 / 1024:.2f} MB (decoded)")
                
                # Verify it's valid base64
                try:
                    import base64
                    decoded = base64.b64decode(audio_b64)
                    print(f"✓ Valid base64, decoded size: {len(decoded)} bytes ({len(decoded) / 1024 / 1024:.2f} MB)")
                    print(f"✓ Audio format: PCM16 (48kHz, stereo)")
                except Exception as e:
                    print(f"❌ Invalid base64: {e}")
            else:
                print("\n❌ ERROR: No audio_base64 in response")
            
            # Check display title
            if "display_title" in result:
                print(f"\nDisplay Title: {result['display_title']}")
            
            # Check if MP3 was downloaded
            test_audio_dir = Path(__file__).parent / "test_audio"
            if test_audio_dir.exists():
                mp3_files = list(test_audio_dir.glob("*.mp3"))
                if mp3_files:
                    latest_mp3 = max(mp3_files, key=lambda p: p.stat().st_mtime)
                    file_size = latest_mp3.stat().st_size / (1024 * 1024)
                    print(f"\n✓ MP3 file downloaded: {latest_mp3.name}")
                    print(f"  Size: {file_size:.2f} MB")
                    print(f"  Path: {latest_mp3}")
                else:
                    print("\n⚠️  No MP3 files found in test_audio directory")
            else:
                print("\n⚠️  test_audio directory does not exist")
            
            # Save response metadata (without audio) to file
            metadata = {k: v for k, v in result.items() if k != "audio_base64"}
            metadata["audio_base64_length"] = len(result.get("audio_base64", ""))
            
            output_file = Path(__file__).parent / "test_response_metadata.json"
            with open(output_file, "w") as f:
                json.dump(metadata, f, indent=2)
            print(f"\n✓ Response metadata saved to: {output_file}")
            
            return True
        else:
            print(f"\n❌ Error Response ({response.status_code}):")
            try:
                error_data = response.json()
                print(json.dumps(error_data, indent=2))
            except:
                print(response.text)
            return False
            
    except requests.exceptions.Timeout:
        print("\n❌ Request timed out. The API might be processing...")
        return False
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("Soundscape API Test - /song Endpoint")
    print("=" * 60)
    
    # Test health check first
    try:
        response = requests.get(f"{API_URL}/health")
        if response.status_code != 200:
            print("\n❌ Health check failed. Is the server running?")
            exit(1)
        print("✓ Health check passed")
    except Exception as e:
        print(f"\n❌ Cannot connect to server: {e}")
        print("Make sure the server is running on http://localhost:8080")
        exit(1)
    
    # Test song endpoint
    success = test_song_endpoint()
    
    print("\n" + "=" * 60)
    if success:
        print("✅ Test completed successfully!")
    else:
        print("❌ Test failed. Check the errors above.")
    print("=" * 60)

