"""
Audio conversion utilities
Converts MP3 to PCM16 base64 format (matching Lyria output)
"""
import os
import subprocess
import base64
import tempfile
import logging

logger = logging.getLogger(__name__)


def convert_mp3_to_pcm16_base64(mp3_path: str) -> str:
    """
    Convert MP3 to PCM16 base64 (matching Lyria output format)
    
    Args:
        mp3_path: Path to MP3 file
        
    Returns:
        Base64-encoded PCM16 string (same format as Lyria)
    """
    logger.info(f"[AudioConverter] Converting MP3 to PCM16 base64: {mp3_path}")
    
    if not os.path.exists(mp3_path):
        logger.error(f"[AudioConverter] MP3 file not found: {mp3_path}")
        raise FileNotFoundError(f"MP3 file not found: {mp3_path}")
    
    file_size = os.path.getsize(mp3_path)
    logger.info(f"[AudioConverter] Input file size: {file_size} bytes")
    logger.info(f"[AudioConverter] Converting full audio (no duration limit)")
    
    # Create temporary file for raw PCM16 output
    with tempfile.NamedTemporaryFile(suffix='.raw', delete=False) as tmp_file:
        raw_path = tmp_file.name
    
    try:
        # Use ffmpeg to convert MP3 to PCM16
        # Format: 48kHz, stereo, 16-bit little-endian (s16le)
        # Find ffmpeg in PATH or use FFMPEG_PATH env var
        import shutil
        ffmpeg_path = os.getenv("FFMPEG_PATH")
        if not ffmpeg_path:
            ffmpeg_path = shutil.which("ffmpeg") or "ffmpeg"
        logger.info(f"[AudioConverter] Using ffmpeg at: {ffmpeg_path}")
        logger.info("[AudioConverter] Running ffmpeg conversion (48kHz, stereo, PCM16)...")
        result = subprocess.run([
            ffmpeg_path,
            '-hide_banner',
            '-loglevel', 'error',
            '-i', mp3_path,
            '-f', 's16le',      # 16-bit little-endian PCM
            '-ar', '48000',     # 48kHz sample rate
            '-ac', '2',         # Stereo (2 channels)
            '-y',               # Overwrite output
            raw_path
        ], check=True, capture_output=True, text=True)
        
        logger.info("[AudioConverter] ffmpeg conversion completed")
        
        # Read raw PCM16 data
        with open(raw_path, 'rb') as f:
            pcm16_data = f.read()
        
        logger.info(f"[AudioConverter] PCM16 data size: {len(pcm16_data)} bytes")
        
        # Base64 encode (matching Lyria format)
        logger.info("[AudioConverter] Encoding to base64...")
        audio_base64 = base64.b64encode(pcm16_data).decode('utf-8')
        
        logger.info(f"[AudioConverter] ✓ Base64 encoded, length: {len(audio_base64)} characters")
        
        return audio_base64
        
    except subprocess.CalledProcessError as e:
        logger.error(f"[AudioConverter] ffmpeg error: {e.stderr}")
        raise Exception(f"ffmpeg conversion failed: {e.stderr}")
    finally:
        # Clean up temp file
        if os.path.exists(raw_path):
            os.unlink(raw_path)
            logger.info("[AudioConverter] Temporary file cleaned up")

