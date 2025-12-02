import { MusicObject } from "./MusicObject";
import { BackendClient } from "./BackendClient";
import { setTimeout } from "SpectaclesInteractionKit.lspkg/Utils/FunctionTimingUtils";
import { SurroundingsInfoPanel } from "./SurroundingsInfoPanel";

@component
export class MusicGenerator extends BaseScriptComponent {
  @input private _spawnPosition: SceneObject;
  private _musicObjectPrefab: ObjectPrefab = requireAsset(
    "../Prefabs/MusicObject.prefab"
  ) as ObjectPrefab;
  private _surroundingsPanel: SurroundingsInfoPanel | null = null;

  onAwake() {
    // SurroundingsInfoPanel will be found dynamically when needed (optional feature)
  }

  public createMusicObject(genres: string[]) {
    print("============================================================");
    print("[MusicGenerator] ===== CREATE MUSIC OBJECT ======");
    print(`[MusicGenerator] Genres received: ${genres.join(", ")}`);
    print(`[MusicGenerator] Number of genres: ${genres.length}`);
    
    // Create music object immediately (same as before)
    print(`[MusicGenerator] Instantiating music object prefab...`);
    let musicObject = this._musicObjectPrefab.instantiate(null);
    let musicObjController = musicObject.getComponent(
      MusicObject.getTypeName()
    );
    print(`[MusicGenerator] ✓ Music object created`);
    
    // Set temporary display title from genres (keep existing helper)
    const displayTitle = this.generateDisplayTitle(genres);
    print(`[MusicGenerator] Temporary display title: "${displayTitle}"`);
    musicObjController.setDisplayTitle(displayTitle);
    
    const spawnPos = this._spawnPosition.getTransform().getWorldPosition();
    print(`[MusicGenerator] Setting position: (${spawnPos.x}, ${spawnPos.y}, ${spawnPos.z})`);
    musicObjController.setPosition(spawnPos);
    
    // Call backend API instead of Gemini + Lyria
    const userSelections = genres.join(", ");
    const lat = 40.35;  // Dummy coordinates for MVP
    const lon = -74.66;
    
    print(`[MusicGenerator] User selections: "${userSelections}"`);
    print(`[MusicGenerator] Coordinates: lat=${lat}, lon=${lon}`);
    
    // Build URL - using GET for simplicity
    const url = `${BackendClient.BACKEND_URL}/song?prompt=${encodeURIComponent(userSelections)}&latitude=${lat}&longitude=${lon}`;
    
    print(`[MusicGenerator] Calling backend API...`);
    print(`[MusicGenerator] Full URL: ${url}`);
    
    const requestStartTime = Date.now();
    print(`[MusicGenerator] >>> Sending request at ${new Date(requestStartTime).toISOString()}`);
    
    BackendClient.fetchSongInfo(url)
      .then((response) => {
        const elapsed = Date.now() - requestStartTime;
        print(`[MusicGenerator] ✓ Backend response received in ${elapsed}ms`);
        print(`[MusicGenerator] Response keys: ${Object.keys(response || {}).join(", ") || "none"}`);
        print(`[MusicGenerator] Processing response...`);
        print(`[MusicGenerator] Song recommendation payload: ${JSON.stringify(response.song_recommendation || {}, null, 2)}`);
        print(`[MusicGenerator] Location payload: ${JSON.stringify(response.location_data || {}, null, 2)}`);
        print(`[MusicGenerator] Weather payload: ${JSON.stringify(response.weather_data || {}, null, 2)}`);
        
        // Update surroundings info panel with backend data
        this.updateSurroundingsPanel(response);
        
        // Update display title from backend recommendation
        if (response.display_title) {
          print(`[MusicGenerator] Using display_title from response: "${response.display_title}"`);
          musicObjController.setDisplayTitle(response.display_title);
        } else if (response.song_recommendation) {
          const title = `${response.song_recommendation.song_title} - ${response.song_recommendation.artist}`;
          print(`[MusicGenerator] Constructed title from recommendation: "${title}"`);
          musicObjController.setDisplayTitle(title);
        } else {
          print(`[MusicGenerator] ⚠️ No display title available, keeping temporary title`);
        }
        
        // Set audio (same format as Lyria - base64 PCM16)
        if (response.audio_base64) {
          print(`[MusicGenerator] Setting audio data...`);
          print(`[MusicGenerator] Audio base64 length: ${response.audio_base64.length} characters`);
          const preview = response.audio_base64.substring(0, 64);
          print(`[MusicGenerator] Audio base64 preview: ${preview}...`);
          musicObjController.setB64Audio(response.audio_base64);  // ✅ Same method!
          print(`[MusicGenerator] ✓ Audio set successfully`);
        } else {
          print(`[MusicGenerator] ❌ ERROR: No audio_base64 in response`);
          throw new Error("No audio_base64 in response");
        }
        
        print("============================================================");
        print("[MusicGenerator] ✓ Music object creation completed successfully");
        print("============================================================");
      })
      .catch((error) => {
        const elapsed = Date.now() - requestStartTime;
        print(`[MusicGenerator] ❌ Backend Error after ${elapsed}ms: ${error}`);
        if (error && (error as any).stack) {
          print(`[MusicGenerator] Error stack: ${(error as any).stack}`);
        }
        print(`[MusicGenerator] Error JSON: ${JSON.stringify(error, null, 2)}`);
        print(`[MusicGenerator] Error details: ${JSON.stringify(error)}`);
        musicObjController.setDisplayTitle(
          "Error generating, try something else"
        );
        print(`[MusicGenerator] Displaying error message and closing object in 1.5s...`);
        setTimeout(() => {
          musicObjController.closeObject();
        }, 1500);
        print("============================================================");
      });
  }
  
  private generateDisplayTitle(genres: string[]): string {
    // Simple helper to generate temporary display title from genres
    if (genres.length === 0) {
      return "Music";
    }
    if (genres.length <= 4) {
      return genres.join(" ");
    }
    return genres.slice(0, 4).join(" ");
  }

  // Removed combineGenresToPrompt() - no longer needed
  // Backend handles prompt generation from user selections

  /**
   * Update the surroundings info panel with backend response data
   * This is an optional feature - if the panel isn't found, it silently skips
   */
  private updateSurroundingsPanel(response: any) {
    // Panel is optional - if not found, just skip silently
    // To enable: Wire SurroundingsInfoPanel component to _surroundingsPanel input in Lens Studio
    if (this._surroundingsPanel && this._surroundingsPanel.enabled) {
      try {
        print(`[MusicGenerator] Updating surroundings info panel...`);
        this._surroundingsPanel.updateFromBackendResponse(response);
        print(`[MusicGenerator] ✓ Surroundings info panel updated`);
      } catch (error) {
        print(`[MusicGenerator] ⚠️ Error updating surroundings panel: ${error}`);
      }
    }
  }
}
