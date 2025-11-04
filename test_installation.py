"""
Test script to verify the Video Peak Detector installation and dependencies.
"""

import sys
import subprocess
import importlib

def test_python_version():
    """Test if Python version is compatible."""
    print("Testing Python version...")
    version = sys.version_info
    if version.major == 3 and version.minor >= 8:
        print(f"[OK] Python {version.major}.{version.minor}.{version.micro} - Compatible")
        return True
    else:
        print(f"[FAIL] Python {version.major}.{version.minor}.{version.micro} - Requires Python 3.8+")
        return False

def test_dependencies():
    """Test if all required dependencies are installed."""
    print("\nTesting dependencies...")
    
    required_packages = [
        'cv2', 'numpy', 'scipy', 'librosa', 'moviepy', 
        'matplotlib', 'sklearn', 'click', 'tqdm', 'yt_dlp', 'faster_whisper'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            if package == 'cv2':
                import cv2
            elif package == 'sklearn':
                import sklearn
            else:
                importlib.import_module(package)
            print(f"[OK] {package}")
        except ImportError:
            print(f"[FAIL] {package} - Missing")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\nMissing packages: {', '.join(missing_packages)}")
        print("Install them with: pip install -r requirements.txt")
        return False
    else:
        print("\n[SUCCESS] All dependencies are installed!")
        return True

def test_ffmpeg():
    """Test if FFmpeg is available."""
    print("\nTesting FFmpeg...")
    try:
        result = subprocess.run(['ffmpeg', '-version'], 
                              capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            print("[OK] FFmpeg is available")
            return True
        else:
            print("[FAIL] FFmpeg not working properly")
            return False
    except (subprocess.TimeoutExpired, FileNotFoundError):
        print("[FAIL] FFmpeg not found")
        print("Please install FFmpeg: https://ffmpeg.org/download.html")
        return False

def test_video_peak_detector():
    """Test if the main module can be imported."""
    print("\nTesting Video Peak Detector module...")
    try:
        from video_peak_detector import VideoPeakDetector
        print("[OK] Video Peak Detector module imported successfully")
        
        # Test basic initialization
        detector = VideoPeakDetector()
        print("[OK] VideoPeakDetector initialized successfully")
        detector.cleanup()
        return True
    except Exception as e:
        print(f"[FAIL] Error importing Video Peak Detector: {e}")
        return False

def main():
    """Run all tests."""
    print("Video Peak Detector - Installation Test")
    print("=" * 50)
    
    tests = [
        test_python_version,
        test_dependencies,
        test_ffmpeg,
        test_video_peak_detector
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
        print()
    
    print("=" * 50)
    print(f"Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("[SUCCESS] All tests passed! The Video Peak Detector is ready to use.")
        print("\nUsage examples:")
        print("  python video_peak_detector.py 'https://youtube.com/watch?v=VIDEO_ID'")
        print("  python video_peak_detector.py 'path/to/video.mp4' --max-clips 5")
    else:
        print("[ERROR] Some tests failed. Please fix the issues above before using the tool.")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())

