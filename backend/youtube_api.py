"""
YouTube API helper for searching and getting MP3 files
Based on reference project's ytapi.py
"""
import os
import requests
import subprocess
import sys
import logging
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class YouTubeAPI:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://www.googleapis.com/youtube/v3"
    
    def search_video(self, query: str, max_results: int = 1) -> Optional[str]:
        """
        Search for a YouTube video and return the URL
        """
        logger.info(f"[YouTube] Searching for: '{query}'")
        url = f"{self.base_url}/search"
        params = {
            "part": "snippet",
            "q": query,
            "type": "video",
            "maxResults": max_results,
            "key": self.api_key
        }
        
        try:
            response = requests.get(url, params=params)
            
            # Check for 403 errors and provide detailed info
            if response.status_code == 403:
                error_data = response.json() if response.text else {}
                error_message = error_data.get('error', {}).get('message', 'Unknown error')
                error_reason = error_data.get('error', {}).get('errors', [{}])[0].get('reason', 'Unknown reason')
                
                logger.error(f"[YouTube] 403 Forbidden Error:")
                logger.error(f"[YouTube] Message: {error_message}")
                logger.error(f"[YouTube] Reason: {error_reason}")
                logger.error(f"[YouTube] Possible causes:")
                logger.error(f"[YouTube] 1. YouTube Data API v3 not enabled in Google Cloud Console")
                logger.error(f"[YouTube] 2. API key quota exceeded (free tier: 10,000 units/day)")
                logger.error(f"[YouTube] 3. API key restrictions (IP/referrer blocking request)")
                logger.error(f"[YouTube] 4. API key invalid or expired")
                logger.error(f"[YouTube] Full error: {error_data}")
                
                raise Exception(f"YouTube API 403 Forbidden: {error_message} (Reason: {error_reason})")
            
            response.raise_for_status()
            data = response.json()
            
            items = data.get("items", [])
            if not items:
                logger.warning(f"[YouTube] No results found for: '{query}'")
                return None
            
            video_id = items[0]["id"]["videoId"]
            video_title = items[0]["snippet"].get("title", "Unknown")
            video_url = f"https://www.youtube.com/watch?v={video_id}"
            logger.info(f"[YouTube] ✓ Found video: '{video_title}' - {video_url}")
            return video_url
            
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 403:
                # Already handled above, re-raise
                raise
            logger.error(f"[YouTube] HTTP Error {e.response.status_code}: {str(e)}")
            raise Exception(f"YouTube API HTTP error: {str(e)}")
        except Exception as e:
            logger.error(f"[YouTube] ERROR: {str(e)}")
            raise Exception(f"YouTube API error: {str(e)}")
    
    def search_videos(self, query: str, max_results: int = 5) -> List[Dict]:
        """
        Search for multiple YouTube videos and return list with title, author, and URL
        """
        url = f"{self.base_url}/search"
        params = {
            "part": "snippet",
            "q": query,
            "type": "video",
            "maxResults": max_results,
            "key": self.api_key
        }
        
        try:
            response = requests.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            
            results = []
            for item in data.get("items", []):
                video_id = item["id"]["videoId"]
                results.append({
                    "title": item["snippet"]["title"],
                    "author": item["snippet"]["channelTitle"],
                    "url": f"https://www.youtube.com/watch?v={video_id}"
                })
            
            return results
            
        except Exception as e:
            raise Exception(f"YouTube API error: {str(e)}")
    
    def _extract_video_id(self, url: str) -> str:
        """
        Extract video ID from YouTube URL
        Supports formats like:
        - https://www.youtube.com/watch?v=VIDEO_ID
        - https://youtu.be/VIDEO_ID
        - VIDEO_ID (if already just the ID)
        """
        import re
        # If it's already just an ID
        if len(url) == 11 and url.isalnum():
            return url
        
        # Extract from various URL formats
        patterns = [
            r'(?:youtube\.com\/watch\?v=|youtu\.be\/)([a-zA-Z0-9_-]{11})',
            r'youtube\.com\/watch\?.*v=([a-zA-Z0-9_-]{11})',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        
        raise ValueError(f"Could not extract video ID from URL: {url}")
    
    def download_mp3(self, url: str, output_dir: str = ".") -> str:
        """
        Download YouTube video as MP3/M4A using RapidAPI
        Returns the path to the downloaded audio file
        """
        logger.info(f"[YouTube] Downloading audio from: {url}")
        logger.info(f"[YouTube] Output directory: {output_dir}")
        
        try:
            # Extract video ID from URL
            video_id = self._extract_video_id(url)
            logger.info(f"[YouTube] Extracted video ID: {video_id}")
            
            # RapidAPI configuration
            rapidapi_key = os.getenv("RAPIDAPI_KEY")
            if not rapidapi_key:
                raise ValueError("RAPIDAPI_KEY environment variable is required. Set it in .env.local or Render environment variables.")
            rapidapi_host = "youtube-mp3-audio-video-downloader.p.rapidapi.com"
            
            # Use M4A format for faster download (as recommended by API docs)
            download_url = f"https://{rapidapi_host}/download-m4a/{video_id}"
            
            logger.info(f"[YouTube] Downloading from RapidAPI: {download_url}")
            
            headers = {
                "x-rapidapi-host": rapidapi_host,
                "x-rapidapi-key": rapidapi_key
            }
            
            # Download the audio file
            response = requests.get(download_url, headers=headers, stream=True, timeout=300)
            response.raise_for_status()
            
            # Check if we got an error response
            content_type = response.headers.get('content-type', '')
            if 'application/json' in content_type:
                error_data = response.json()
                if 'error' in error_data:
                    raise Exception(f"RapidAPI error: {error_data['error']}")
            
            # Save the audio file (M4A format)
            os.makedirs(output_dir, exist_ok=True)
            m4a_path = os.path.join(output_dir, f"{video_id}.m4a")
            
            with open(m4a_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            file_size = os.path.getsize(m4a_path)
            logger.info(f"[YouTube] ✓ Audio downloaded: {m4a_path} ({file_size / 1024 / 1024:.2f} MB)")
            
            # Convert M4A to MP3 using ffmpeg
            import shutil
            ffmpeg_path = os.getenv("FFMPEG_PATH")
            if not ffmpeg_path:
                ffmpeg_path = shutil.which("ffmpeg") or "ffmpeg"
            
            mp3_path = os.path.join(output_dir, f"{video_id}.mp3")
            logger.info(f"[YouTube] Converting M4A to MP3 using ffmpeg...")
            
            import subprocess
            result = subprocess.run(
                [
                    ffmpeg_path,
                    "-i", m4a_path,
                    "-y",  # Overwrite output
                    "-codec:a", "libmp3lame",
                    "-q:a", "2",  # High quality
                    mp3_path
                ],
                capture_output=True,
                text=True,
                check=True
            )
            
            # Remove M4A file after conversion
            if os.path.exists(m4a_path):
                os.remove(m4a_path)
                logger.info(f"[YouTube] Removed temporary M4A file")
            
            logger.info(f"[YouTube] ✓ MP3 converted: {mp3_path}")
            return mp3_path
            
        except requests.exceptions.RequestException as e:
            logger.error(f"[YouTube] RapidAPI request error: {str(e)}")
            raise Exception(f"RapidAPI request error: {str(e)}")
        except subprocess.CalledProcessError as e:
            logger.error(f"[YouTube] ffmpeg conversion error: {e.stderr}")
            # If conversion fails, try to use M4A directly
            if os.path.exists(m4a_path):
                logger.warning(f"[YouTube] Using M4A file directly (conversion failed)")
                return m4a_path
            raise Exception(f"ffmpeg conversion error: {e.stderr}")
        except Exception as e:
            logger.error(f"[YouTube] Download error: {str(e)}")
            raise Exception(f"Download error: {str(e)}")

