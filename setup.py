#!/usr/bin/env python3
"""
Video Peak Detector - Cross-platform Setup Script
Automatically detects OS and sets up the virtual environment
"""

import os
import sys
import subprocess
import platform
from pathlib import Path

def run_command(cmd, description):
    """Run a command and handle errors."""
    print(f"Step: {description}")
    try:
        result = subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True)
        print("[OK] Success")
        return True
    except subprocess.CalledProcessError as e:
        print(f"[FAIL] Failed: {e}")
        if e.stdout:
            print(f"Output: {e.stdout}")
        if e.stderr:
            print(f"Error: {e.stderr}")
        return False

def check_python():
    """Check if Python is available."""
    print("Checking Python installation...")
    try:
        result = subprocess.run([sys.executable, "--version"],
                              capture_output=True, text=True, check=True)
        version = result.stdout.strip()
        print(f"[OK] {version}")
        return True
    except subprocess.CalledProcessError:
        print("[FAIL] Python not found")
        return False

def setup_windows():
    """Setup for Windows."""
    print("\n=== Windows Setup ===")

    # Create virtual environment
    if not run_command("python -m venv venv", "Creating virtual environment"):
        return False

    # Activate and install (Windows batch approach)
    activate_cmd = r"venv\Scripts\activate.bat && python -m pip install --upgrade pip && pip install -r requirements.txt"

    if not run_command(activate_cmd, "Installing dependencies"):
        return False

    # Test installation
    test_cmd = r"venv\Scripts\activate.bat && python test_installation.py"
    if not run_command(test_cmd, "Testing installation"):
        return False

    print("\n[SUCCESS] Setup completed successfully!")
    print("\nTo use the tool:")
    print("  GUI: launch_gui.bat")
    print("  CLI: run.bat \"video_file_or_url\"")
    return True

def setup_unix():
    """Setup for Linux/macOS."""
    print("\n=== Unix Setup (Linux/macOS) ===")

    # Create virtual environment
    python_cmd = "python3" if platform.system() == "Darwin" else "python"
    if not run_command(f"{python_cmd} -m venv venv", "Creating virtual environment"):
        return False

    # Activate and install
    activate_cmd = "source venv/bin/activate && python -m pip install --upgrade pip && pip install -r requirements.txt"

    if not run_command(f"bash -c '{activate_cmd}'", "Installing dependencies"):
        return False

    # Test installation
    test_cmd = "source venv/bin/activate && python test_installation.py"
    if not run_command(f"bash -c '{test_cmd}'", "Testing installation"):
        return False

    print("\n[SUCCESS] Setup completed successfully!")
    print("\nTo use the tool:")
    print("  GUI: python video_peak_detector_gui.py")
    print("  CLI: python video_peak_detector.py \"video_file_or_url\"")
    print("\nTo activate the environment manually:")
    print("  source venv/bin/activate")
    return True

def main():
    """Main setup function."""
    print("Video Peak Detector - Cross-platform Setup")
    print("=" * 50)

    # Check Python
    if not check_python():
        print("\nPlease install Python 3.8+ from https://python.org")
        sys.exit(1)

    # Detect OS and run appropriate setup
    system = platform.system()
    if system == "Windows":
        success = setup_windows()
    elif system in ["Linux", "Darwin"]:
        success = setup_unix()
    else:
        print(f"Unsupported OS: {system}")
        sys.exit(1)

    if success:
        print("\n[SUCCESS] Ready to create TikTok clips!")
    else:
        print("\n[ERROR] Setup failed. Please check the errors above.")
        sys.exit(1)

if __name__ == "__main__":
    main()
