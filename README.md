# Soundscape Backend API

A Python backend API that analyzes images with location and weather context to recommend songs. Designed for integration with Snap Lens Studio projects.

## Features

- **Image Analysis**: Receives images from clients and analyzes them using OpenAI GPT-4 Vision
- **Location Context**: Uses Google Cloud APIs (Geocoding, Places) to get location data from coordinates
- **Weather Data**: Retrieves weather information using Google Weather API for the given coordinates
- **Song Recommendation**: AI-powered song recommendations based on image, location, and weather
- **YouTube Integration**: Searches and downloads MP3 files for recommended songs

## Setup

### Prerequisites

- Python 3.8+
- pip
- ffmpeg (for audio processing)

### Installation

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Install ffmpeg:**
   - macOS: `brew install ffmpeg`
   - Linux: `sudo apt-get install ffmpeg`
   - Windows: Download from [ffmpeg.org](https://ffmpeg.org/download.html)

3. **Create `.env.local` file:**
   Create a `.env.local` file in the root directory with your API keys:
   ```
   GOOGLE_API_KEY=your_google_api_key_here
   OPENAI_API_KEY=your_openai_api_key_here
   ```
   
   Note: The same Google API key is used for both location/places data and weather data.

   **Note**: The `.env.local` file is already in `.gitignore` and won't be committed to version control.

### Running the Server

```bash
cd backend
python main.py
```

The server will start on `http://0.0.0.0:8080` by default (or the port specified in the `PORT` environment variable).

## Deployment to Railway

This project is configured for easy deployment to Railway (free tier available).

### Quick Deploy

1. **Sign up** at [railway.app](https://railway.app)
2. **Create a new project** and connect your GitHub repository
3. **Add environment variables** in Railway dashboard:
   - `GOOGLE_API_KEY`
   - `OPENAI_API_KEY`
4. **Deploy** - Railway will automatically detect and deploy your app

### Detailed Instructions

See [RAILWAY_DEPLOYMENT.md](./RAILWAY_DEPLOYMENT.md) for complete deployment instructions.

### Files Created for Railway

- `Procfile` - Tells Railway how to run your app
- `runtime.txt` - Specifies Python version
- `nixpacks.toml` - Handles system dependencies (ffmpeg)
- `requirements.txt` - Updated with `hypercorn` for production server

Once deployed, Railway will provide you with a URL like: `https://your-app.up.railway.app`

## API Endpoints

### `POST /analyze`

Main endpoint for analyzing images and getting song recommendations.

**Request:**
- Content-Type: `multipart/form-data`
- Parameters:
  - `image`: Image file (required)
  - `latitude`: Float (required)
  - `longitude`: Float (required)
  - `download_mp3`: Boolean (optional, default: false)

**Response:**
```json
{
  "song_recommendation": {
    "song_title": "Song Name",
    "artist": "Artist Name",
    "reasoning": "Why this song fits...",
    "mood": "energetic",
    "genre": "Pop"
  },
  "youtube_url": "https://youtube.com/watch?v=...",
  "location_data": {
    "formatted_address": "123 Main St, City, State",
    "city": "City",
    "state": "State",
    "country": "Country",
    "nearby_places": [...]
  },
  "weather_data": {
    "temperature": 22,
    "condition": "Clear",
    "description": "clear sky",
    ...
  },
  "mp3_path": "path/to/file.mp3",  // Only if download_mp3=true
  "mp3_filename": "Song Name.mp3"  // Only if download_mp3=true
}
```

### `POST /song`

Simplified endpoint that returns just the song recommendation and YouTube URL (no MP3 download).

**Request:** Same as `/analyze` but without `download_mp3` parameter

**Response:**
```json
{
  "recommendation": {
    "song_title": "Song Name",
    "artist": "Artist Name",
    ...
  },
  "youtube_url": "https://youtube.com/watch?v=..."
}
```

### `GET /mp3/<filename>`

Serves a downloaded MP3 file by filename.

### `GET /health`

Health check endpoint.

## Example Usage

### Using curl:

```bash
curl -X POST http://localhost:8080/analyze \
  -F "image=@path/to/image.jpg" \
  -F "latitude=40.35" \
  -F "longitude=-74.66" \
  -F "download_mp3=false"
```

### Using Python requests:

```python
import requests

url = "http://localhost:8080/analyze"
files = {"image": open("image.jpg", "rb")}
data = {
    "latitude": 40.35,
    "longitude": -74.66,
    "download_mp3": False
}

response = requests.post(url, files=files, data=data)
print(response.json())
```

## Project Structure

```
.
├── backend/
│   ├── __init__.py
│   ├── main.py              # Main API server
│   ├── google_apis.py       # Google Cloud APIs integration
│   ├── weather_api.py       # Weather API integration
│   ├── openai_client.py     # OpenAI GPT-4 Vision integration
│   └── youtube_api.py       # YouTube search and MP3 download
├── requirements.txt
├── .env.local               # API keys (not in git)
├── .gitignore
└── README.md
```

## Notes

- The weather API uses Google Weather API (same API key as other Google services).
- MP3 files are downloaded to the current directory when `download_mp3=true`.
- The backend uses Quart (async Flask) for better performance with I/O operations.
- All API keys should be kept secure and never committed to version control.

## Error Handling

The API includes comprehensive error handling:
- Invalid coordinates return 400 errors
- Missing image files return 400 errors
- API failures are caught and returned as 500 errors with descriptive messages
- Temporary image files are automatically cleaned up

## License

This project is for internal use with Snap Lens Studio integration.

