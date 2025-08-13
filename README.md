# Video Editor Pro - Enhanced Edition

A powerful, AI-powered video editor for creating short-form vertical videos with automated captions and professional styling.

## Features

### 🤖 AI-Powered Script Generation
- Generate engaging video scripts using OpenAI's GPT models
- Customizable script styles (conversational, educational, entertaining, etc.)
- Automatic length optimization for 30-60 second videos
- Real-time word count and duration estimation

### 🎙️ Advanced Voice Synthesis
- High-quality text-to-speech using Deepgram's neural voices
- Multiple voice options (male/female, various personalities)
- Automatic word-level timing extraction for perfect caption sync

### 📝 Professional Caption Styling
- Multiple text styles: Bold, Outline, Shadow, Glow
- Real-time caption preview
- Customizable positioning, colors, and animations
- Safe margin handling for all screen sizes
- Random color mode for dynamic captions

### 🎬 Intelligent Video Processing
- Automatic 9:16 aspect ratio cropping for vertical videos
- Hardware-accelerated encoding (GPU support)
- Cross-platform optimization (Windows, macOS, Linux)
- Multiple quality presets

### 💾 Comprehensive Settings Management
- Persistent settings with auto-save
- Import/export configuration files
- API key management with visibility toggles
- Customizable output preferences

## Installation

### Prerequisites
- Python 3.8 or higher
- FFmpeg (for video processing)

### Install FFmpeg

**Windows:**
```bash
# Using chocolatey
choco install ffmpeg

# Or download from https://ffmpeg.org/download.html
```

**macOS:**
```bash
# Using Homebrew
brew install ffmpeg
```

**Linux:**
```bash
# Ubuntu/Debian
sudo apt update
sudo apt install ffmpeg

# CentOS/RHEL
sudo yum install ffmpeg
```

### Install Video Editor Pro

1. **Clone the repository:**
```bash
git clone <repository-url>
cd video-editor-pro
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Run the application:**
```bash
python main.py
```

## Project Structure

```
video_editor_pro/
├── main.py                    # Application entry point
├── config/
│   ├── __init__.py
│   ├── settings.py           # Settings management
│   └── constants.py          # Application constants
├── core/
│   ├── __init__.py
│   ├── video_processor.py    # Video processing logic
│   ├── text_renderer.py     # Text rendering and effects
│   ├── ai_services.py       # AI API integrations
│   └── utils.py             # Utility functions
├── ui/
│   ├── __init__.py
│   ├── main_window.py       # Main application window
│   ├── tabs/
│   │   ├── __init__.py
│   │   ├── editor_tab.py    # Main editor interface
│   │   ├── settings_tab.py  # Settings configuration
│   │   └── advanced_tab.py  # Advanced options
│   ├── widgets/
│   │   ├── __init__.py
│   │   ├── preview_widget.py # Caption preview
│   │   ├── script_editor.py  # Script editing widget
│   │   └── style_controls.py # Caption styling controls
│   └── styles.py            # UI styling and themes
├── workers/
│   ├── __init__.py
│   ├── script_worker.py     # AI script generation worker
│   └── video_worker.py      # Video processing worker
├── assets/
│   ├── fonts/               # Font files
│   ├── icons/               # Application icons
│   └── themes/              # UI theme files
├── requirements.txt         # Python dependencies
└── README.md               # This file
```

## Quick Start Guide

### 1. Setup API Keys

Before using the application, you'll need API keys from:

- **OpenAI** (for script generation): Get your key at [platform.openai.com](https://platform.openai.com)
- **Deepgram** (for voice synthesis): Get your key at [console.deepgram.com](https://console.deepgram.com)

### 2. Configure the Application

1. Launch the application: `python main.py`
2. Go to the **Settings** tab
3. Enter your API keys
4. Select your preferred voice model and AI model
5. Choose an output folder for your videos

### 3. Create Your First Video

1. Switch to the **Editor** tab
2. Click "Select Video File" and choose your source video
3. Enter a prompt for AI script generation (e.g., "Create an engaging video about space exploration")
4. Click "Generate Script with AI"
5. Customize caption styling in the preview panel
6. Click "Generate Video" to create your final video

## Configuration Options

### Caption Styling
- **Position**: Vertical placement (10-90% from top)
- **Font Size**: 24-200px
- **Text Case**: Default, UPPERCASE, lowercase, Title Case
- **Style Effects**: Bold, Outline, Shadow, Glow
- **Colors**: Custom colors or random color mode
- **Animations**: None, Fade In, Slide Up, Scale In, Bounce

### Video Settings
- **GPU Acceleration**: Automatic hardware encoding detection
- **Quality Presets**: Ultra Fast to High Quality
- **Output Resolution**: 1080x1920 (Full HD), 720x1280 (HD), 540x960 (SD)
- **Frame Rate**: 24-60 fps

### Advanced Options
- **Caption Grouping**: By word, phrase, or sentence
- **Max Caption Duration**: 0.5-5.0 seconds
- **SRT Export**: Automatic subtitle file generation
- **Encoding Presets**: Platform-optimized encoding

## Supported Formats

### Input Video Formats
- MP4, MOV, AVI, MKV, WMV, FLV
- Any format supported by FFmpeg

### Output Formats
- MP4 (H.264/H.265)
- SRT subtitle files
- Multiple resolution options

## Hardware Acceleration

The application automatically detects and uses hardware acceleration when available:

- **Windows**: NVIDIA NVENC
- **macOS**: VideoToolbox
- **Linux**: NVIDIA NVENC, VAAPI

Fallback to software encoding if hardware acceleration is unavailable.

## Voice Models (Deepgram)

Available voice options:
- **Asteria**: Female, Energetic
- **Athena**: Female, Storytelling
- **Hera**: Female, Professional
- **Luna**: Female, Friendly
- **Orion**: Male, Approachable
- **Apollo**: Male, Casual
- **Odysseus**: Male, Professional
- **Zeus**: Male, Authoritative

## AI Models (OpenAI)

Supported models for script generation:
- **GPT-4o Mini**: Fast and efficient (recommended)
- **GPT-4o**: High quality, slower
- **GPT-3.5 Turbo**: Fastest option

## Troubleshooting

### Common Issues

**FFmpeg not found:**
```bash
# Check if FFmpeg is installed
ffmpeg -version

# Add FFmpeg to your PATH or reinstall
```

**API Key errors:**
- Verify your API keys are correct
- Check your account has sufficient credits
- Test API connections in Settings tab

**Video processing fails:**
- Ensure input video is not corrupted
- Check available disk space
- Try software encoding if hardware acceleration fails

**Caption preview not working:**
- Check font availability on your system
- Restart the application
- Try different caption styles

### Performance Optimization

**For faster processing:**
- Enable GPU acceleration
- Use "Fast Encoding" preset
- Choose lower resolution for testing
- Close other applications during processing

**For better quality:**
- Disable "Fast Encoding"
- Use "High Quality" preset
- Select appropriate resolution for your needs
- Ensure sufficient RAM and CPU resources

## Development

### Setting up Development Environment

1. **Clone the repository:**
```bash
git clone <repository-url>
cd video-editor-pro
```

2. **Create virtual environment:**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install development dependencies:**
```bash
pip install -r requirements.txt
```

4. **Run in development mode:**
```bash
python main.py
```

### Code Structure

The application follows a modular architecture:

- **Core modules**: Business logic and processing
- **UI modules**: User interface components
- **Workers**: Background thread processing
- **Config**: Settings and constants management

### Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License. See the LICENSE file for details.

## Support

For support and questions:
- Check the troubleshooting section above
- Review the issues on GitHub
- Create a new issue with detailed information about your problem

## Acknowledgments

- OpenAI for GPT models
- Deepgram for neural voice synthesis
- MoviePy for video processing
- PyQt6 for the user interface
- The open-source community for various dependencies

---

**Video Editor Pro** - Create professional short-form videos with AI-powered captions and styling.