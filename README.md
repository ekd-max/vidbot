# Video Peak Detector & TikTok Clip Generator

A powerful Python tool that analyzes videos to find peak moments and automatically creates 30-second clips optimized for TikTok posting. Available in both **command-line** and **modern GUI** versions!

## 📋 Table of Contents

- [✨ Features](#-features)
- [🚀 Quick Start](#-quick-start)
- [📦 Installation](#-installation)
- [🎬 GUI Interface](#-gui-interface)
- [💻 Command-Line Usage](#-command-line-usage)
- [🔧 How It Works](#-how-it-works)
- [⚙️ Configuration](#️-configuration)
- [📁 Project Structure](#-project-structure)
- [🧪 Testing & Examples](#-testing--examples)
- [🚀 Performance Optimizations](#-performance-optimizations)
- [📚 Documentation](#-documentation)
- [🛠️ Troubleshooting](#️-troubleshooting)
- [📄 License](#-license)

## ✨ Features

### **🎬 Dual Interface Options**
- **Modern GUI**: User-friendly graphical interface with drag & drop support
- **Command-Line**: Powerful CLI for automation and scripting

### **📱 TikTok Optimization**
- Automatically creates 9:16 aspect ratio clips (1080x1920)
- Optimized for mobile viewing and social media
- 30-second clip duration (customizable)

### **🎵 Smart Peak Detection**
- **Audio Analysis**: RMS energy, spectral centroid, zero-crossing rate, MFCC features
- **Visual Analysis**: Sharpness (Laplacian variance), contrast, edge density
- **Intelligent Combination**: 70% audio + 30% visual scoring
- **Advanced Signal Processing**: Gaussian smoothing and peak prominence detection

### **🗣️ Transcript-Aware Clips**
- **Whisper Integration**: Faster-Whisper transcription with word-level timestamps
- **Sentence Preservation**: Automatically extends clips to include full sentences (12-45s)
- **Silence Bridging**: Optional VAD padding keeps natural pauses intact
- **Smart Merging**: Dynamically expands or trims segments around peak moments

### **🧠 AI Highlight Ranking**
- **LLM-Style Summaries**: Scores consecutive transcript sentences with sentence-transformer embeddings
- **"Hype" Similarity**: Ranks segments against customizable reference phrases for viral energy
- **Seamless Boundaries**: Uses transcript timestamps directly for language continuity
- **Confidence Boosting**: Merges high-text scores with audio/visual peaks for richer clips

### **📺 Multi-Source Support**
- **YouTube Integration**: Download and process videos directly from YouTube URLs
- **Local Files**: Support for MP4, AVI, MOV, MKV, WMV, FLV, WebM formats
- **Batch Processing**: Create multiple clips from a single video

### **🎛️ Advanced Features**
- **Customizable Settings**: Adjustable peak detection parameters
- **Real-time Progress**: Live updates and progress tracking
- **Drag & Drop**: Simply drag video files into the GUI interface
- **Error Handling**: Comprehensive error reporting and recovery
- **Settings Persistence**: Save and load custom configurations

## 🚀 Quick Start

### **Option 1: GUI Version (Recommended for Beginners)**
1. **Double-click** `launch_gui.bat` to start the GUI
2. **Drag & drop** a video file or paste a YouTube URL
3. Click **"🚀 Process Video"**
4. Get your TikTok-ready clips! ✨

### **Option 2: Command-Line Version (For Advanced Users)**
```bash
# Process a YouTube video
python video_peak_detector.py "https://www.youtube.com/watch?v=VIDEO_ID"

# Process a local video file
python video_peak_detector.py "path/to/your/video.mp4"

# Create up to 10 clips
python video_peak_detector.py "https://youtube.com/watch?v=VIDEO_ID" --max-clips 10
```

### **Option 3: Automated Setup (Cross-platform)**
1. **Run** `python setup.py` to install everything automatically
2. **Double-click** `launch_gui.bat` (Windows) or run `python video_peak_detector_gui.py` (Linux/Mac)

## 📦 Installation

### **Prerequisites**
- Python 3.8 or higher
- FFmpeg (for video processing)
- Internet connection (for YouTube downloads)

### **Manual Installation**
```bash
# Clone or download the project
cd Video-Peak-Detector

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate.bat
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Test installation
python test_installation.py
```

### **Automated Installation (Cross-platform)**
```bash
# Run the automated setup script (works on Windows, Linux, macOS)
python setup.py

# Windows: Launch the GUI
launch_gui.bat

# Linux/Mac: Launch the GUI
python video_peak_detector_gui.py
```

## 🎬 GUI Interface

The modern GUI makes video processing incredibly easy with these sections:

### **📁 Video Input Section**
- **Drag & Drop**: Simply drag video files from your file explorer
- **Browse Button**: Click to select video files from your computer
- **Paste URL**: Paste YouTube URLs from your clipboard
- **Supported Formats**: MP4, AVI, MOV, MKV, WMV, FLV, WebM

### **⚙️ Settings Section**
- **Maximum Clips**: Choose how many clips to create (1-20)
- **Output Directory**: Where to save your TikTok clips
- **Advanced Settings**: Fine-tune peak detection parameters and transcript alignment (enable/disable, sentence duration bounds)

### **🚀 Control Buttons**
- **Process Video**: Start creating clips
- **Stop**: Cancel processing if needed
- **Clear**: Reset all fields
- **Open Output**: Open the output folder

### **📊 Progress Section**
- **Progress Bar**: Visual progress indicator
- **Status Updates**: Real-time processing updates

### **📋 Output Log**
- **Colored Messages**: 
  - 🟢 **Green**: Success messages
  - 🔴 **Red**: Error messages
  - 🔵 **Blue**: Information
  - 🟡 **Yellow**: Warnings

## 💻 Command-Line Usage

### **Basic Usage**
```bash
# Process a YouTube video
python video_peak_detector.py "https://www.youtube.com/watch?v=VIDEO_ID"

# Process a local video file
python video_peak_detector.py "path/to/video.mp4"

# Specify maximum number of clips
python video_peak_detector.py "video.mp4" --max-clips 5

# Specify output directory
python video_peak_detector.py "video.mp4" --output-dir "my_clips"
```

### **Command-Line Options**
- `--max-clips, -n`: Maximum number of clips to create (default: 5)
- `--output-dir, -o`: Output directory for clips (default: "output_clips")

### **Programmatic Usage**
```python
from video_peak_detector import VideoPeakDetector

# Initialize detector
detector = VideoPeakDetector(output_dir="my_clips")

# Process video
clips = detector.process_video("video.mp4", max_clips=3)

# Clean up
detector.cleanup()
```

## 🔧 How It Works

### **1. Video Analysis**
The tool performs comprehensive analysis of both audio and visual features:

#### **Audio Features:**
- **RMS Energy**: Measures loudness and intensity
- **Spectral Centroid**: Indicates brightness of sound
- **Zero-Crossing Rate**: Measures audio activity
- **MFCC Features**: Mel-frequency cepstral coefficients for audio characteristics

#### **Visual Features:**
- **Laplacian Variance**: Measures sharpness and visual activity
- **Contrast**: Analyzes visual contrast changes
- **Edge Density**: Detects visual complexity and movement

### **2. Peak Detection Algorithm**
1. **Feature Combination**: Combines audio (70%) and visual (30%) scores
2. **Signal Smoothing**: Applies Gaussian filtering to reduce noise
3. **Peak Finding**: Uses scipy's find_peaks with adaptive thresholds
4. **Filtering**: Removes peaks that are too close together or too weak

### **3. Transcript Summarization Layer**
1. **Sentence Embeddings**: Encodes each transcript segment with a sentence-transformer model
2. **Hype Similarity**: Compares embeddings to customizable "hype" reference phrases via cosine similarity
3. **Window Expansion**: Grows consecutive sentences to meet duration bounds without breaking language flow
4. **Score Fusion**: Blends summarization confidence with peak scores to prioritize vibrant moments

### **4. Clip Creation Process**
1. **Sentence Alignment**: Faster-Whisper transcript used to snap start/end to sentence boundaries
2. **Adaptive Duration**: Merges transcript segments to stay between 12s and 45s while keeping peaks centered
3. **TikTok Optimization**: Resizes to 9:16 aspect ratio (1080x1920)
4. **Video Encoding**: Uses FFmpeg with optimized settings for speed
5. **Quality Control**: Fallback clips guarantee output even on low-variance videos

## ⚙️ Configuration

### **Configuration File (`config.json`)**
```json
{
  "peak_detection": {
    "audio_weight": 0.7,
    "visual_weight": 0.3,
    "min_peak_height_percentile": 50,
    "min_peak_distance_ratio": 0.05,
    "peak_prominence_std_multiplier": 0.2,
    "smoothing_sigma": 2.0
  },
  "video_processing": {
    "max_resolution": 720,
    "sample_rate": 30,
    "target_fps": 30
  },
  "clip_creation": {
    "clip_duration": 30,
    "tiktok_width": 1080,
    "tiktok_height": 1920,
    "video_codec": "libx264",
    "audio_codec": "aac",
    "duration_tolerance": 5.0,
    "start_padding_seconds": 0.5,
    "end_padding_seconds": 1.0
  },
  "output": {
    "default_max_clips": 5,
    "default_output_dir": "output_clips",
    "filename_template": "clip_{index}_{start_time}s_to_{end_time}s.mp4"
  },
  "transcription": {
    "enabled": true,
    "model_size": "base",
    "device": "auto",
    "compute_type": "int8",
    "beam_size": 1,
    "temperature": 0.0,
    "vad_filter": true,
    "vad_threshold": 0.5,
    "vad_min_silence_ms": 500,
    "vad_speech_pad_ms": 250,
    "min_clip_duration": 12.0,
    "max_clip_duration": 45.0,
    "max_merge_gap": 1.0
  },
  "summarization": {
    "enabled": true,
    "model_name": "sentence-transformers/all-MiniLM-L6-v2",
    "reference_phrases": [
      "unbelievable moment",
      "incredible play",
      "huge win",
      "best part",
      "this is insane"
    ],
    "top_k": 3,
    "min_clip_duration": null,
    "max_clip_duration": null,
    "max_merge_gap": 1.2,
    "score_boost": 0.15
  }
}
```

- `transcription.enabled`: set to `false` to skip Whisper alignment (clips fall back to peak windows)
- `min_clip_duration` / `max_clip_duration`: enforce natural-sounding clip lengths
- `max_merge_gap`: how much silence to bridge (in seconds) when combining adjacent sentences
- `summarization.reference_phrases`: customize the target "hype" language the embedder searches for
- `summarization.score_boost`: optional confidence bump to ensure text-ranked clips surface in results
- `clip_creation.duration_tolerance`: allowable +/- window (seconds) around the target clip length
- `clip_creation.start_padding_seconds` / `clip_creation.end_padding_seconds`: add soft lead-in/out buffers to avoid abrupt cuts
- If `summarization.min_clip_duration` / `max_clip_duration` are omitted (`null`), the pipeline automatically uses the clip duration preference and tolerance

#### Clip Length Tips

- Set `clip_creation.clip_duration` to your desired length (e.g., `20` for ~20-second clips)
- Tighten `clip_creation.duration_tolerance` (e.g., `3`) to keep clips close to the target while allowing sentence-aligned padding
- Use `end_padding_seconds` (default `1.0`) to soften clip endings without overshooting the target length

### **GUI Settings (`gui_settings.json`)**
The GUI automatically saves user preferences including:
- Audio/Visual weight ratios
- Peak detection sensitivity
- Output resolution settings
- Clip duration preferences

## 📁 Project Structure

```
Project/
├── 📁 Core Application
│   ├── video_peak_detector.py      # Main command-line application
│   ├── video_peak_detector_gui.py  # GUI application
│   ├── config.json                 # Configuration file
│   └── gui_settings.json           # GUI preferences
│
├── 📁 Setup & Installation
│   ├── setup.py                    # Cross-platform automated setup
│   ├── activate_env.bat            # Windows environment activation
│   ├── activate_env.sh             # Linux/Mac environment activation
│   └── requirements.txt            # Python dependencies
│
├── 📁 Quick Launch Scripts
│   ├── launch_gui.bat              # Windows GUI launcher
│   └── run.bat                     # Windows CLI launcher with FFmpeg
│
├── 📁 Testing & Verification
│   └── test_installation.py        # Installation verification
│
├── 📁 Documentation
│   └── README.md                   # Complete user guide
│
├── 📁 Output
│   ├── output_clips/               # Generated TikTok clips
│   └── test_output/                # Example output clips
│
└── 📁 Virtual Environment
    └── venv/                       # Python virtual environment
```

## 🧪 Testing & Verification

### **Installation Testing**
```bash
# Verify installation and dependencies
python test_installation.py
```

### **Test Files**
- `test_installation.py`: Verifies Python version, dependencies, FFmpeg, and module imports

## 🚀 Performance Optimizations

### **Speed Improvements (3-4x faster overall)**
- **Video Encoding**: Ultrafast preset, higher CRF (28), multi-threading
- **Visual Analysis**: Reduced sampling (every 60th frame), smaller frame processing
- **Audio Analysis**: Larger hop length, fewer MFCC coefficients
- **Peak Detection**: More lenient parameters, optimized algorithms

### **Quality vs Speed Trade-offs**
- **Maintained**: Peak detection accuracy, TikTok optimization, core functionality
- **Optimized**: Processing speed, memory usage, encoding time
- **Minor Reductions**: Video quality (CRF 28), output FPS (24fps)

### **Expected Performance**
- **1-minute video**: ~30 seconds processing time
- **10-minute video**: ~2-3 minutes processing time
- **1-hour video**: ~5-10 minutes processing time

## 📚 Documentation

The complete user guide is available in this README.md file, including:
- Installation and setup instructions
- GUI usage guide
- Command-line usage
- Performance optimization details
- Troubleshooting guide

### **API Documentation**
The main `VideoPeakDetector` class provides these methods:
- `process_video(video_input, max_clips)`: Main processing method
- `extract_audio_features(video_path)`: Audio analysis
- `extract_visual_features(video_path)`: Visual analysis
- `detect_peaks(audio_features, visual_features)`: Peak detection
- `create_clip(video_path, start_time, end_time, output_path)`: Clip creation
- `cleanup()`: Clean up temporary files

## 🛠️ Troubleshooting

### **Common Issues**

#### **1. "Please run this from within the virtual environment"**
**Solution**: 
```bash
# Windows
venv\Scripts\activate.bat
python video_peak_detector_gui.py

# Linux/Mac
source venv/bin/activate
python video_peak_detector_gui.py
```

#### **2. "FFmpeg not found"**
**Solution**: 
- **Windows**: Download from https://ffmpeg.org/download.html
- **Linux**: `sudo apt install ffmpeg` (Ubuntu/Debian)
- **Mac**: `brew install ffmpeg`
- **Alternative**: Use `run_with_ffmpeg.bat` on Windows

#### **3. "No clips were created"**
**Possible Causes**:
- Video is too short or has no clear peak moments
- Try adjusting "Min Peak Height" in Advanced Settings
- Use videos with clear audio and visual changes

#### **4. "Error downloading video"**
**Solutions**:
- Check internet connection
- Verify YouTube URL is correct and publicly available
- Try a different video

#### **5. "Memory issues"**
**Solutions**:
- Process shorter videos (under 30 minutes)
- Reduce max-clips to 3-5
- Close other applications to free up RAM

### **Performance Tips**

#### **For Faster Processing:**
- Use videos under 30 minutes
- Lower the "Max Resolution" setting to 480p
- Reduce "Maximum Clips" to 3-5
- Use SSD storage for faster file I/O

#### **For Better Results:**
- Use videos with clear audio and visual changes
- Avoid very dark or very quiet videos
- Try different "Min Peak Height" values (50%-95%)
- Use high-quality source videos

### **System Requirements**
- **OS**: Windows 10/11, Linux, macOS
- **Python**: 3.8 or higher
- **RAM**: 4GB+ recommended
- **Storage**: 2GB+ free disk space
- **FFmpeg**: Latest version recommended

## 📄 License

**MIT License** - Feel free to use and modify for your projects!

---

## 🎉 Getting Started

1. **Quick Start**: Run `python setup.py` to set up, then `launch_gui.bat` (Windows) or `python video_peak_detector_gui.py`
2. **Command Line**: Run `python video_peak_detector.py "YOUTUBE_URL_OR_FILE_PATH"`
3. **Windows CLI**: Use `run.bat "YOUTUBE_URL_OR_FILE_PATH"` for FFmpeg support
4. **Documentation**: Everything you need is in this README.md

**Happy clip creating! 🎬✨**
