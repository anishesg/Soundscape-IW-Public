# Implementation Plan: Integrating Soundscape Backend with AI Music Gen Lens

## Overview
Replace the current Gemini + Lyria music generation pipeline with calls to our Soundscape backend API. The backend will analyze user selections (genres/instruments/voice input) with location/weather context, download MP3 files, and **convert them to PCM16 base64 format** to match the existing `DynamicAudioOutput` setup. **Minimal client-side changes**: Keep MusicObject.ts and MusicPlayer.ts exactly as they are - just replace the API call source.

## Current Architecture Analysis

### Current Flow:
1. **SelectionController.ts**: Collects user selections (genres/instruments/vibes) or voice input
2. **MusicGenerator.ts**: 
   - `combineGenresToPrompt()`: Uses Gemini to create a music prompt from selections
   - `createMusicObject()`: Calls Lyria API to generate base64-encoded audio
3. **MusicObject.ts**: 
   - Receives base64 audio, decodes to Uint8Array
   - Manages 3D object generation (Snap3D)
   - Handles playback controls
4. **MusicPlayer.ts**: Uses `DynamicAudioOutput` to play PCM16 audio at 48kHz, stereo (2 channels)

### Key Files to Modify:
- `MusicGenerator.ts` - Replace Gemini + Lyria calls with backend API call
- `MusicObject.ts` - Handle MP3 file instead of base64 audio
- Potentially create new helper for MP3 → PCM16 conversion

## Implementation Plan

### Phase 1: Backend API Integration

#### 1.1 Modify Backend to Accept User Selections
**Current Backend Endpoint**: `/analyze`
- Input: image + coordinates
- Output: MP3 file path + song recommendation

**Required Changes**:
- Add optional parameter for user selections (genres/instruments/vibes array OR voice input text)
- Modify OpenAI prompt to incorporate user selections into song recommendation
- Backend should prioritize user selections but still consider image/weather/location context
- **IMPORTANT**: Keep MP3 file format (don't convert to PCM16) - we'll use AudioComponent instead

**Backend API Contract**:
```python
POST /analyze
Form Data:
  - image: File (optional for MVP, can be null)
  - latitude: float (required, can use dummy: 40.35)
  - longitude: float (required, can use dummy: -74.66)
  - user_selections: string (optional, JSON array of genres/instruments/vibes)
  - voice_input: string (optional, transcribed voice input)

Response:
{
  "song_recommendation": {
    "song_title": "...",
    "artist": "...",
    "reasoning": "...",
    "mood": "...",
    "genre": "..."
  },
  "mp3_url": "http://backend:8080/mp3/filename.mp3",  # Full URL for download
  "mp3_filename": "filename.mp3",
  "location_data": {...},
  "weather_data": {...}
}
```

**Alternative Simplified Endpoint** (for MVP):
```python
GET /song?prompt=<user_selections_or_voice>&latitude=40.35&longitude=-74.66
Response: Same as above
```

#### 1.2 HTTP Client Implementation (Based on SpectaculAR Pattern)
**Solution Found**: SpectaculAR uses `InternetModule` for HTTP requests - this is available in Lens Studio!

**Key Discovery from SpectaculAR**:
- `InternetModule.fetch(url, options)` - Works like standard fetch API
- `RemoteServiceModule.makeResourceFromUrl(url)` - Creates resource from URL
- `RemoteMediaModule.loadResourceAsAudioTrackAsset(resource, callback)` - Loads MP3 as AudioTrackAsset
- Uses `AudioComponent` (not `DynamicAudioOutput`) for playback

**Implementation Location**: Create new file `BackendClient.ts` using InternetModule pattern

### Phase 2: Audio Format Conversion (Backend-Side)

#### 2.1 Keep Existing Audio Playback System
**Decision**: **Keep MusicObject.ts and MusicPlayer.ts exactly as they are**
- Current system works: `DynamicAudioOutput` with PCM16 base64
- Minimal client-side changes
- Just replace the data source (backend instead of Lyria)

**Current Audio Format**:
- Lyria returns: Base64-encoded PCM16 audio
- MusicPlayer expects: `Uint8Array` of PCM16, 48kHz, stereo (2 channels)
- MusicObject: `setB64Audio(b64Audio: string)` decodes and passes to MusicPlayer

**New Audio Format** (must match):
- Backend returns: Base64-encoded PCM16 audio (same format as Lyria)
- MusicPlayer: No changes needed
- MusicObject: No changes needed (still uses `setB64Audio()`)

#### 2.2 Backend Audio Conversion
**Required**: Convert MP3 → PCM16 base64 on backend

**Conversion Process**:
1. Download MP3 from YouTube (already done)
2. Convert MP3 to PCM16 raw format using ffmpeg
3. Base64 encode the PCM16 data
4. Return in response (matching Lyria format)

**Backend Function**:
```python
def convert_mp3_to_pcm16_base64(mp3_path: str) -> str:
    """
    Convert MP3 to PCM16 base64 (matching Lyria output format)
    Returns: Base64-encoded PCM16 string
    """
    import subprocess
    import base64
    import tempfile
    
    # Use ffmpeg to convert MP3 to PCM16
    # Format: 48kHz, stereo, 16-bit little-endian (s16le)
    with tempfile.NamedTemporaryFile(suffix='.raw', delete=False) as tmp_file:
        raw_path = tmp_file.name
    
    subprocess.run([
        'ffmpeg', '-i', mp3_path,
        '-f', 's16le',      # 16-bit little-endian PCM
        '-ar', '48000',     # 48kHz sample rate
        '-ac', '2',         # Stereo (2 channels)
        '-y',               # Overwrite output
        raw_path
    ], check=True, capture_output=True)
    
    # Read raw PCM16 data and base64 encode
    with open(raw_path, 'rb') as f:
        pcm16_data = f.read()
    
    # Clean up temp file
    os.unlink(raw_path)
    
    # Base64 encode (matching Lyria format)
    return base64.b64encode(pcm16_data).decode('utf-8')
```

#### 2.3 Backend Response Format
**Must match Lyria response structure**:
```json
{
  "song_recommendation": {
    "song_title": "...",
    "artist": "...",
    "reasoning": "...",
    "mood": "...",
    "genre": "..."
  },
  "audio": {
    "base64": "...",  // Base64-encoded PCM16 (same as Lyria)
    "format": "pcm16",
    "sample_rate": 48000,
    "channels": 2
  },
  "location_data": {...},
  "weather_data": {...}
}
```

**OR simpler (matching current MusicObject expectation)**:
```json
{
  "song_recommendation": {...},
  "audio_base64": "...",  // Direct base64 string (like Lyria returns)
  "display_title": "Song Title - Artist"  // For UI
}
```

### Phase 3: Code Modifications

#### 3.1 MusicGenerator.ts Changes (Minimal)

**Current Code**:
```typescript
public createMusicObject(genres: string[]) {
  this.combineGenresToPrompt(genres).then(({ prompt, displayTitle }) => {
    let musicObject = this._musicObjectPrefab.instantiate(null);
    let musicObjController = musicObject.getComponent(MusicObject.getTypeName());
    musicObjController.setDisplayTitle(displayTitle);
    musicObjController.setPosition(this._spawnPosition.getTransform().getWorldPosition());
    
    Lyria.performLyriaRequest(musicRequest)
      .then((response) => {
        const b64 = response.predictions[0].bytesBase64Encoded;
        musicObjController.setB64Audio(b64);
      });
  });
}
```

**New Code** (Minimal changes - just replace API call):
```typescript
public createMusicObject(genres: string[]) {
  // Create music object immediately (same as before)
  let musicObject = this._musicObjectPrefab.instantiate(null);
  let musicObjController = musicObject.getComponent(MusicObject.getTypeName());
  
  // Set temporary display title from genres (keep existing helper)
  const displayTitle = this.generateDisplayTitle(genres);
  musicObjController.setDisplayTitle(displayTitle);
  musicObjController.setPosition(this._spawnPosition.getTransform().getWorldPosition());
  
  // Call backend API instead of Gemini + Lyria
  const userSelections = genres.join(", ");
  const lat = 40.35;  // Dummy coordinates for MVP
  const lon = -74.66;
  
  // Build URL - using GET for simplicity
  const url = `${BackendClient.BACKEND_URL}/song?prompt=${encodeURIComponent(userSelections)}&latitude=${lat}&longitude=${lon}`;
  
  BackendClient.fetchSongInfo(url)
    .then((response) => {
      // Update display title from backend recommendation
      if (response.display_title) {
        musicObjController.setDisplayTitle(response.display_title);
      }
      
      // Set audio (same format as Lyria - base64 PCM16)
      if (response.audio_base64) {
        musicObjController.setB64Audio(response.audio_base64);  // ✅ Same method!
      }
    })
    .catch((error) => {
      print(`[Backend Error] ${error}`);
      musicObjController.setDisplayTitle("Error generating, try something else");
      setTimeout(() => musicObjController.closeObject(), 1500);
    });
}

// Remove combineGenresToPrompt() method entirely
// Keep generateDisplayTitle() as helper for temporary title
```

#### 3.2 Create BackendClient.ts (Based on SpectaculAR Pattern)

**New File**: `Assets/Scripts/BackendClient.ts`

```typescript
interface BackendResponse {
  song_recommendation: {
    song_title: string;
    artist: string;
    reasoning: string;
    mood: string;
    genre: string;
  };
  audio_base64: string;  // Base64 PCM16 (same format as Lyria)
  display_title?: string;  // Optional: "Song Title - Artist"
  location_data?: any;
  weather_data?: any;
}

@component
export class BackendClient {
  // Make configurable via inspector
  @input
  static BACKEND_URL: string = "http://localhost:8080"; // Default, can be changed in inspector
  
  private static internetModule: InternetModule = require("LensStudio:InternetModule");
  
  static async fetchSongInfo(url: string): Promise<BackendResponse> {
    return new Promise((resolve, reject) => {
      BackendClient.internetModule
        .fetch(url, {
          method: "GET",
          headers: {
            "Content-Type": "application/json",
          },
        })
        .then((response) => {
          if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
          }
          return response.text();
        })
        .then((text) => {
          try {
            const data = JSON.parse(text) as BackendResponse;
            resolve(data);
          } catch (parseError) {
            reject(`Failed to parse response: ${parseError}`);
          }
        })
        .catch((error) => {
          reject(`Fetch error: ${error}`);
        });
    });
  }
}
```

#### 3.3 MusicObject.ts Changes
**NO CHANGES NEEDED** - Keep exactly as is!
- `setB64Audio()` method stays the same
- `MusicPlayer` input stays the same
- All existing code works unchanged
- Just receives base64 PCM16 from backend instead of Lyria

#### 3.4 MusicPlayer.ts Changes
**NO CHANGES NEEDED** - Keep exactly as is!
- Still uses `DynamicAudioOutput`
- Still expects `Uint8Array` of PCM16
- All existing code works unchanged

#### 3.4 SelectionController.ts Changes

**Minimal Changes**:
- `_onGenerate()` method calls `musicGenerator.createMusicObject(genres)` - this stays the same
- May need to pass image/coordinates if available, but can use defaults for now

### Phase 4: HTTP Request Implementation (Solved!)

#### 4.1 HTTP Requests - Solution Found
**From SpectaculAR**: `InternetModule` is available and works perfectly!

```typescript
private internetModule: InternetModule = require("LensStudio:InternetModule");

this.internetModule.fetch(url, {
  method: "GET",  // or "POST"
  headers: {
    "Content-Type": "application/json",
  },
})
.then((response) => response.text())
.then((text) => JSON.parse(text))
```

**For POST with form data** (if needed later):
- Can use `method: "POST"` with body
- For multipart/form-data, may need to construct manually or use RemoteServiceGateway

#### 4.2 Image Handling (Future - Not Needed for MVP)
**For MVP**: Skip image entirely, use dummy coordinates
**Backend**: Should handle missing image gracefully (use default or skip image analysis)

**Later Implementation**:
- Capture from DeviceCameraTexture
- Convert Texture to base64 (research Texture → base64 conversion)
- Send as multipart/form-data in POST request

#### 4.3 Location Handling (Future - Not Needed for MVP)
**For MVP**: Use dummy coordinates (40.35, -74.66) - already in dummy_data.txt
**Backend**: Should accept coordinates, use them for location/weather lookup

**Later Implementation**:
- Use DeviceLocationTrackingComponent
- Get real-time coordinates
- Pass to backend API

### Phase 5: Backend Modifications

#### 5.1 Add `/song` GET Endpoint (Simplified)
**File**: `backend/main.py`

**Add new endpoint** (like SpectaculAR pattern):
```python
@app.route("/song", methods=["GET"])
async def get_song():
    """
    Simplified endpoint matching SpectaculAR pattern
    GET /song?prompt=<user_selections>&latitude=40.35&longitude=-74.66
    
    Returns: JSON with song recommendation and base64 PCM16 audio
    """
    prompt = request.args.get("prompt", "")  # User selections or voice input
    latitude = float(request.args.get("latitude", 40.35))
    longitude = float(request.args.get("longitude", -74.66))
    
    # Parse prompt - comma-separated genres/instruments or voice input
    selections = [s.strip() for s in prompt.split(",")] if prompt else []
    
    try:
        # Get location/weather (skip image for MVP)
        location_data = google_api.reverse_geocode(latitude, longitude)
        weather_data = weather_api.get_weather(latitude, longitude)
        
        # Analyze with OpenAI (skip image, use selections + location/weather)
        song_recommendation = openai_client.recommend_song_from_context(
            user_selections=selections,
            location_data=location_data,
            weather_data=weather_data
        )
        
        # Download MP3
        song_query = f"{song_recommendation.get('song_title', '')} {song_recommendation.get('artist', '')}"
        youtube_url = youtube_api.search_video(song_query)
        
        if not youtube_url:
            return jsonify({"error": "Could not find song on YouTube"}), 404
        
        # Download MP3
        test_audio_dir = Path(__file__).parent.parent / "test_audio"
        test_audio_dir.mkdir(exist_ok=True)
        mp3_path = youtube_api.download_mp3(youtube_url, output_dir=str(test_audio_dir))
        
        # Convert MP3 to PCM16 base64 (matching Lyria format)
        audio_base64 = convert_mp3_to_pcm16_base64(mp3_path)
        
        # Generate display title
        display_title = f"{song_recommendation.get('song_title', '')} - {song_recommendation.get('artist', '')}"
        
        return jsonify({
            "song_recommendation": song_recommendation,
            "audio_base64": audio_base64,  # Base64 PCM16 (same as Lyria)
            "display_title": display_title,
            "location_data": {
                "formatted_address": location_data.get("formatted_address"),
                "city": location_data.get("city"),
                "state": location_data.get("state"),
                "country": location_data.get("country")
            },
            "weather_data": weather_data
        })
    except Exception as e:
        print(f"Error in /song endpoint: {str(e)}")
        return jsonify({"error": str(e)}), 500
```

#### 5.2 Add Audio Conversion Function
**File**: `backend/audio_converter.py` (new file)

```python
"""
Audio conversion utilities
Converts MP3 to PCM16 base64 format (matching Lyria output)
"""
import os
import subprocess
import base64
import tempfile


def convert_mp3_to_pcm16_base64(mp3_path: str) -> str:
    """
    Convert MP3 to PCM16 base64 (matching Lyria output format)
    
    Args:
        mp3_path: Path to MP3 file
        
    Returns:
        Base64-encoded PCM16 string (same format as Lyria)
    """
    if not os.path.exists(mp3_path):
        raise FileNotFoundError(f"MP3 file not found: {mp3_path}")
    
    # Create temporary file for raw PCM16 output
    with tempfile.NamedTemporaryFile(suffix='.raw', delete=False) as tmp_file:
        raw_path = tmp_file.name
    
    try:
        # Use ffmpeg to convert MP3 to PCM16
        # Format: 48kHz, stereo, 16-bit little-endian (s16le)
        result = subprocess.run([
            'ffmpeg',
            '-i', mp3_path,
            '-f', 's16le',      # 16-bit little-endian PCM
            '-ar', '48000',     # 48kHz sample rate
            '-ac', '2',         # Stereo (2 channels)
            '-y',               # Overwrite output
            raw_path
        ], check=True, capture_output=True, text=True)
        
        # Read raw PCM16 data
        with open(raw_path, 'rb') as f:
            pcm16_data = f.read()
        
        # Base64 encode (matching Lyria format)
        audio_base64 = base64.b64encode(pcm16_data).decode('utf-8')
        
        return audio_base64
        
    except subprocess.CalledProcessError as e:
        raise Exception(f"ffmpeg conversion failed: {e.stderr}")
    finally:
        # Clean up temp file
        if os.path.exists(raw_path):
            os.unlink(raw_path)
```

**Import in main.py**:
```python
from audio_converter import convert_mp3_to_pcm16_base64
```

#### 5.3 Modify OpenAI Client for User Selections
**File**: `backend/openai_client.py`

**Add new method** (or modify existing):
```python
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
    # Build context
    location_context = self._build_location_context(location_data)
    weather_context = self._build_weather_context(weather_data)
    selections_context = f"User selected: {', '.join(user_selections)}" if user_selections else ""
    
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
        return result
        
    except Exception as e:
        raise Exception(f"OpenAI API error: {str(e)}")
```

## Implementation Steps (Order of Execution)

### Step 1: Backend Audio Conversion
1. Create `backend/audio_converter.py` with `convert_mp3_to_pcm16_base64()` function
2. Test conversion with sample MP3 file
3. Verify output format matches Lyria (base64 PCM16, 48kHz, stereo)
4. Test base64 decoding and playback (if possible)

### Step 2: Backend `/song` Endpoint
1. Add `/song` GET endpoint to `backend/main.py`
2. Add `prompt` parameter parsing (comma-separated genres or voice input)
3. Add `recommend_song_from_context()` method to OpenAI client (no image needed)
4. Integrate audio conversion into endpoint
5. Test with sample selections: `GET /song?prompt=Jazz,Electronic&latitude=40.35&longitude=-74.66`
6. Verify response includes `audio_base64` field

### Step 3: Lens Studio HTTP Client
1. Create `BackendClient.ts` using `InternetModule` (copy SpectaculAR pattern)
2. Test basic GET request to backend health endpoint
3. Test `/song` endpoint with sample prompt
4. Verify JSON parsing works correctly
5. Verify `audio_base64` field is present in response

### Step 4: Integrate Backend Client (Minimal Changes)
1. Modify `MusicGenerator.ts`:
   - Remove `combineGenresToPrompt()` method
   - Remove Gemini imports
   - Replace Lyria call with `BackendClient.fetchSongInfo()`
   - Keep `setB64Audio()` call (same as before)
2. Remove Lyria imports
3. Update error handling (keep existing pattern)

### Step 5: NO Changes to MusicObject or MusicPlayer
- Keep `MusicObject.ts` exactly as is
- Keep `MusicPlayer.ts` exactly as is
- No prefab changes needed
- Everything should work with base64 PCM16 from backend

### Step 6: Testing & Refinement
1. Test with various genre/instrument combinations
2. Test with voice input
3. Verify audio plays correctly (same as Lyria)
4. Test error scenarios (network failures, invalid responses)
5. Verify 3D object generation still works
6. Compare audio quality with original Lyria output

## Potential Issues & Solutions

### Issue 1: HTTP Requests - SOLVED ✅
**Solution Found**: `InternetModule` works perfectly (from SpectaculAR)
- No custom modules needed
- Standard fetch-like API
- Works in Lens Studio

### Issue 2: Image Upload Complexity
**Solution**: 
- For MVP: Skip image entirely, use dummy coordinates
- Backend should handle missing image gracefully
- Later: Research Texture → base64 conversion if needed

### Issue 3: Audio Format Conversion
**Solution**: Backend-side conversion (MP3 → PCM16 base64)
- Use ffmpeg to convert MP3 to PCM16 raw format
- Base64 encode the result
- Match exact format: 48kHz, stereo, 16-bit little-endian
- Test with sample files to ensure compatibility

### Issue 4: Network Latency
**Solution**: 
- Show loading spinner (already exists in MusicObject)
- Audio conversion happens on backend
- User sees progress via spinner
- Consider caching popular songs later

### Issue 5: Backend URL Configuration
**Solution**: 
- Make backend URL configurable in BackendClient (inspector input)
- Support both localhost (development) and production URLs
- Can use environment detection or manual configuration

### Issue 6: CORS/Network Access
**Solution**:
- Ensure backend allows CORS if needed
- Test network connectivity in Lens Studio
- May need to configure backend for external access

### Issue 7: Audio Quality/Format Matching
**Solution**:
- Ensure ffmpeg conversion matches Lyria format exactly
- Test with same song from both sources
- Verify sample rate (48kHz) and channels (stereo)
- Check byte order (little-endian)

## Testing Checklist

- [ ] Backend converts MP3 to PCM16 correctly (ffmpeg works)
- [ ] Backend PCM16 output matches Lyria format (48kHz, stereo, s16le)
- [ ] Backend `/song` endpoint accepts prompt parameter
- [ ] Backend incorporates user selections into song recommendation
- [ ] Backend returns `audio_base64` field (base64 PCM16)
- [ ] InternetModule.fetch() works in Lens Studio
- [ ] BackendClient can reach backend from Lens Studio
- [ ] BackendClient can parse JSON response correctly
- [ ] MusicGenerator successfully calls backend
- [ ] MusicObject.setB64Audio() receives base64 string correctly
- [ ] MusicPlayer plays audio correctly (same as Lyria)
- [ ] 3D object generation still works (Snap3D)
- [ ] Error handling works for network failures
- [ ] Error handling works for invalid responses
- [ ] Loading spinner shows during processing
- [ ] Play button enables after audio loads
- [ ] Audio quality matches original Lyria output

## Files to Create/Modify

### New Files:
- `Assets/Scripts/BackendClient.ts` - HTTP client using InternetModule (based on SpectaculAR pattern)
- `backend/audio_converter.py` - MP3 to PCM16 base64 conversion

### Modified Files:
- `Assets/Scripts/MusicGenerator.ts` - Replace Gemini/Lyria with BackendClient, remove combineGenresToPrompt()
- `backend/main.py` - Add `/song` GET endpoint, add user selections support, integrate audio conversion
- `backend/openai_client.py` - Add `recommend_song_from_context()` method (no image needed)

### Unchanged Files (Keep exactly as-is):
- `Assets/Scripts/MusicObject.ts` - NO CHANGES (still uses setB64Audio())
- `Assets/Scripts/MusicPlayer.ts` - NO CHANGES (still uses DynamicAudioOutput)
- `Assets/Scripts/SelectionController.ts` - NO CHANGES (still calls createMusicObject with genres)
- `Assets/Scripts/Snap3DObject.ts` - NO CHANGES (3D generation stays the same)
- All UI code, prefabs, and other scripts - NO CHANGES

## Next Steps

1. **✅ HTTP APIs Found** - InternetModule works (from SpectaculAR)
2. **✅ Audio Solution Found** - Use AudioComponent with AudioTrackAsset (from SpectaculAR)
3. **Implement backend `/song` endpoint** - Add GET endpoint with prompt parameter
4. **Create BackendClient.ts** - Copy SpectaculAR's InternetModule pattern
5. **Modify MusicObject.ts** - Replace DynamicAudioOutput with AudioComponent
6. **Modify MusicGenerator.ts** - Replace Gemini/Lyria with BackendClient
7. **Test end-to-end** - Verify MP3 download and playback works

## Key Insights from SpectaculAR

1. **InternetModule.fetch()** - Works like standard fetch, perfect for HTTP requests ✅
2. **Simple GET endpoints** - Easier than POST with multipart/form-data for MVP ✅
3. **Minimal client changes** - Keep existing audio playback system, just change data source ✅

## Key Decision: Keep Existing Audio System

**Why**: Minimize client-side changes, reduce risk of breaking existing functionality
- MusicObject.ts and MusicPlayer.ts are proven to work
- Just need to match Lyria's output format (base64 PCM16)
- Backend handles all complexity (conversion, format matching)
- Client code stays simple and unchanged

