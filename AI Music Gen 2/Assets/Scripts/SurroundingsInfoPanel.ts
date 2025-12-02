/**
 * SurroundingsInfoPanel - Displays AI analysis of surroundings
 * Shows location, weather, and vibe information above the category menu
 */

@component
export class SurroundingsInfoPanel extends BaseScriptComponent {
  @input
  private _locationText: Text;
  
  @input
  private _weatherText: Text;
  
  @input
  private _vibeText: Text;
  
  @input
  private _panelObject: SceneObject;

  onAwake() {
    // Initialize with default/empty values
    this.updateDisplay("", "", "");
  }

  /**
   * Update the panel with new surroundings data
   */
  public updateDisplay(location: string, weather: string, vibe: string) {
    if (this._locationText) {
      this._locationText.text = location || "📍 Locating...";
    }
    if (this._weatherText) {
      this._weatherText.text = weather || "🌤️ Weather...";
    }
    if (this._vibeText) {
      this._vibeText.text = vibe || "✨ Analyzing...";
    }
  }

  /**
   * Update from backend response data
   */
  public updateFromBackendResponse(response: any) {
    let location = "";
    let weather = "";
    let vibe = "";

    // Extract location data
    if (response.location_data) {
      const loc = response.location_data;
      if (loc.city && loc.state) {
        location = `📍 ${loc.city}, ${loc.state}`;
      } else if (loc.formatted_address) {
        // Use first part of formatted address
        const parts = loc.formatted_address.split(",");
        location = `📍 ${parts[0]}`;
      } else if (loc.country) {
        location = `📍 ${loc.country}`;
      }
    }

    // Extract weather data
    if (response.weather_data) {
      const w = response.weather_data;
      const temp = w.temperature ? Math.round(w.temperature) : null;
      const condition = w.condition || "";
      
      if (temp !== null && condition) {
        weather = `🌤️ ${temp}°F ${condition}`;
      } else if (temp !== null) {
        weather = `🌤️ ${temp}°F`;
      } else if (condition) {
        weather = `🌤️ ${condition}`;
      }
    }

    // Extract vibe/mood from song recommendation
    if (response.song_recommendation) {
      const rec = response.song_recommendation;
      if (rec.mood) {
        vibe = `✨ ${rec.mood}`;
      } else if (rec.genre) {
        vibe = `✨ ${rec.genre} vibes`;
      }
    }

    this.updateDisplay(location, weather, vibe);
  }

  /**
   * Show/hide the panel
   */
  public setVisible(visible: boolean) {
    if (this._panelObject) {
      this._panelObject.enabled = visible;
    }
  }
}

