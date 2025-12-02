"""
Main API server for Soundscape backend
Receives image and coordinates, analyzes context, and recommends/downloads songs
"""
import os
import tempfile
import logging
from pathlib import Path
from dotenv import load_dotenv
from quart import Quart, request, jsonify, send_file
from pydantic import BaseModel, Field
from typing import Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

try:
    from .google_apis import GoogleAPIs
    from .weather_api import WeatherAPI
    from .openai_client import OpenAIClient
    from .youtube_api import YouTubeAPI
    from .audio_converter import convert_mp3_to_pcm16_base64
except ImportError:
    # For running directly
    from google_apis import GoogleAPIs
    from weather_api import WeatherAPI
    from openai_client import OpenAIClient
    from youtube_api import YouTubeAPI
    from audio_converter import convert_mp3_to_pcm16_base64

# Load environment variables
# Try to load from .env.local in the parent directory (project root)
env_path = Path(__file__).parent.parent / '.env.local'
if env_path.exists():
    load_dotenv(env_path)
else:
    # Fallback to current directory
    load_dotenv('.env.local')

app = Quart(__name__)

# Validate API keys
logger.info("=" * 60)
logger.info("SOUNDSCAPE BACKEND - INITIALIZING")
logger.info("=" * 60)

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY")  # Separate key for YouTube Data API

if not GOOGLE_API_KEY:
    logger.error("GOOGLE_API_KEY not found in environment variables")
    raise ValueError("GOOGLE_API_KEY not found in environment variables. Please set it in .env.local")
if not OPENAI_API_KEY:
    logger.error("OPENAI_API_KEY not found in environment variables")
    raise ValueError("OPENAI_API_KEY not found in environment variables. Please set it in .env.local")

# YouTube API key: use separate key if provided, otherwise fallback to Google API key
if not YOUTUBE_API_KEY:
    logger.warning("YOUTUBE_API_KEY not found, using GOOGLE_API_KEY as fallback")
    YOUTUBE_API_KEY = GOOGLE_API_KEY
else:
    logger.info("✓ Using separate YOUTUBE_API_KEY for YouTube Data API")

logger.info("✓ API keys loaded successfully")
logger.info(f"✓ Google API key: {GOOGLE_API_KEY[:10]}...")
logger.info(f"✓ OpenAI API key: {OPENAI_API_KEY[:10]}...")
logger.info(f"✓ YouTube API key: {YOUTUBE_API_KEY[:10]}...")

# Initialize API clients
logger.info("Initializing API clients...")
google_api = GoogleAPIs(api_key=GOOGLE_API_KEY)
weather_api = WeatherAPI(api_key=GOOGLE_API_KEY)  # Uses same Google API key
openai_client = OpenAIClient(api_key=OPENAI_API_KEY)
youtube_api = YouTubeAPI(api_key=YOUTUBE_API_KEY)  # Uses separate YouTube API key
logger.info("✓ All API clients initialized successfully")


class AnalyzeRequest(BaseModel):
    latitude: float = Field(..., description="Latitude coordinate")
    longitude: float = Field(..., description="Longitude coordinate")


@app.route("/health", methods=["GET"])
async def health_check():
    """Health check endpoint"""
    logger.info("[HEALTH] Health check requested")
    return jsonify({"status": "healthy", "service": "soundscape-backend"})


@app.route("/analyze", methods=["POST"])
async def analyze_image():
    """
    Main endpoint: Receives image and coordinates, analyzes context, recommends song
    
    Request:
    - Form data with:
      - image: image file
      - latitude: float
      - longitude: float
      - download_mp3: bool (optional, default False)
    
    Returns:
    - JSON with song recommendation, location data, weather data, and optionally MP3 file path
    """
    try:
        # Get form data
        form = await request.form
        
        # Validate coordinates
        try:
            latitude = float(form.get("latitude"))
            longitude = float(form.get("longitude"))
        except (ValueError, TypeError):
            return jsonify({"error": "Invalid coordinates. latitude and longitude must be numbers"}), 400
        
        # Get image file
        files = await request.files
        if "image" not in files:
            return jsonify({"error": "Missing 'image' file in request"}), 400
        
        image_file = files["image"]
        if not image_file.filename:
            return jsonify({"error": "Image file is empty"}), 400
        
        # Save image to temporary file
        image_data = image_file.read()
        with tempfile.NamedTemporaryFile(delete=False, suffix=Path(image_file.filename).suffix) as tmp_file:
            image_path = tmp_file.name
            tmp_file.write(image_data)
        
        try:
            # Step 1: Get location data from Google APIs
            print(f"Getting location data for coordinates: {latitude}, {longitude}")
            location_data = google_api.reverse_geocode(latitude, longitude)
            nearby_places = google_api.get_nearby_places(latitude, longitude)
            
            # Step 2: Get weather data
            print("Getting weather data...")
            weather_data = weather_api.get_weather(latitude, longitude)
            
            # Step 3: Analyze image with OpenAI and get song recommendation
            print("Analyzing image with OpenAI...")
            song_recommendation = openai_client.analyze_image_and_recommend_song(
                image_path=image_path,
                location_data=location_data,
                weather_data=weather_data
            )
            
            # Step 4: Search for the song on YouTube and download MP3
            song_query = f"{song_recommendation.get('song_title', '')} {song_recommendation.get('artist', '')}"
            print(f"Searching YouTube for: {song_query}")
            youtube_url = youtube_api.search_video(song_query)
            
            if not youtube_url:
                return jsonify({
                    "error": "Could not find song on YouTube",
                    "recommendation": song_recommendation
                }), 404
            
            # Step 5: Download MP3 file
            print("Downloading MP3...")
            # Create test_audio directory if it doesn't exist
            test_audio_dir = Path(__file__).parent.parent / "test_audio"
            test_audio_dir.mkdir(exist_ok=True)
            mp3_path = youtube_api.download_mp3(youtube_url, output_dir=str(test_audio_dir))
            mp3_filename = Path(mp3_path).name
            
            # Prepare response
            response_data = {
                "song_recommendation": song_recommendation,
                "mp3_path": str(mp3_path),
                "mp3_filename": mp3_filename,
                "mp3_url": f"/mp3/{mp3_filename}",
                "location_data": {
                    "formatted_address": location_data.get("formatted_address"),
                    "city": location_data.get("city"),
                    "state": location_data.get("state"),
                    "country": location_data.get("country"),
                    "nearby_places": nearby_places.get("places", [])
                },
                "weather_data": weather_data
            }
            
            return jsonify(response_data)
            
        finally:
            # Clean up temporary image file
            if os.path.exists(image_path):
                os.unlink(image_path)
    
    except Exception as e:
        print(f"Error in analyze endpoint: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route("/mp3/<path:filename>", methods=["GET"])
async def get_mp3_file(filename: str):
    """
    Serve MP3 file by filename
    Looks in test_audio/ directory first, then downloads/, then current directory
    """
    # Try test_audio directory first
    test_audio_dir = Path(__file__).parent.parent / "test_audio"
    mp3_path = test_audio_dir / filename
    if not mp3_path.exists():
        # Try downloads directory
        mp3_path = Path("downloads") / filename
    if not mp3_path.exists():
        # Fallback to current directory
        mp3_path = Path(filename)
    
    if not mp3_path.exists():
        return jsonify({"error": "MP3 file not found"}), 404
    
    return await send_file(
        str(mp3_path),
        mimetype="audio/mpeg",
        as_attachment=True
    )


@app.route("/song", methods=["GET"])
async def get_song_direct():
    """
    Simplified endpoint for Lens Studio integration
    GET /song?prompt=<user_selections>&latitude=40.35&longitude=-74.66
    
    Returns: JSON with song recommendation and base64 PCM16 audio
    """
    logger.info("=" * 60)
    logger.info("[SONG ENDPOINT] New request received")
    logger.info("=" * 60)
    
    try:
        # Get query parameters
        prompt = request.args.get("prompt", "")  # User selections or voice input
        logger.info(f"[SONG] Prompt received: '{prompt}'")
        
        try:
            latitude = float(request.args.get("latitude", 40.35))
            longitude = float(request.args.get("longitude", -74.66))
            logger.info(f"[SONG] Coordinates: lat={latitude}, lon={longitude}")
        except (ValueError, TypeError) as e:
            logger.error(f"[SONG] Invalid coordinates: {e}")
            return jsonify({"error": "Invalid coordinates"}), 400
        
        # Parse prompt - comma-separated genres/instruments or voice input
        selections = [s.strip() for s in prompt.split(",")] if prompt else []
        logger.info(f"[SONG] Parsed selections: {selections}")
        
        # Get location/weather (skip image for MVP)
        logger.info(f"[SONG] Step 1/5: Getting location data for coordinates ({latitude}, {longitude})")
        location_data = google_api.reverse_geocode(latitude, longitude)
        logger.info(f"[SONG] Location data retrieved: {location_data.get('formatted_address', 'N/A')}")
        
        logger.info("[SONG] Step 2/5: Getting weather data...")
        weather_data = weather_api.get_weather(latitude, longitude)
        logger.info(f"[SONG] Weather data retrieved: {weather_data.get('condition', 'N/A')}, {weather_data.get('temperature', 'N/A')}°C")
        
        # Get song recommendation (no image needed)
        logger.info("[SONG] Step 3/5: Getting song recommendation from OpenAI...")
        song_recommendation = openai_client.recommend_song_from_context(
            user_selections=selections,
            location_data=location_data,
            weather_data=weather_data
        )
        logger.info(f"[SONG] Song recommendation: '{song_recommendation.get('song_title', 'N/A')}' by '{song_recommendation.get('artist', 'N/A')}'")
        logger.info(f"[SONG] Genre: {song_recommendation.get('genre', 'N/A')}, Mood: {song_recommendation.get('mood', 'N/A')}")
        
        # Download MP3
        song_query = f"{song_recommendation.get('song_title', '')} {song_recommendation.get('artist', '')}"
        logger.info(f"[SONG] Step 4/5: Searching YouTube for: '{song_query}'")
        youtube_url = youtube_api.search_video(song_query)
        
        if not youtube_url:
            logger.error(f"[SONG] Could not find song on YouTube: {song_query}")
            return jsonify({
                "error": "Could not find song on YouTube",
                "song_recommendation": song_recommendation
            }), 404
        
        logger.info(f"[SONG] YouTube URL found: {youtube_url}")
        
        # Extract video ID for audio endpoint
        import re
        video_id_match = re.search(r'(?:youtube\.com\/watch\?v=|youtu\.be\/)([a-zA-Z0-9_-]{11})', youtube_url)
        video_id = video_id_match.group(1) if video_id_match else None
        
        if not video_id:
            logger.error(f"[SONG] Could not extract video ID from URL: {youtube_url}")
            return jsonify({"error": "Invalid YouTube URL"}), 500
        
        # Download MP3 (but don't convert yet - do it in separate endpoint)
        logger.info("[SONG] Step 5/5: Downloading MP3...")
        test_audio_dir = Path(__file__).parent.parent / "test_audio"
        test_audio_dir.mkdir(exist_ok=True)
        mp3_path = youtube_api.download_mp3(youtube_url, output_dir=str(test_audio_dir))
        logger.info(f"[SONG] MP3 downloaded to: {mp3_path}")
        
        # Generate display title
        display_title = f"{song_recommendation.get('song_title', '')} - {song_recommendation.get('artist', '')}"
        logger.info(f"[SONG] Display title: '{display_title}'")
        
        logger.info("[SONG] ✓ Request completed successfully - sending metadata response")
        logger.info("=" * 60)
        
        # Return metadata immediately (small response) - client will fetch audio separately
        return jsonify({
            "status": "completed",
            "song_recommendation": song_recommendation,
            "video_id": video_id,  # Client uses this to fetch audio
            "display_title": display_title,
            "location_data": {
                "formatted_address": location_data.get("formatted_address"),
                "city": location_data.get("city"),
                "state": location_data.get("state"),
                "country": location_data.get("country")
            },
            "weather_data": weather_data,
            "audio_url": f"/song/audio?video_id={video_id}"  # URL to fetch audio
        })
        
    except Exception as e:
        logger.error(f"[SONG] ERROR: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return jsonify({"error": str(e)}), 500


@app.route("/song/audio", methods=["GET"])
async def get_song_audio():
    """
    Fetch audio for a song by video ID
    GET /song/audio?video_id=WKU8DJzipW4
    
    Returns: JSON with audio_base64 only
    """
    logger.info("=" * 60)
    logger.info("[SONG AUDIO ENDPOINT] New request received")
    logger.info("=" * 60)
    
    try:
        video_id = request.args.get("video_id")
        if not video_id:
            logger.error("[SONG AUDIO] Missing video_id parameter")
            return jsonify({"error": "Missing video_id parameter"}), 400
        
        logger.info(f"[SONG AUDIO] Video ID: {video_id}")
        
        # Find the MP3 file
        test_audio_dir = Path(__file__).parent.parent / "test_audio"
        mp3_path = test_audio_dir / f"{video_id}.mp3"
        
        if not mp3_path.exists():
            logger.error(f"[SONG AUDIO] MP3 file not found: {mp3_path}")
            return jsonify({"error": "Audio file not found. Please generate song first."}), 404
        
        logger.info(f"[SONG AUDIO] Found MP3 file: {mp3_path}")
        
        # Convert MP3 to PCM16 base64
        logger.info("[SONG AUDIO] Converting MP3 to PCM16 base64...")
        audio_base64 = convert_mp3_to_pcm16_base64(str(mp3_path))
        logger.info(f"[SONG AUDIO] Audio converted to base64, length: {len(audio_base64)} characters")
        
        logger.info("[SONG AUDIO] ✓ Audio response ready")
        logger.info("=" * 60)
        
        return jsonify({
            "audio_base64": audio_base64
        })
        
    except Exception as e:
        logger.error(f"[SONG AUDIO] ERROR: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    port = int(os.getenv("PORT", 8080))
    logger.info("=" * 60)
    logger.info(f"Starting Soundscape backend server on port {port}")
    logger.info(f"Health check: http://localhost:{port}/health")
    logger.info(f"Song endpoint: http://localhost:{port}/song")
    logger.info("=" * 60)
    app.run(host="0.0.0.0", port=port, debug=True)

