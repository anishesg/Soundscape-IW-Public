/**
 * BackendClient - HTTP client for Soundscape backend API
 * Uses InternetModule for HTTP requests (based on SpectaculAR pattern)
 */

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
  video_id?: string;  // For two-step response
  status?: string;  // For two-step response
  audio_url?: string;  // For two-step response
}

interface AudioResponse {
  audio_base64: string;
}

export class BackendClient {
  // Backend URL - hosted on Render.com
  // NOTE:
  // - For HTTPS to work, enable "Experimental API" in Lens Studio:
  //   Edit > Project Settings > Experimental Features > Enable "Experimental API"
  static BACKEND_URL: string = "https://soundscape-iw.onrender.com";
  
  private static internetModule: InternetModule = require("LensStudio:InternetModule");
  
  static async fetchAudio(videoId: string): Promise<AudioResponse> {
    return new Promise((resolve, reject) => {
      const audioUrl = `${BackendClient.BACKEND_URL}/song/audio?video_id=${encodeURIComponent(videoId)}`;
      const startTime = Date.now();
      
      print("============================================================");
      print("[BackendClient] ===== FETCHING AUDIO ======");
      print(`[BackendClient] Video ID: ${videoId}`);
      print(`[BackendClient] Audio URL: ${audioUrl}`);
      print("============================================================");
      
      BackendClient.internetModule
        .fetch(audioUrl, {
          method: "GET",
          headers: {
            "Content-Type": "application/json",
          },
        })
        .then((response) => {
          const elapsed = Date.now() - startTime;
          print(`[BackendClient] Audio response received in ${elapsed}ms`);
          
          if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
          }
          
          return response.text();
        })
        .then((text) => {
          const data = JSON.parse(text) as AudioResponse;
          print(`[BackendClient] ✓ Audio received, length: ${data.audio_base64.length} characters`);
          resolve(data);
        })
        .catch((error) => {
          print(`[BackendClient] ❌ Audio fetch error: ${error}`);
          reject(error);
        });
    });
  }
  
  static async fetchSongInfo(url: string): Promise<BackendResponse> {
    return new Promise((resolve, reject) => {
      print("============================================================");
      print("[BackendClient] ===== NEW REQUEST ======");
      print(`[BackendClient] Backend URL: ${BackendClient.BACKEND_URL}`);
      print(`[BackendClient] Full URL: ${url}`);
      print(`[BackendClient] Method: GET`);
      print("============================================================");
      
      const startTime = Date.now();
      
      BackendClient.internetModule
        .fetch(url, {
          method: "GET",
          headers: {
            "Content-Type": "application/json",
          },
        })
        .then((response) => {
          const elapsed = Date.now() - startTime;
          print(`[BackendClient] Response received in ${elapsed}ms`);
          print(`[BackendClient] Response status: ${response.status}`);
          print(`[BackendClient] Response OK: ${response.ok}`);
          
          if (!response.ok) {
            print(`[BackendClient] ❌ HTTP error! status: ${response.status}`);
            throw new Error(`HTTP error! status: ${response.status}`);
          }
          
          print(`[BackendClient] Reading response text...`);
          return response.text();
        })
        .then((text) => {
          print(`[BackendClient] Response text received, length: ${text.length} characters`);
          print(`[BackendClient] First 200 chars: ${text.substring(0, 200)}...`);
          
          try {
            print(`[BackendClient] Parsing JSON...`);
            const data = JSON.parse(text) as BackendResponse;
            print(`[BackendClient] ✓ JSON parsed successfully`);
            print(`[BackendClient] Response keys: ${Object.keys(data).join(", ")}`);
            
            // Check if this is two-step response (has video_id, no audio_base64 yet)
            const isTwoStep = data.status === "completed" && data.video_id && !data.audio_base64;
            
            if (isTwoStep) {
              print("============================================================");
              print(`[BackendClient] ✓ METADATA RECEIVED (Two-step response)`);
              print(`[BackendClient] Status: ${data.status}`);
              print(`[BackendClient] Video ID: ${data.video_id}`);
              print(`[BackendClient] Display title: ${data.display_title || 'N/A'}`);
              print(`[BackendClient] Now fetching audio separately...`);
              print("============================================================");
              
              // Fetch audio separately
              BackendClient.fetchAudio(data.video_id)
                .then((audioResponse) => {
                  // Merge audio into response
                  data.audio_base64 = audioResponse.audio_base64;
                  const finalTime = Date.now() - startTime;
                  print("============================================================");
                  print(`[BackendClient] ✓ FULL REQUEST COMPLETED`);
                  print(`[BackendClient] Total time: ${(finalTime / 1000).toFixed(2)}s`);
                  print(`[BackendClient] Audio size: ${(data.audio_base64.length / 1024 / 1024).toFixed(2)} MB`);
                  print(`[BackendClient] Song Title: ${data.song_recommendation?.song_title || 'Unknown'}`);
                  print(`[BackendClient] Artist: ${data.song_recommendation?.artist || 'Unknown'}`);
                  print("============================================================");
                  resolve(data);
                })
                .catch((audioError) => {
                  print(`[BackendClient] ❌ Failed to fetch audio: ${audioError}`);
                  reject(audioError);
                });
            } else if (data.audio_base64) {
              // Single-step response (backwards compatibility)
              print(`[BackendClient] ✓ Response validation passed`);
              print(`[BackendClient] Song Title: ${data.song_recommendation?.song_title || 'Unknown'}`);
              print(`[BackendClient] Artist: ${data.song_recommendation?.artist || 'Unknown'}`);
              print(`[BackendClient] Genre: ${data.song_recommendation?.genre || 'Unknown'}`);
              print(`[BackendClient] Mood: ${data.song_recommendation?.mood || 'Unknown'}`);
              print(`[BackendClient] Audio base64 length: ${data.audio_base64.length} characters`);
              print(`[BackendClient] Display title: ${data.display_title || 'N/A'}`);
              print("============================================================");
              print("[BackendClient] ✓ Request completed successfully");
              print("============================================================");
              resolve(data);
            } else {
              print(`[BackendClient] ❌ ERROR: Response missing audio_base64 and no video_id for two-step fetch`);
              print(`[BackendClient] Available fields: ${Object.keys(data).join(", ")}`);
              throw new Error("Invalid response format - missing audio_base64 and video_id");
            }
          } catch (parseError) {
            print(`[BackendClient] ❌ JSON parse error: ${parseError}`);
            print(`[BackendClient] Response text that failed to parse: ${text.substring(0, 500)}`);
            reject(`Failed to parse response: ${parseError}`);
          }
        })
        .catch((error) => {
          const elapsed = Date.now() - startTime;
          print(`[BackendClient] ❌ Fetch error after ${elapsed}ms: ${error}`);
          print(`[BackendClient] Error type: ${typeof error}`);
          print(`[BackendClient] Error details: ${JSON.stringify(error)}`);
          
          // Check for URL security error
          const errorStr = String(error);
          if (errorStr.includes("not secure") || errorStr.includes("insecure")) {
            print("============================================================");
            print("[BackendClient] ⚠️ URL SECURITY ERROR DETECTED");
            print("[BackendClient] To fix this, choose one option:");
            print("[BackendClient] 1. Enable Experimental API in Lens Studio:");
            print("[BackendClient]    Edit > Project Settings > Experimental Features");
            print("[BackendClient]    Enable 'Experimental API' checkbox");
            print("[BackendClient] 2. Use HTTPS tunnel (ngrok):");
            print("[BackendClient]    Run: ngrok http 8080");
            print("[BackendClient]    Update BACKEND_URL to the HTTPS URL");
            print("============================================================");
          }
          
          // Check for status 0 (connection failed)
          if (errorStr.includes("status: 0") || errorStr.includes("status 0")) {
            print("============================================================");
            print("[BackendClient] ⚠️ CONNECTION FAILED (Status 0)");
            print("[BackendClient] This usually means:");
            print("[BackendClient] 1. Backend server is not running");
            print("[BackendClient] 2. Wrong IP address (localhost doesn't work on device)");
            print("[BackendClient] 3. Firewall blocking connection");
            print("[BackendClient] 4. Device and computer not on same network");
            print("[BackendClient] Current URL: " + BackendClient.BACKEND_URL);
            print("[BackendClient] Make sure:");
            print("[BackendClient] - Backend is running: python -m backend.main");
            print("[BackendClient] - Use your computer's local IP (not localhost)");
            print("[BackendClient] - Both devices on same WiFi network");
            print("============================================================");
          }
          
          print("============================================================");
          reject(`Fetch error: ${error}`);
        });
    });
  }
}
