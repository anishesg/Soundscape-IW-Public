#!/bin/bash

# Setup script for Soundscape Backend

echo "Setting up Soundscape Backend..."

# Check if .env.local exists
if [ ! -f ".env.local" ]; then
    echo "Creating .env.local file..."
    cat > .env.local << EOF
GOOGLE_API_KEY=your_google_api_key_here
OPENAI_API_KEY=your_openai_api_key_here
YOUTUBE_API_KEY=your_youtube_api_key_here
RAPIDAPI_KEY=your_rapidapi_key_here
WEATHER_API_KEY=
EOF
    echo ".env.local created with API keys"
else
    echo ".env.local already exists"
fi

# Install Python dependencies
echo "Installing Python dependencies..."
pip install -r requirements.txt

# Check for ffmpeg
if ! command -v ffmpeg &> /dev/null; then
    echo "Warning: ffmpeg not found. Please install it for MP3 processing:"
    echo "  macOS: brew install ffmpeg"
    echo "  Linux: sudo apt-get install ffmpeg"
    echo "  Windows: Download from https://ffmpeg.org/download.html"
else
    echo "ffmpeg found: $(ffmpeg -version | head -n 1)"
fi

# Create downloads directory
mkdir -p downloads

echo ""
echo "Setup complete!"
echo ""
echo "To start the server:"
echo "  cd backend && python main.py"
echo ""
echo "The server will run on http://localhost:8080"

