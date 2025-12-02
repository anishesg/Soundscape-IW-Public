# Implementation Plan: AI Analysis UI for Soundscape

## Overview
This plan outlines how to add UI elements that display real-time AI analysis of the user's surroundings, including conditions, vibe, and contextual information. The implementation will integrate seamlessly with the existing AI Music Gen 2 UI structure.

## Analysis of Reference Projects

### How Video Streaming Works in Reference Projects

#### 1. **AI Playground & Agentic Playground Pattern**
Both projects use the same approach for video streaming:

**Key Components:**
- `VideoController` from `RemoteServiceGateway.lspkg/Helpers/VideoController`
- Initialized with compression settings:
  ```typescript
  private videoController: VideoController = new VideoController(
    1500,  // maxWidth
    CompressionQuality.HighQuality,
    EncodingType.Jpg
  );
  ```

**Streaming Flow:**
1. **Setup**: VideoController is initialized with encoding settings
2. **Start Recording**: `videoController.startRecording()` begins capturing frames
3. **Frame Encoding**: `onEncodedFrame` event fires with base64-encoded JPEG frames
4. **Send to AI**: Frames are sent via websocket to Gemini Live or OpenAI Realtime
5. **AI Analysis**: AI processes video frames and responds with text/audio
6. **Stop Recording**: `videoController.stopRecording()` when done

**Example from GeminiAssistant.ts:**
```typescript
if (this.haveVideoInput) {
  this.videoController.onEncodedFrame.add((encodedFrame) => {
    const message = {
      realtime_input: {
        media_chunks: [{
          mime_type: "image/jpeg",
          data: encodedFrame,
        }],
      },
    } as GeminiTypes.Live.RealtimeInput;
    this.GeminiLive.send(message);
  });
}
```

### 2. **Current Backend Capabilities**

The Soundscape backend already provides:
- **Location Data**: `formatted_address`, `city`, `state`, `country`, `nearby_places`
- **Weather Data**: `condition`, `temperature`, `humidity`, etc.
- **AI Analysis**: Song recommendations with `genre`, `mood`, `reasoning`
- **Image Analysis**: Via `/analyze` endpoint (POST with image file)

## Proposed Implementation

### Phase 1: Video Capture Component

**New Script: `SurroundingsAnalyzer.ts`**

This component will:
1. Periodically capture video frames from the device camera
2. Send frames to the backend `/analyze` endpoint
3. Receive and parse analysis results
4. Emit events with analysis data for UI consumption

**Key Features:**
- Configurable capture interval (e.g., every 5-10 seconds)
- Automatic start/stop based on app state
- Error handling and retry logic
- Caching to avoid redundant API calls

**Implementation:**
```typescript
@component
export class SurroundingsAnalyzer extends BaseScriptComponent {
  @input private captureInterval: number = 5; // seconds
  @input private enabled: boolean = true;
  
  private videoController: VideoController;
  private captureTimer: number | null = null;
  private lastAnalysis: AnalysisData | null = null;
  
  public analysisEvent: Event<AnalysisData> = new Event<AnalysisData>();
  
  // Capture frame and send to backend
  private captureAndAnalyze() {
    // Use VideoController to get current frame
    // Send to backend /analyze endpoint
    // Parse response and emit analysisEvent
  }
}
```

### Phase 2: UI Display Components

#### Option A: Overlay Panel (Recommended)
A compact overlay panel that appears above or below the existing UI frame, showing:
- **Location Badge**: Current city/location
- **Weather Icon + Temp**: Visual weather indicator
- **Vibe Indicator**: Emoji or icon representing the detected vibe
- **Analysis Summary**: Short text snippet from AI analysis

**Positioning:**
- Above the main UI frame (top overlay)
- Or below the hand-docked menu (bottom overlay)
- Uses `Headlock` component for stable positioning

#### Option B: Integrated into Existing Frame
Add a new section within the existing `LyriaSynthUI` Frame:
- **New Tab/Page**: "Context" or "Surroundings"
- Shows detailed analysis when selected
- Integrates with existing `SecondaryUIController` pattern

#### Option C: Floating Info Cards
Small floating cards that appear around the UI:
- **Location Card**: Positioned top-left
- **Weather Card**: Positioned top-right  
- **Vibe Card**: Positioned near music generation area
- Cards fade in/out based on relevance

### Phase 3: Data Flow Integration

**Backend Integration:**
1. **Periodic Analysis**: Every 5-10 seconds, capture frame and call `/analyze`
2. **Response Parsing**: Extract location, weather, and vibe data
3. **UI Updates**: Update UI elements with new data
4. **Caching**: Only update UI when data actually changes

**Backend Response Structure:**
```json
{
  "location_data": {
    "formatted_address": "...",
    "city": "New York",
    "state": "NY",
    "country": "USA"
  },
  "weather_data": {
    "condition": "Sunny",
    "temperature": 22,
    "humidity": 65
  },
  "song_recommendation": {
    "genre": "Jazz",
    "mood": "Chill",
    "reasoning": "Perfect sunny day for smooth jazz..."
  }
}
```

### Phase 4: Visual Design

#### UI Component Structure

**SurroundingsInfoPanel.ts** (New Component)
- Manages display of all analysis information
- Handles animations and transitions
- Updates based on `SurroundingsAnalyzer` events

**Visual Elements:**
1. **Location Badge**
   - Text component showing city name
   - Small icon (📍)
   - Background: Semi-transparent rounded rectangle

2. **Weather Display**
   - Icon based on condition (☀️ 🌧️ ⛅)
   - Temperature in large text
   - Condition text below

3. **Vibe Indicator**
   - Large emoji representing mood
   - Animated pulse effect when vibe changes
   - Text label below

4. **Analysis Text**
   - Scrollable text area
   - Shows AI reasoning/analysis
   - Auto-scrolls to latest content

#### Layout Options

**Option 1: Horizontal Bar (Top)**
```
[📍 Location] [☀️ 22°C] [😎 Chill Vibe] [Analysis: ...]
```

**Option 2: Vertical Stack (Side)**
```
📍 New York
☀️ 22°C Sunny
😎 Chill Vibe
━━━━━━━━━━
Analysis:
Perfect sunny day...
```

**Option 3: Compact Cards**
```
┌─────────────┐
│ 📍 NYC      │
│ ☀️ 22°C     │
└─────────────┘
┌─────────────┐
│ 😎 Chill    │
│ Perfect...  │
└─────────────┘
```

## Implementation Steps

### Step 1: Create Video Capture Component
1. Create `SurroundingsAnalyzer.ts` script
2. Integrate `VideoController` for frame capture
3. Implement periodic capture logic
4. Add backend API communication
5. Test frame capture and API calls

### Step 2: Create UI Display Components
1. Create `SurroundingsInfoPanel.ts` script
2. Design UI layout (choose one of the options above)
3. Create scene objects for each display element
4. Implement update logic for each element
5. Add animations and transitions

### Step 3: Integrate with Existing UI
1. Add `SurroundingsInfoPanel` to scene hierarchy
2. Position relative to existing `LyriaSynthUI` frame
3. Configure `Headlock` or `Billboard` for positioning
4. Test visibility and interaction with existing UI

### Step 4: Connect Data Flow
1. Wire `SurroundingsAnalyzer` events to `SurroundingsInfoPanel`
2. Implement data parsing and formatting
3. Add error handling and fallback displays
4. Test with real backend responses

### Step 5: Polish & Optimization
1. Add smooth animations for data updates
2. Implement caching to reduce API calls
3. Add loading states and error indicators
4. Optimize frame capture frequency
5. Test performance impact

## Technical Considerations

### Performance
- **Frame Capture**: Limit to 1 frame every 5-10 seconds to reduce API calls
- **UI Updates**: Batch updates to avoid excessive re-renders
- **Caching**: Cache analysis results for 30-60 seconds before re-analyzing

### Error Handling
- **Network Errors**: Show cached data or "Analyzing..." state
- **API Failures**: Graceful degradation, show partial data
- **Camera Access**: Handle cases where camera is unavailable

### User Experience
- **Non-Intrusive**: UI should not block existing functionality
- **Optional**: Consider toggle to show/hide analysis panel
- **Contextual**: Only show relevant information
- **Smooth Transitions**: Animate data changes

## File Structure

```
AI Music Gen 2/
├── Assets/
│   └── Scripts/
│       ├── SurroundingsAnalyzer.ts      (NEW)
│       ├── SurroundingsInfoPanel.ts     (NEW)
│       └── ... (existing scripts)
└── Scene.scene
    └── (Add new scene objects for UI display)
```

## MCP Integration Opportunities

Use MCP to query for:
1. **Spectacles Device Info**: Get device capabilities, camera specs
2. **Scene Graph**: Understand current UI structure for positioning
3. **Component Info**: Query available UI components and their properties
4. **Asset Library**: Find suitable icons/materials for weather/location displays

## Alternative: Simplified Approach

If full video streaming is too complex initially, we can:

1. **Use Existing Backend Data**: The `/song` endpoint already returns location and weather data
2. **Display Static Info**: Show location/weather from the last music generation
3. **Add Periodic Refresh**: Periodically call backend with current coordinates (no image needed)
4. **Gradual Enhancement**: Add video analysis later as Phase 2

This simplified approach would:
- Use existing backend infrastructure
- Display data that's already available
- Require minimal new code
- Can be enhanced with video analysis later

## Recommended Approach

**Start with Simplified Approach:**
1. Extract location/weather data from existing `/song` endpoint responses
2. Create `SurroundingsInfoPanel` to display this data
3. Position it as an overlay above/below existing UI
4. Update it whenever music is generated

**Then Enhance:**
1. Add periodic background analysis (every 30-60 seconds)
2. Implement video frame capture
3. Add real-time vibe detection
4. Enhance with more detailed analysis

This phased approach allows for:
- Quick initial implementation
- User feedback and iteration
- Gradual feature enhancement
- Lower risk of breaking existing functionality

## Next Steps

1. **Review and Approve Plan**: Confirm approach and design choices
2. **Create SurroundingsInfoPanel**: Start with UI display component
3. **Extract Backend Data**: Modify MusicGenerator to expose location/weather data
4. **Integrate and Test**: Add to scene and test with existing workflow
5. **Iterate**: Refine based on user feedback and testing

