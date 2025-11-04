"""
Video Peak Moment Detector and TikTok Clip Generator

This tool analyzes videos to find peak moments and creates 30-second clips
optimized for TikTok posting.
"""

import os
import cv2
import numpy as np
import librosa
import yt_dlp
try:
    from moviepy.editor import VideoFileClip, CompositeVideoClip
except ImportError:
    try:
        from moviepy.video.io.VideoFileClip import VideoFileClip
        from moviepy.video.compositing.CompositeVideoClip import CompositeVideoClip
    except ImportError:
        # MoviePy 2.x structure
        from moviepy.VideoFileClip import VideoFileClip
        from moviepy.CompositeVideoClip import CompositeVideoClip
from scipy.signal import find_peaks
from sklearn.preprocessing import MinMaxScaler
import click
import json
from pathlib import Path
from typing import List, Tuple, Dict
import tempfile
import shutil


class VideoPeakDetector:
    """Main class for detecting peak moments in videos and creating clips."""

    def __init__(self, output_dir: str = "output_clips"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        self.temp_dir = Path(tempfile.mkdtemp())

        # Load configuration
        self.config = self.load_config()

    def load_config(self) -> Dict:
        """Load configuration from config.json."""
        config_path = Path(__file__).parent / "config.json"
        try:
            with open(config_path, 'r') as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            print("Warning: Could not load config.json, using defaults")
            return {
                "peak_detection": {
                    "audio_weight": 0.7,
                    "visual_weight": 0.3,
                    "min_peak_height_percentile": 50,  # More lenient default
                    "min_peak_distance_ratio": 0.05,
                    "peak_prominence_std_multiplier": 0.2,  # More lenient default
                    "smoothing_sigma": 2.0
                }
            }

    def download_youtube_video(self, url: str) -> str:
        """Download YouTube video and return local file path."""
        # Try multiple format options in order of preference
        format_options = [
            'best[height<=720][ext=mp4]',  # Best MP4 at 720p or lower
            'best[height<=720]',           # Best quality at 720p or lower
            'best[ext=mp4]',               # Best MP4 regardless of resolution
            'best',                        # Best available format
        ]

        last_error = None
        for fmt in format_options:
            try:
                ydl_opts = {
                    'format': fmt,
                    'outtmpl': str(self.temp_dir / '%(title)s.%(ext)s'),
                    'noplaylist': True,
                    'quiet': False,
                    # Force Android player client to avoid SABR-only streams (see yt-dlp#12482)
                    'extractor_args': {
                        'youtube': {
                            'player_client': ['android'],
                        }
                    },
                }

                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    print(f"Trying format: {fmt}")
                    info = ydl.extract_info(url, download=True)
                    filename = ydl.prepare_filename(info)
                    print(f"Successfully downloaded: {filename}")
                    return filename
            except Exception as e:
                last_error = e
                print(f"Format {fmt} failed: {e}")
                continue

        # If all formats failed, raise the last error
        raise Exception(f"Failed to download video with any format. Last error: {last_error}")
    
    def extract_audio_features(self, video_path: str) -> np.ndarray:
        """Extract audio features for peak detection."""
        try:
            # Load audio using librosa with error handling
            try:
                y, sr = librosa.load(video_path, sr=22050)
            except Exception as audio_error:
                print(f"Librosa audio loading failed: {audio_error}")
                # Try alternative method using moviepy
                try:
                    video = VideoFileClip(video_path)
                    audio = video.audio
                    if audio is not None:
                        # Extract audio to temporary file
                        import tempfile
                        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_audio:
                            try:
                                # Try with verbose parameter
                                audio.write_audiofile(temp_audio.name, verbose=False, logger=None)
                            except TypeError:
                                # Fallback without verbose parameter
                                audio.write_audiofile(temp_audio.name, logger=None)
                            y, sr = librosa.load(temp_audio.name, sr=22050)
                            os.unlink(temp_audio.name)
                        # Clean up
                        audio.close()
                        video.close()
                    else:
                        print("No audio track found in video")
                        video.close()
                        return np.array([])
                except Exception as moviepy_error:
                    print(f"MoviePy audio extraction failed: {moviepy_error}")
                    return np.array([])
            
            # Extract simplified audio features for speed
            features = []
            
            # RMS energy (loudness) - most important feature
            rms = librosa.feature.rms(y=y, frame_length=2048, hop_length=512)[0]
            features.append(rms)
            
            # Spectral centroid (brightness) - simplified
            spectral_centroids = librosa.feature.spectral_centroid(y=y, sr=sr, hop_length=512)[0]
            features.append(spectral_centroids)
            
            # Zero crossing rate (activity) - simplified
            zcr = librosa.feature.zero_crossing_rate(y, frame_length=2048, hop_length=512)[0]
            features.append(zcr)
            
            # Only first 3 MFCC coefficients for speed
            mfccs = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=3, hop_length=512)
            for i in range(3):
                features.append(mfccs[i])
            
            # Combine all features
            combined_features = np.vstack(features)
            
            # Normalize features
            scaler = MinMaxScaler()
            normalized_features = scaler.fit_transform(combined_features.T)
            
            # Create a single score by taking the mean of normalized features
            audio_score = np.mean(normalized_features, axis=1)
            
            return audio_score
            
        except Exception as e:
            print(f"Error extracting audio features: {e}")
            return np.array([])
    
    def extract_visual_features(self, video_path: str) -> np.ndarray:
        """Extract visual features for peak detection."""
        try:
            cap = cv2.VideoCapture(video_path)
            fps = cap.get(cv2.CAP_PROP_FPS)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            # Sample every 60th frame for faster processing (was 30)
            sample_rate = 60
            visual_scores = []
            
            frame_idx = 0
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                if frame_idx % sample_rate == 0:
                    # Resize frame for faster processing
                    small_frame = cv2.resize(frame, (320, 240))
                    # Convert to grayscale
                    gray = cv2.cvtColor(small_frame, cv2.COLOR_BGR2GRAY)
                    
                    # Calculate visual activity metrics (simplified for speed)
                    # 1. Laplacian variance (sharpness/activity) - use smaller kernel
                    laplacian_var = cv2.Laplacian(gray, cv2.CV_64F, ksize=3).var()
                    
                    # 2. Simple contrast measure (faster than histogram)
                    contrast = np.std(gray)
                    
                    # 3. Edge density (simplified)
                    edges = cv2.Canny(gray, 50, 150)
                    edge_density = np.sum(edges > 0) / (gray.shape[0] * gray.shape[1])
                    
                    # Combine visual metrics
                    visual_score = (laplacian_var * 0.5 + contrast * 0.3 + edge_density * 0.2)
                    visual_scores.append(visual_score)
                
                frame_idx += 1
            
            cap.release()
            
            # Interpolate to match audio length
            if visual_scores:
                visual_scores = np.array(visual_scores)
                # Resample to match audio features length
                target_length = len(visual_scores) * 10  # Approximate scaling
                visual_scores = np.interp(
                    np.linspace(0, len(visual_scores)-1, target_length),
                    np.arange(len(visual_scores)),
                    visual_scores
                )
                return visual_scores
            else:
                return np.array([])
                
        except Exception as e:
            print(f"Error extracting visual features: {e}")
            return np.array([])
    
    def detect_peaks(self, audio_features: np.ndarray, visual_features: np.ndarray, video_duration: float = None) -> List[Tuple[float, float]]:
        """Detect peak moments in the video."""
        if len(audio_features) == 0 and len(visual_features) == 0:
            print("No audio or visual features available for peak detection")
            return []

        # Combine audio and visual features
        if len(audio_features) > 0 and len(visual_features) > 0:
            # Normalize both to same length
            min_len = min(len(audio_features), len(visual_features))
            audio_norm = audio_features[:min_len]
            visual_norm = visual_features[:min_len]

            # Use config weights
            audio_weight = self.config["peak_detection"]["audio_weight"]
            visual_weight = self.config["peak_detection"]["visual_weight"]
            combined_score = audio_norm * audio_weight + visual_norm * visual_weight
            print(f"Combined {len(audio_norm)} audio and {len(visual_norm)} visual features (weights: {audio_weight}/{visual_weight})")
        elif len(audio_features) > 0:
            combined_score = audio_features
            print(f"Using {len(audio_features)} audio features only")
        else:
            combined_score = visual_features
            print(f"Using {len(visual_features)} visual features only")

        # Smooth the signal
        from scipy.ndimage import gaussian_filter1d
        sigma = self.config["peak_detection"]["smoothing_sigma"]
        smoothed_score = gaussian_filter1d(combined_score, sigma=sigma)

        # Use config parameters with fallback for short videos
        height_percentile = self.config["peak_detection"]["min_peak_height_percentile"]

        # For very short videos or simple content, be more lenient
        if len(smoothed_score) < 50 or video_duration and video_duration < 60:
            height_percentile = max(30, height_percentile - 20)  # More lenient for short videos
            print(f"Using more lenient threshold ({height_percentile}th percentile) for short/simple video")

        height_threshold = np.percentile(smoothed_score, height_percentile)
        distance_ratio = self.config["peak_detection"]["min_peak_distance_ratio"]
        distance_threshold = max(1, int(len(smoothed_score) * distance_ratio))
        prominence_multiplier = self.config["peak_detection"]["peak_prominence_std_multiplier"]
        prominence_threshold = np.std(smoothed_score) * prominence_multiplier

        print(f"Peak detection parameters:")
        print(f"  - Signal length: {len(smoothed_score)}")
        print(f"  - Height threshold: {height_threshold:.3f} ({height_percentile}th percentile)")
        print(f"  - Distance threshold: {distance_threshold}")
        print(f"  - Prominence threshold: {prominence_threshold:.3f}")
        print(f"  - Score range: [{smoothed_score.min():.3f}, {smoothed_score.max():.3f}]")

        peaks, properties = find_peaks(
            smoothed_score,
            height=height_threshold,
            distance=distance_threshold,
            prominence=prominence_threshold
        )

        print(f"Found {len(peaks)} peaks")

        # Convert peak indices to time stamps
        if video_duration is None:
            # Estimate duration from feature length (rough approximation)
            video_duration = len(combined_score) * 0.1  # Assume 0.1 seconds per feature point
            print(f"Estimated video duration: {video_duration:.1f}s")

        peak_timestamps = []

        for peak_idx in peaks:
            # Convert to actual time in seconds
            time_seconds = (peak_idx / len(combined_score)) * video_duration

            # Ensure peak time is within video duration
            if time_seconds >= video_duration:
                continue

            # Create 30-second window around peak (or shorter for short videos)
            window_size = min(15, video_duration / 4)  # Adaptive window size
            start_time = max(0, time_seconds - window_size)
            end_time = min(video_duration, time_seconds + window_size)

            # Ensure we have at least 10 seconds of content (or 50% of video for short videos)
            min_duration = min(10, video_duration * 0.5)
            if end_time - start_time >= min_duration:
                peak_timestamps.append((start_time, end_time))
                print(f"  Peak at {time_seconds:.1f}s -> clip {start_time:.1f}s to {end_time:.1f}s")

        if len(peaks) == 0:
            print("No peaks detected. Possible reasons:")
            print("  - Video is too short or simple")
            print("  - Low audio/visual variation")
            print("  - Try adjusting peak detection parameters in config.json")
            print("  - For short videos, try creating clips manually")
            print("Creating fallback clips for short/simple videos...")

            # For videos with no peaks detected, create clips from the video
            # This ensures we still generate output for simple content
            fallback_timestamps = self.create_fallback_clips(video_duration)
            peak_timestamps.extend(fallback_timestamps)

        return peak_timestamps

    def create_fallback_clips(self, video_duration: float) -> List[Tuple[float, float]]:
        """Create fallback clips when no peaks are detected."""
        if not video_duration or video_duration <= 0:
            return []

        clip_duration = self.config["clip_creation"]["clip_duration"]
        fallback_clips = []

        if video_duration <= clip_duration:
            # Video is shorter than clip duration, use whole video
            fallback_clips.append((0, video_duration))
            print(f"  Fallback: Using whole video (0s to {video_duration:.1f}s)")
        else:
            # Create clips from different parts of the video
            num_clips = min(3, max(1, int(video_duration / clip_duration)))  # Up to 3 clips

            for i in range(num_clips):
                if num_clips == 1:
                    # Single clip from the middle
                    start_time = max(0, (video_duration - clip_duration) / 2)
                else:
                    # Multiple clips evenly distributed
                    start_time = i * (video_duration - clip_duration) / (num_clips - 1)

                end_time = min(video_duration, start_time + clip_duration)

                if end_time - start_time >= 10:  # Minimum 10 seconds
                    fallback_clips.append((start_time, end_time))
                    print(f"  Fallback clip {i+1}: {start_time:.1f}s to {end_time:.1f}s")

        return fallback_clips
    
    def create_clip(self, video_path: str, start_time: float, end_time: float, output_path: str) -> bool:
        """Create a 30-second clip from the video."""
        try:
            video = VideoFileClip(video_path)
            
            # Ensure we don't exceed video duration
            start_time = max(0, start_time)
            end_time = min(video.duration, end_time)
            
            # Create the clip - handle different MoviePy versions
            try:
                # Try the new method first (MoviePy 2.x)
                clip = video.subclipped(start_time, end_time)
            except AttributeError:
                try:
                    # Try the old method (MoviePy 1.x)
                    clip = video.subclip(start_time, end_time)
                except AttributeError:
                    # Fallback: create clip manually using cutout
                    clip = video.cutout(start_time, end_time)
            
            # Resize for TikTok (9:16 aspect ratio, 1080x1920) - optimize for speed
            try:
                # Try new method first
                clip = clip.resized(height=1920)
            except AttributeError:
                # Fallback to old method
                clip = clip.resize(height=1920)
            
            # Center the video horizontally
            try:
                # Try new method first
                clip = clip.resized(width=1080)
            except AttributeError:
                # Fallback to old method
                clip = clip.resize(width=1080)
            
            # Write the clip with optimized settings for speed
            try:
                clip.write_videofile(
                    output_path,
                    codec='libx264',
                    audio_codec='aac',
                    temp_audiofile='temp-audio.m4a',
                    remove_temp=True,
                    verbose=False,
                    logger=None,
                    # Speed optimizations
                    preset='ultrafast',  # Fastest encoding preset
                    ffmpeg_params=['-crf', '28'],  # Higher CRF for faster encoding
                    threads=4,  # Use multiple threads
                    fps=24  # Lower FPS for faster processing
                )
            except TypeError:
                # Fallback without verbose parameter
                clip.write_videofile(
                    output_path,
                    codec='libx264',
                    audio_codec='aac',
                    temp_audiofile='temp-audio.m4a',
                    remove_temp=True,
                    logger=None,
                    # Speed optimizations
                    preset='ultrafast',
                    ffmpeg_params=['-crf', '28'],
                    threads=4,
                    fps=24
                )
            
            # Clean up
            clip.close()
            video.close()
            
            return True
                
        except Exception as e:
            print(f"Error creating clip: {e}")
            return False
    
    def process_video(self, video_input: str, max_clips: int = 5) -> List[str]:
        """Process a video and create TikTok clips."""
        print(f"Processing video: {video_input}")
        
        # Download if it's a YouTube URL
        if video_input.startswith(('http://', 'https://')):
            print("Downloading video...")
            try:
                video_path = self.download_youtube_video(video_input)
            except Exception as e:
                print(f"Failed to download video: {e}")
                print("\nTroubleshooting tips:")
                print("- Check if the YouTube URL is correct and publicly accessible")
                print("- Try a different YouTube video")
                print("- Make sure you have a stable internet connection")
                print("- Some videos may be region-locked or require authentication")
                return []
        else:
            video_path = video_input
        
        if not os.path.exists(video_path):
            print(f"Video file not found: {video_path}")
            return []
        
        # Get video duration first
        print("Getting video duration...")
        try:
            video = VideoFileClip(video_path)
            video_duration = video.duration
            video.close()
            print(f"Video duration: {video_duration:.1f} seconds")
        except Exception as e:
            print(f"Could not get video duration: {e}")
            video_duration = None
        
        print("Extracting audio features...")
        import time
        start_time = time.time()
        audio_features = self.extract_audio_features(video_path)
        audio_time = time.time() - start_time
        print(f"Audio features extracted in {audio_time:.1f}s")
        
        print("Extracting visual features...")
        start_time = time.time()
        visual_features = self.extract_visual_features(video_path)
        visual_time = time.time() - start_time
        print(f"Visual features extracted in {visual_time:.1f}s")
        
        print("Detecting peak moments...")
        start_time = time.time()
        peak_moments = self.detect_peaks(audio_features, visual_features, video_duration)
        peak_time = time.time() - start_time
        print(f"Peak detection completed in {peak_time:.1f}s")
        
        if not peak_moments:
            print("No peak moments detected!")
            return []
        
        print(f"Found {len(peak_moments)} peak moments")
        
        # Limit to max_clips
        peak_moments = peak_moments[:max_clips]
        
        created_clips = []
        # Create clips sequentially for now (parallel processing can be added later)
        for i, (start_time, end_time) in enumerate(peak_moments):
            output_filename = f"clip_{i+1}_{int(start_time)}s_to_{int(end_time)}s.mp4"
            output_path = self.output_dir / output_filename
            
            print(f"Creating clip {i+1}/{len(peak_moments)}: {start_time:.1f}s - {end_time:.1f}s")
            
            if self.create_clip(video_path, start_time, end_time, str(output_path)):
                created_clips.append(str(output_path))
                print(f"[OK] Created: {output_filename}")
            else:
                print(f"[FAIL] Failed to create: {output_filename}")
        
        # Cleanup temp files
        if video_input.startswith(('http://', 'https://')):
            try:
                os.remove(video_path)
            except:
                pass
        
        return created_clips
    
    def cleanup(self):
        """Clean up temporary files."""
        try:
            shutil.rmtree(self.temp_dir)
        except:
            pass


@click.command()
@click.argument('video_input', type=str)
@click.option('--max-clips', '-n', default=5, help='Maximum number of clips to create')
@click.option('--output-dir', '-o', default='output_clips', help='Output directory for clips')
def main(video_input: str, max_clips: int, output_dir: str):
    """Video Peak Detector - Create TikTok clips from peak moments in videos.
    
    VIDEO_INPUT can be a local video file path or a YouTube URL.
    """
    detector = VideoPeakDetector(output_dir)
    
    try:
        clips = detector.process_video(video_input, max_clips)
        
        if clips:
            print(f"\n[SUCCESS] Successfully created {len(clips)} clips:")
            for clip in clips:
                print(f"  - {clip}")
        else:
            print("\n[ERROR] No clips were created.")

    except KeyboardInterrupt:
        print("\n[WARNING] Process interrupted by user.")
    except Exception as e:
        print(f"\n[ERROR] Error: {e}")
    finally:
        detector.cleanup()


if __name__ == "__main__":
    main()
