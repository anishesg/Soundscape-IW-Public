#!/usr/bin/env python3
"""
Test script to verify YouTube Data API key works
"""
import os
import requests
import json

# YouTube API key - set from environment or replace with your key
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY", "your_youtube_api_key_here")

def test_youtube_search():
    """Test YouTube Data API search"""
    print("=" * 60)
    print("Testing YouTube Data API v3")
    print("=" * 60)
    print(f"API Key: {YOUTUBE_API_KEY[:20]}...")
    print()
    
    # Test query
    query = "Life Goes On Lil Baby"
    print(f"Searching for: '{query}'")
    
    url = "https://www.googleapis.com/youtube/v3/search"
    params = {
        "part": "snippet",
        "q": query,
        "type": "video",
        "maxResults": 1,
        "key": YOUTUBE_API_KEY
    }
    
    try:
        print("Sending request...")
        response = requests.get(url, params=params)
        
        print(f"Status Code: {response.status_code}")
        print()
        
        if response.status_code == 200:
            data = response.json()
            items = data.get("items", [])
            
            if items:
                video = items[0]
                video_id = video["id"]["videoId"]
                video_title = video["snippet"]["title"]
                channel = video["snippet"]["channelTitle"]
                video_url = f"https://www.youtube.com/watch?v={video_id}"
                
                print("=" * 60)
                print("✓ SUCCESS! API key is working")
                print("=" * 60)
                print(f"Video Title: {video_title}")
                print(f"Channel: {channel}")
                print(f"Video ID: {video_id}")
                print(f"URL: {video_url}")
                print()
                return True
            else:
                print("⚠️ No results found (but API key works)")
                return True
                
        elif response.status_code == 403:
            error_data = response.json() if response.text else {}
            error_message = error_data.get('error', {}).get('message', 'Unknown error')
            error_reason = error_data.get('error', {}).get('errors', [{}])[0].get('reason', 'Unknown reason')
            
            print("=" * 60)
            print("❌ 403 FORBIDDEN ERROR")
            print("=" * 60)
            print(f"Message: {error_message}")
            print(f"Reason: {error_reason}")
            print()
            
            if error_reason == "quotaExceeded":
                print("⚠️ QUOTA EXCEEDED")
                print("This API key has exceeded its daily quota (10,000 units/day)")
                print("Each search costs 100 units, so free tier allows ~100 searches/day")
            elif error_reason == "accessNotConfigured":
                print("⚠️ API NOT ENABLED")
                print("YouTube Data API v3 is not enabled for this API key")
                print("Enable it in Google Cloud Console > APIs & Services > Library")
            else:
                print("⚠️ Check API key restrictions in Google Cloud Console")
            
            print()
            print("Full error response:")
            print(json.dumps(error_data, indent=2))
            return False
            
        else:
            print(f"❌ Error: Status {response.status_code}")
            print(f"Response: {response.text[:500]}")
            return False
            
    except Exception as e:
        print(f"❌ Exception: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_youtube_search()
    print()
    print("=" * 60)
    if success:
        print("✅ Test completed - API key is working!")
    else:
        print("❌ Test failed - check the error messages above")
    print("=" * 60)

