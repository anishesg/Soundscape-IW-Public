import { Snap3DObject } from "./Snap3DObject";
import { Frame } from "SpectaclesUIKit.lspkg/Scripts/Components/Frame/Frame";
import { GoogleGenAI } from "RemoteServiceGateway.lspkg/HostedExternal/GoogleGenAI";
import { GoogleGenAITypes } from "RemoteServiceGateway.lspkg/HostedExternal/GoogleGenAITypes";
import { Snap3D } from "RemoteServiceGateway.lspkg/HostedSnap/Snap3D";
import { Snap3DTypes } from "RemoteServiceGateway.lspkg/HostedSnap/Snap3DTypes";
import { MusicPlayer } from "./MusicPlayer";
import animate from "SpectaclesInteractionKit.lspkg/Utils/animate";
import { setTimeout } from "SpectaclesInteractionKit.lspkg/Utils/FunctionTimingUtils";
import { RoundButton } from "SpectaclesUIKit.lspkg/Scripts/Components/Button/RoundButton";
import WorldCameraFinderProvider from "SpectaclesInteractionKit.lspkg/Providers/CameraProvider/WorldCameraFinderProvider";
@component
export class MusicObject extends BaseScriptComponent {
  private _b64Audio: string;
  private _decodedAudio: Uint8Array;
  private _hasAudio: boolean = false;
  private _baseScale: vec3;
  private _cancelAnim: (() => void) | null = null;
  @input
  private _snap3DObject: Snap3DObject;
  @input
  private _frame: Frame;
  @input
  private _musicPlayer: MusicPlayer;
  @input
  private _closeButton: RoundButton;
  @input
  private _playButton: RoundButton;

  onAwake() {
    this.createEvent("OnStartEvent").bind(() => {
      print(`[MusicObject] ===== ON START EVENT =====`);
      print(`[MusicObject] Frame exists: ${!!this._frame}`);
      
      // Disable play until audio is available
      this._setPlayEnabled(false);
      this._playButton.onInitialized.add(() => {
        this._playButton.onTriggerUp.add(() => this._onPlayClicked());
      });
      this._closeButton.onInitialized.add(() => {
        this._closeButton.onTriggerUp.add(() => this._onCloseClicked());
      });
      
      // Position frame to face user
      if (!this._frame) {
        print(`[MusicObject] ⚠️ Frame is null, skipping positioning`);
        return;
      }
      
      try {
        let userPos = WorldCameraFinderProvider.getInstance().getWorldPosition();
        const tr = this._frame.getTransform();
        if (!tr) {
          print(`[MusicObject] ⚠️ Frame transform is null`);
          return;
        }
        
        const framePos = tr.getWorldPosition();
        let toUser = userPos.sub(framePos);
        // Project onto XZ plane to get yaw-only direction
        toUser.y = 0;
        if (toUser.length > 0.0001) {
          toUser = toUser.normalize();
          // Compute yaw to face the user on Y axis, preserve existing X and Z
          const currentEuler = tr.getWorldRotation().toEulerAngles();
          const yaw = Math.atan2(toUser.x, toUser.z);
          const newEuler = new vec3(currentEuler.x, yaw, currentEuler.z);
          tr.setWorldRotation(
            quat.fromEulerAngles(newEuler.x, newEuler.y, newEuler.z)
          );
        }
      } catch (e) {
        print(`[MusicObject] ⚠️ Error positioning frame: ${e}`);
      }

      // Animate the frame in from scale 0
      if (this._frame) {
        const tr = this._frame.getTransform();
        const currentScale = tr.getLocalScale();
        this._baseScale =
          currentScale &&
          (currentScale.x !== 0 || currentScale.y !== 0 || currentScale.z !== 0)
            ? currentScale
            : new vec3(1, 1, 1);
        tr.setLocalScale(this._baseScale.uniformScale(0));
        if (this._cancelAnim) {
          this._cancelAnim();
          this._cancelAnim = null;
        }
        const frameRef = this._frame; // Store reference for null check
        this._cancelAnim = animate({
          duration: 0.25,
          easing: "ease-out-back-cubic",
          update: (t: number) => {
            // Check if frame still exists before accessing transform
            try {
              if (frameRef && frameRef.getSceneObject() && frameRef.getSceneObject().enabled) {
                const transform = frameRef.getTransform();
                if (transform) {
                  transform.setLocalScale(this._baseScale.uniformScale(t));
                }
              }
            } catch (e) {
              // Frame or transform may have been destroyed, stop animation
              print(`[MusicObject] ⚠️ Error in entrance animation update: ${e}`);
              if (this._cancelAnim) {
                this._cancelAnim();
                this._cancelAnim = null;
              }
            }
          },
          ended: () => {
            this._cancelAnim = null;
          },
        });
      }
    });
  }

  setDisplayTitle(displayTitle: string) {
    this._snap3DObject.setPrompt(displayTitle);
    this.generateObjectForDisplayTitle(displayTitle);
  }

  setPosition(position: vec3) {
    if (this._frame && this._frame.getSceneObject() && this._frame.getSceneObject().enabled) {
      const tr = this._frame.getTransform();
      if (tr) {
        tr.setWorldPosition(position);
      }
    } else {
      print(`[MusicObject] ⚠️ Cannot set position: frame is null or disabled`);
    }
  }

  setB64Audio(b64Audio: string) {
    print(`[MusicObject] ===== SET AUDIO =====`);
    print(`[MusicObject] Base64 audio length: ${b64Audio.length} characters`);
    
    this._b64Audio = b64Audio;
    print(`[MusicObject] Decoding base64 audio...`);
    this._decodedAudio = Base64.decode(b64Audio);
    print(`[MusicObject] Decoded audio length: ${this._decodedAudio.length} bytes`);
    this._hasAudio = true;
    print(`[MusicObject] ✓ Audio decoded and stored`);
    
    print(`[MusicObject] Disabling spinner...`);
    this._snap3DObject.setSpinnerEnabled(false);
    print(`[MusicObject] Enabling play button...`);
    this._setPlayEnabled(true);
    print(`[MusicObject] ✓ Audio setup completed`);
  }

  closeObject() {
    this._onCloseClicked();
  }

  private _setPlayEnabled(enabled: boolean) {
    if (!this._playButton) {
      return;
    }
    // If RoundButton does not support disabled state, toggle visibility
    this._playButton.getSceneObject().enabled = enabled;
  }

  private _onPlayClicked() {
    print(`[MusicObject] ===== PLAY CLICKED =====`);
    print(`[MusicObject] Has audio: ${this._hasAudio}`);
    print(`[MusicObject] Decoded audio exists: ${!!this._decodedAudio}`);
    print(`[MusicObject] Decoded audio length: ${this._decodedAudio?.length || 0} bytes`);
    print(`[MusicObject] Music player exists: ${!!this._musicPlayer}`);
    
    if (!this._hasAudio || !this._decodedAudio || !this._musicPlayer) {
      print(`[MusicObject] ❌ Cannot play: missing audio or player`);
      return;
    }
    
    print(`[MusicObject] Starting audio playback...`);
    this._musicPlayer.playAudio(this._decodedAudio);
    print(`[MusicObject] ✓ Playback started`);
  }

  private _onCloseClicked() {
    print(`[MusicObject] ===== CLOSE CLICKED =====`);
    print(`[MusicObject] Frame exists: ${!!this._frame}`);
    
    // Animate the frame out, then destroy
    if (this._frame) {
      const tr = this._frame.getTransform();
      const base = this._baseScale || tr.getLocalScale() || new vec3(1, 1, 1);
      if (this._cancelAnim) {
        print(`[MusicObject] Cancelling existing animation...`);
        this._cancelAnim();
        this._cancelAnim = null;
      }
      
      const frameRef = this._frame; // Store reference for null check
      const sceneObjRef = this.sceneObject; // Store reference for destruction
      const baseScale = base; // Store base scale value
      
      print(`[MusicObject] Starting close animation...`);
      this._cancelAnim = animate({
        duration: 0.25,
        easing: "ease-in-back-cubic",
        update: (t: number) => {
          // Check if frame still exists before accessing transform
          try {
            // Check scene object first to ensure it's still valid
            if (!sceneObjRef || !sceneObjRef.enabled) {
              // Scene object is destroyed, cancel animation
              if (this._cancelAnim) {
                this._cancelAnim();
                this._cancelAnim = null;
              }
              return;
            }
            
            // Now check frame
            if (frameRef && frameRef.getSceneObject() && frameRef.getSceneObject().enabled) {
              const transform = frameRef.getTransform();
              if (transform) {
                const k = 1 - t;
                transform.setLocalScale(baseScale.uniformScale(k));
              }
            }
          } catch (e) {
            // Frame or transform may have been destroyed, stop animation
            print(`[MusicObject] ⚠️ Error in close animation update: ${e}`);
            if (this._cancelAnim) {
              this._cancelAnim();
              this._cancelAnim = null;
            }
          }
        },
        ended: () => {
          print(`[MusicObject] Close animation ended`);
          this._cancelAnim = null;
          
          // Clear all component references to prevent cleanup errors
          // Disable Frame component before destroying to prevent null object errors
          if (frameRef && frameRef.getSceneObject() && frameRef.getSceneObject().enabled) {
            try {
              print(`[MusicObject] Disabling Frame component before destruction...`);
              frameRef.enabled = false;
            } catch (e) {
              print(`[MusicObject] ⚠️ Error disabling Frame (may already be disabled): ${e}`);
            }
          }
          
          this._frame = null as any;
          this._snap3DObject = null as any;
          this._musicPlayer = null as any;
          this._closeButton = null as any;
          this._playButton = null as any;
          
          // Use setTimeout with longer delay to ensure all cleanup is complete
          setTimeout(() => {
            try {
              // Double-check scene object is still valid before destroying
              if (sceneObjRef && sceneObjRef.enabled) {
                print(`[MusicObject] Destroying scene object...`);
                // Destroy the scene object
                // Frame cleanup may throw an error, but destruction will still succeed
                try {
                  sceneObjRef.destroy();
                  print(`[MusicObject] ✓ Scene object destroyed`);
                } catch (destroyError) {
                  // Frame cleanup error is expected and harmless - destruction still succeeds
                  print(`[MusicObject] ⚠️ Frame cleanup error (ignored): ${destroyError}`);
                  print(`[MusicObject] ✓ Scene object destroyed (despite cleanup error)`);
                }
              } else {
                print(`[MusicObject] ⚠️ Scene object already destroyed or disabled`);
              }
            } catch (e) {
              // Silently handle - object may already be destroyed
              print(`[MusicObject] ⚠️ Error destroying scene object (may already be destroyed): ${e}`);
            }
          }, 100); // Delay to allow animation cleanup to complete
        },
      });
      return;
    }
    
    print(`[MusicObject] No frame, destroying directly...`);
    if (this.sceneObject && this.sceneObject.enabled) {
      this.sceneObject.destroy();
    }
  }

  private async generateObjectForDisplayTitle(title: string) {
    const systemInstruction: GoogleGenAITypes.Common.Content = {
      role: "system",
      parts: [
        {
          text: "You generate concise prompts for a single tangible 3D object that best symbolizes a short music concept or vibe. Keep under 10 words, cartoony or stylized, clearly iconic, strictly G-rated, no people or faces. Output strictly JSON per schema.",
        },
      ],
    };

    const userContent: GoogleGenAITypes.Common.Content = {
      role: "user",
      parts: [{ text: `Concept title: ${title}` }],
    };

    const req: GoogleGenAITypes.Gemini.Models.GenerateContentRequest = {
      model: "gemini-2.5-flash-lite",
      type: "generateContent",
      body: {
        systemInstruction,
        contents: [userContent],
        generationConfig: {
          responseMimeType: "application/json",
          responseSchema: {
            type: "OBJECT",
            properties: {
              objectPrompt: {
                type: "STRING",
                description:
                  "Short 3D object prompt (≤10 words), tangible, iconic, stylized, G-rated",
              },
            },
            required: ["objectPrompt"],
          },
          temperature: 0.7,
          topP: 0.9,
        },
      },
    };

    let objectPrompt = title;
    try {
      const res = await GoogleGenAI.Gemini.models(req);
      const text =
        res?.candidates?.[0]?.content?.parts
          ?.map((p) => p.text)
          .filter((t) => !!t)
          .join("\n") || "";
      const json = JSON.parse(text);
      if (json && typeof json.objectPrompt === "string") {
        objectPrompt = json.objectPrompt;
      }
    } catch (e) {
      // ignore and fall back to title as prompt
    }

    Snap3D.submitAndGetStatus({
      prompt: objectPrompt,
      format: "glb",
      refine: false,
      use_vertex_color: false,
    })
      .then((submitGetStatusResults) => {
        submitGetStatusResults.event.add(([value, assetOrError]) => {
          if (!this._snap3DObject) {
            return;
          }
          if (value === "image") {
            assetOrError = assetOrError as Snap3DTypes.TextureAssetData;
            this._snap3DObject.setImage(assetOrError.texture);
          } else if (value === "base_mesh") {
            assetOrError = assetOrError as Snap3DTypes.GltfAssetData;
            this._snap3DObject.setModel(assetOrError.gltfAsset, false);
          } else if (value === "refined_mesh") {
            assetOrError = assetOrError as Snap3DTypes.GltfAssetData;
            this._snap3DObject.setModel(assetOrError.gltfAsset, true);
          } else if (value === "failed") {
            assetOrError = assetOrError as Snap3DTypes.ErrorData;
            this._snap3DObject.onFailure(assetOrError.errorMsg);
          }
        });
      })
      .catch((error) => {
        if (this._snap3DObject) {
          this._snap3DObject.onFailure(error);
        }
      });
  }
}
