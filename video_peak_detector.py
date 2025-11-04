"""
Video Peak Moment Detector and TikTok Clip Generator

This tool analyzes videos to find peak moments and creates 30-second clips
optimized for TikTok posting.
"""

import os
import copy
import cv2
import numpy as np
import librosa
import yt_dlp
try:
    from moviepy.editor import VideoFileClip
except ImportError:
    try:
        from moviepy.video.io.VideoFileClip import VideoFileClip
    except ImportError:
        # MoviePy 2.x structure
        from moviepy.VideoFileClip import VideoFileClip
from scipy.signal import find_peaks
from sklearn.preprocessing import MinMaxScaler
import click
import json
from pathlib import Path
from typing import List, Tuple, Dict, Any, Optional, Set
import tempfile
import shutil


DEFAULT_CONFIG = {
    "peak_detection": {
        "audio_weight": 0.7,
        "visual_weight": 0.3,
        "min_peak_height_percentile": 50,
        "min_peak_distance_ratio": 0.05,
        "peak_prominence_std_multiplier": 0.2,
        "smoothing_sigma": 2.0,
    },
    "video_processing": {
        "max_resolution": 720,
        "sample_rate": 30,
        "target_fps": 30,
    },
    "clip_creation": {
        "clip_duration": 30,
        "tiktok_width": 1080,
        "tiktok_height": 1920,
        "video_codec": "libx264",
        "audio_codec": "aac",
        "duration_tolerance": 5.0,
        "start_padding_seconds": 0.5,
        "end_padding_seconds": 1.0,
    },
    "output": {
        "default_max_clips": 5,
        "default_output_dir": "output_clips",
        "filename_template": "clip_{index}_{start_time}s_to_{end_time}s.mp4",
    },
    "transcription": {
        "enabled": True,
        "model_size": "base",
        "device": "auto",
        "compute_type": "int8",
        "beam_size": 1,
        "temperature": 0.0,
        "vad_filter": True,
        "vad_threshold": 0.5,
        "vad_min_silence_ms": 500,
        "vad_speech_pad_ms": 250,
        "min_clip_duration": 12.0,
        "max_clip_duration": 45.0,
        "max_merge_gap": 1.0,
    },
    "summarization": {
        "enabled": True,
        "model_name": "sentence-transformers/all-MiniLM-L6-v2",
        "reference_phrases": [
            "unbelievable moment",
            "incredible play",
            "huge win",
            "best part",
            "this is insane",
        ],
        "top_k": 3,
        "min_clip_duration": None,
        "max_clip_duration": None,
        "max_merge_gap": 1.2,
        "score_boost": 0.15,
    },
}


class VideoPeakDetector:
    """Main class for detecting peak moments in videos and creating clips."""

    def __init__(self, output_dir: str = "output_clips"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        self.temp_dir = Path(tempfile.mkdtemp())

        # Load configuration
        self.config = self.load_config()
        self._whisper_model = None
        self._summarizer_model = None
        self._update_clip_preferences()

    def _update_clip_preferences(self) -> None:
        """Cache reusable clip duration preferences derived from configuration."""

        clip_cfg = self.config.get("clip_creation", {})
        target = float(clip_cfg.get("clip_duration", 30.0))
        tolerance_default = max(5.0, target * 0.25)
        tolerance = float(clip_cfg.get("duration_tolerance", tolerance_default))

        min_duration = max(5.0, target - tolerance)
        max_duration = max(min_duration + 1.0, target + tolerance)

        self._clip_target_duration = target
        self._clip_duration_tolerance = tolerance
        self._clip_min_duration = min_duration
        self._clip_max_duration = max_duration
        self._clip_start_padding = max(0.0, float(clip_cfg.get("start_padding_seconds", 0.0)))
        self._clip_end_padding = max(0.0, float(clip_cfg.get("end_padding_seconds", 0.0)))

    def load_config(self) -> Dict:
        """Load configuration from config.json with defaults."""
        config = copy.deepcopy(DEFAULT_CONFIG)
        config_path = Path(__file__).parent / "config.json"

        try:
            with open(config_path, 'r') as f:
                user_config = json.load(f)
            config = self._deep_update(config, user_config)
        except (FileNotFoundError, json.JSONDecodeError):
            print("Warning: Could not load config.json, using defaults")

        return config

    @staticmethod
    def _deep_update(base: Dict, updates: Dict) -> Dict:
        """Recursively merge two dictionaries without mutating inputs."""
        for key, value in updates.items():
            if (
                isinstance(value, dict)
                and key in base
                and isinstance(base[key], dict)
            ):
                base[key] = VideoPeakDetector._deep_update(base[key], value)
            else:
                base[key] = value
        return base

    def _load_whisper_model(self):
        """Lazily load the Whisper model if transcription is enabled."""
        transcription_cfg = self.config.get("transcription", {})
        if not transcription_cfg.get("enabled", False):
            return None

        if self._whisper_model is not None:
            return self._whisper_model

        try:
            from faster_whisper import WhisperModel
        except ImportError:
            print("Warning: faster-whisper is not installed. Disabling transcription alignment.")
            transcription_cfg["enabled"] = False
            self._whisper_model = None
            return None

        model_size = transcription_cfg.get("model_size", "base")
        device = transcription_cfg.get("device", "auto")
        compute_type = transcription_cfg.get("compute_type", "int8")

        print(f"Loading Whisper model '{model_size}' (device={device}, compute_type={compute_type})...")
        try:
            self._whisper_model = WhisperModel(
                model_size,
                device=device,
                compute_type=compute_type,
            )
        except Exception as err:
            print(f"Warning: Failed to load Whisper model ({err}). Disabling transcription alignment.")
            transcription_cfg["enabled"] = False
            self._whisper_model = None

        return self._whisper_model

    def transcribe_audio(self, video_path: str) -> List[Dict[str, Any]]:
        """Generate timestamped transcript segments for the video audio."""
        transcription_cfg = self.config.get("transcription", {})
        if not transcription_cfg.get("enabled", False):
            return []

        model = self._load_whisper_model()
        if model is None:
            return []

        temp_audio_path = None
        video = None
        audio_clip = None

        try:
            video = VideoFileClip(video_path)
            audio_clip = video.audio

            if audio_clip is None:
                print("Warning: No audio track found for transcription.")
                return []

            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_audio:
                temp_audio_path = temp_audio.name

            write_kwargs = {
                "verbose": False,
                "logger": None,
            }
            try:
                audio_clip.write_audiofile(
                    temp_audio_path,
                    fps=16000,
                    nbytes=2,
                    codec="pcm_s16le",
                    **write_kwargs,
                )
            except TypeError:
                # Older MoviePy versions do not support verbose/logger kwargs
                audio_clip.write_audiofile(
                    temp_audio_path,
                    fps=16000,
                    nbytes=2,
                    codec="pcm_s16le",
                )

            decode_opts = {
                "beam_size": transcription_cfg.get("beam_size", 1),
                "temperature": transcription_cfg.get("temperature", 0.0),
            }

            vad_filter = transcription_cfg.get("vad_filter", True)
            vad_params = None
            if vad_filter:
                vad_params = {
                    "threshold": float(transcription_cfg.get("vad_threshold", 0.5)),
                    "min_silence_duration_ms": int(
                        transcription_cfg.get("vad_min_silence_ms", 500)
                    ),
                    "speech_pad_ms": int(
                        transcription_cfg.get("vad_speech_pad_ms", 250)
                    ),
                }

            segments, _ = model.transcribe(
                temp_audio_path,
                vad_filter=vad_filter,
                vad_parameters=vad_params,
                **decode_opts,
            )

            transcript_segments: List[Dict] = []
            for segment in segments:
                transcript_segments.append(
                    {
                        "start": float(segment.start),
                        "end": float(segment.end),
                        "text": segment.text.strip(),
                    }
                )

            print(f"Transcription generated {len(transcript_segments)} segments.")
            return transcript_segments

        except Exception as err:
            print(f"Warning: Transcription failed ({err}). Proceeding without sentence alignment.")
            return []
        finally:
            if audio_clip is not None:
                try:
                    audio_clip.close()
                except Exception:
                    pass
            if video is not None:
                try:
                    video.close()
                except Exception:
                    pass
            if temp_audio_path and os.path.exists(temp_audio_path):
                try:
                    os.remove(temp_audio_path)
                except Exception:
                    pass

    def _load_summarizer_model(self):
        """Lazily load the sentence-transformers model for transcript summarization."""
        summarization_cfg = self.config.get("summarization", {})
        if not summarization_cfg.get("enabled", False):
            return None

        if self._summarizer_model is not None:
            return self._summarizer_model

        try:
            from sentence_transformers import SentenceTransformer
        except ImportError:
            print(
                "Warning: sentence-transformers is not installed. "
                "Disabling transcript summarization."
            )
            summarization_cfg["enabled"] = False
            self._summarizer_model = None
            return None

        model_name = summarization_cfg.get(
            "model_name", "sentence-transformers/all-MiniLM-L6-v2"
        )
        print(f"Loading summarization model '{model_name}'...")
        try:
            self._summarizer_model = SentenceTransformer(model_name)
        except Exception as err:
            print(
                f"Warning: Failed to load summarization model ({err}). "
                "Disabling transcript summarization."
            )
            summarization_cfg["enabled"] = False
            self._summarizer_model = None

        return self._summarizer_model

    def _build_hype_embedding(
        self, model, reference_phrases: Optional[List[str]]
    ) -> Optional[np.ndarray]:
        """Create a reference embedding representing 'hype' content."""

        if not reference_phrases:
            return None

        phrases = [phrase.strip() for phrase in reference_phrases if phrase.strip()]
        if not phrases:
            return None

        try:
            embeddings = model.encode(
                phrases,
                convert_to_numpy=True,
                normalize_embeddings=True,
            )
        except Exception as err:
            print(
                f"Warning: Failed to encode reference phrases for summarization ({err})."
            )
            return None

        if embeddings.ndim == 1:
            hype_vec = embeddings
        else:
            hype_vec = np.mean(embeddings, axis=0)

        norm = np.linalg.norm(hype_vec)
        if norm == 0:
            return None

        return hype_vec / norm

    def _expand_summary_window(
        self,
        segments: List[Dict[str, Any]],
        pivot_idx: int,
        min_duration: float,
        max_duration: float,
    ) -> Tuple[int, int]:
        """Expand around a pivot transcript index to satisfy duration constraints."""

        first_idx = pivot_idx
        last_idx = pivot_idx

        def window_duration(fi: int, li: int) -> float:
            return float(segments[li]["end"] - segments[fi]["start"])

        # Expand outward until minimum duration is met or we exhaust segments
        while window_duration(first_idx, last_idx) < min_duration and (
            first_idx > 0 or last_idx < len(segments) - 1
        ):
            expand_left_duration = (
                window_duration(first_idx - 1, last_idx)
                if first_idx > 0
                else float("inf")
            )
            expand_right_duration = (
                window_duration(first_idx, last_idx + 1)
                if last_idx < len(segments) - 1
                else float("inf")
            )

            if expand_left_duration <= expand_right_duration and first_idx > 0:
                first_idx -= 1
            elif last_idx < len(segments) - 1:
                last_idx += 1
            else:
                break

        # Trim if we exceed the maximum duration but keep at least one segment
        while (
            window_duration(first_idx, last_idx) > max_duration
            and first_idx < last_idx
        ):
            trim_left_duration = (
                window_duration(first_idx + 1, last_idx)
                if first_idx < last_idx
                else float("inf")
            )
            trim_right_duration = (
                window_duration(first_idx, last_idx - 1)
                if first_idx < last_idx
                else float("inf")
            )

            if trim_left_duration >= min_duration and (
                trim_left_duration <= trim_right_duration
            ):
                first_idx += 1
            elif trim_right_duration >= min_duration:
                last_idx -= 1
            else:
                break

        return first_idx, last_idx

    def generate_transcript_highlights(
        self,
        transcript_segments: List[Dict[str, Any]],
        video_duration: Optional[float] = None,
    ) -> List[Dict[str, Any]]:
        """Rank transcript segments and build highlight windows based on similarity scores."""

        summarization_cfg = self.config.get("summarization", {})
        if not summarization_cfg.get("enabled", False):
            return []

        model = self._load_summarizer_model()
        if model is None:
            return []

        segments = [
            seg
            for seg in transcript_segments
            if isinstance(seg, dict)
            and seg.get("text")
            and seg.get("start") is not None
            and seg.get("end") is not None
        ]

        if not segments:
            return []

        try:
            encoded_segments = model.encode(
                [seg["text"].strip() for seg in segments],
                convert_to_numpy=True,
                normalize_embeddings=True,
            )
        except Exception as err:
            print(f"Warning: Failed to embed transcript segments ({err}).")
            return []

        hype_embedding = self._build_hype_embedding(
            model, summarization_cfg.get("reference_phrases")
        )
        if hype_embedding is None:
            return []

        scores = encoded_segments @ hype_embedding
        scored_indices = [
            {"index": idx, "score": float(score)}
            for idx, score in enumerate(scores)
        ]
        scored_indices.sort(key=lambda item: item["score"], reverse=True)

        min_duration_cfg = summarization_cfg.get("min_clip_duration")
        max_duration_cfg = summarization_cfg.get("max_clip_duration")
        min_duration = (
            float(min_duration_cfg)
            if min_duration_cfg is not None
            else self._clip_min_duration
        )
        max_duration = (
            float(max_duration_cfg)
            if max_duration_cfg is not None
            else self._clip_max_duration
        )
        min_duration = max(self._clip_min_duration, min_duration)
        max_duration = min(self._clip_max_duration, max_duration)
        if max_duration < min_duration:
            max_duration = max(min_duration, self._clip_max_duration)
        top_k = max(1, int(summarization_cfg.get("top_k", 3)))
        score_boost = float(summarization_cfg.get("score_boost", 0.0))

        # Use transcript length as fallback video duration if not provided
        transcript_end = segments[-1]["end"] if segments else 0.0
        clip_max = float(video_duration) if video_duration else float(transcript_end)

        highlights: List[Dict[str, Any]] = []
        used_indices: Set[int] = set()

        for candidate in scored_indices:
            idx = candidate["index"]
            if idx in used_indices:
                continue

            first_idx, last_idx = self._expand_summary_window(
                segments, idx, min_duration, max_duration
            )

            duration = float(segments[last_idx]["end"] - segments[first_idx]["start"])
            if duration <= 0:
                continue

            clip_start = max(0.0, float(segments[first_idx]["start"]))
            clip_end = min(clip_max, float(segments[last_idx]["end"]))

            highlight_text = " ".join(
                segments[j]["text"].strip() for j in range(first_idx, last_idx + 1)
            ).strip()

            highlight = {
                "start": clip_start,
                "end": clip_end,
                "peak": float((clip_start + clip_end) / 2.0),
                "confidence": float(candidate["score"] + score_boost),
                "summary_score": float(candidate["score"]),
                "reason": "transcript_summary",
                "transcript_text": highlight_text,
                "aligned": True,
                "_first_idx": first_idx,
                "_last_idx": last_idx,
            }

            highlights.append(highlight)
            used_indices.update(range(first_idx, last_idx + 1))

            if len(highlights) >= top_k:
                break

        for item in highlights:
            item.pop("_first_idx", None)
            item.pop("_last_idx", None)

        return highlights

    @staticmethod
    def _temporal_overlap(a_start: float, a_end: float, b_start: float, b_end: float) -> float:
        """Return the overlap duration between two intervals."""
        return max(0.0, min(a_end, b_end) - max(a_start, b_start))

    def merge_clip_windows(
        self,
        base_windows: List[Dict[str, Any]],
        summary_windows: List[Dict[str, Any]],
        overlap_ratio_threshold: float = 0.55,
    ) -> List[Dict[str, Any]]:
        """Combine peak-based windows with transcript highlights."""

        if not summary_windows:
            return base_windows

        combined = list(base_windows) if base_windows else []

        for summary in summary_windows:
            summary_start = float(summary.get("start", 0.0))
            summary_end = float(summary.get("end", summary_start))
            summary_duration = max(1e-6, summary_end - summary_start)

            best_idx = None
            best_ratio = 0.0

            for idx, existing in enumerate(combined):
                existing_start = float(existing.get("start", 0.0))
                existing_end = float(existing.get("end", existing_start))
                existing_duration = max(1e-6, existing_end - existing_start)

                overlap = self._temporal_overlap(
                    summary_start, summary_end, existing_start, existing_end
                )
                shorter_span = min(existing_duration, summary_duration)
                ratio = overlap / shorter_span if shorter_span > 0 else 0.0

                if ratio > best_ratio:
                    best_ratio = ratio
                    best_idx = idx

            if best_idx is not None and best_ratio >= overlap_ratio_threshold:
                existing = combined[best_idx]
                merged = dict(existing)
                merged.update(summary)
                merged["start"] = summary_start
                merged["end"] = summary_end
                merged["confidence"] = max(
                    float(existing.get("confidence", 0.0)),
                    float(summary.get("confidence", 0.0)),
                )
                if "transcript_text" not in merged and existing.get("transcript_text"):
                    merged["transcript_text"] = existing["transcript_text"]
                combined[best_idx] = merged
            else:
                combined.append(summary)

        combined.sort(key=lambda item: float(item.get("confidence", 0.0)), reverse=True)
        return combined

    def _apply_clip_padding(
        self,
        start_time: float,
        end_time: float,
        video_duration: Optional[float],
    ) -> Tuple[float, float]:
        """Apply configured padding to clip boundaries while honoring duration limits."""

        new_start = max(0.0, start_time - self._clip_start_padding)
        new_end = end_time + self._clip_end_padding

        if video_duration is not None:
            new_end = min(video_duration, new_end)
            if new_start > new_end:
                new_start = max(0.0, new_end)

        new_duration = max(0.0, new_end - new_start)

        if new_duration > self._clip_max_duration:
            overflow = new_duration - self._clip_max_duration
            new_end = max(new_start + self._clip_min_duration, new_end - overflow)
            new_duration = max(0.0, new_end - new_start)

        if video_duration is not None and new_duration < self._clip_min_duration:
            deficit = self._clip_min_duration - new_duration
            extend_end = min(deficit, max(0.0, video_duration - new_end))
            new_end += extend_end
            deficit -= extend_end
            if deficit > 0:
                new_start = max(0.0, new_start - deficit)
        elif new_duration < self._clip_min_duration:
            new_end = max(new_start, new_start + self._clip_min_duration)

        return new_start, new_end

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
    
    def detect_peaks(
        self,
        audio_features: np.ndarray,
        visual_features: np.ndarray,
        video_duration: float = None,
    ) -> List[Dict[str, float]]:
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

        print("Peak detection parameters:")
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

        peak_windows: List[Dict[str, Any]] = []

        prominences = properties.get("prominences") if properties else None
        heights = properties.get("peak_heights") if properties else None

        for array_idx, peak_idx in enumerate(peaks):
            # Convert to actual time in seconds
            time_seconds = (peak_idx / len(combined_score)) * video_duration

            # Ensure peak time is within video duration
            if time_seconds >= video_duration:
                continue

            # Create a window around the peak anchored to preferred clip duration
            target_half_duration = max(1.0, self._clip_target_duration / 2.0)
            if video_duration:
                max_window = max(1.0, video_duration / 4)
                window_size = min(target_half_duration, max_window)
            else:
                window_size = target_half_duration
            window_size = max(self._clip_min_duration / 2.0, min(window_size, self._clip_max_duration / 2.0))
            start_time = max(0, time_seconds - window_size)
            end_time = min(video_duration, time_seconds + window_size)

            # Ensure the clip meets minimum duration preferences without exceeding the video
            if video_duration and video_duration < self._clip_min_duration:
                min_duration = max(5.0, video_duration * 0.5)
            else:
                min_duration = self._clip_min_duration
            if end_time - start_time >= min_duration:
                confidence = 0.0
                if heights is not None:
                    confidence = float(heights[array_idx])
                if prominences is not None:
                    confidence = float(prominences[array_idx])

                peak_windows.append(
                    {
                        "start": start_time,
                        "end": end_time,
                        "peak": time_seconds,
                        "confidence": confidence,
                        "reason": "peak",
                    }
                )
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
            fallback_windows = self.create_fallback_clips(video_duration)
            peak_windows.extend(fallback_windows)

        return peak_windows

    def create_fallback_clips(self, video_duration: float) -> List[Dict[str, float]]:
        """Create fallback clips when no peaks are detected."""
        if not video_duration or video_duration <= 0:
            return []

        clip_duration = self._clip_target_duration
        fallback_clips: List[Dict[str, float]] = []

        if video_duration <= clip_duration:
            # Video is shorter than clip duration, use whole video
            fallback_clips.append(
                {
                    "start": 0.0,
                    "end": float(video_duration),
                    "peak": float(video_duration) / 2 if video_duration else 0.0,
                    "confidence": 0.0,
                    "reason": "fallback",
                }
            )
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
                    fallback_clips.append(
                        {
                            "start": float(start_time),
                            "end": float(end_time),
                            "peak": float((start_time + end_time) / 2),
                            "confidence": 0.0,
                            "reason": "fallback",
                        }
                    )
                    print(f"  Fallback clip {i+1}: {start_time:.1f}s to {end_time:.1f}s")

        return fallback_clips

    def align_peaks_with_transcript(
        self,
        peak_windows: List[Dict[str, Any]],
        transcript_segments: List[Dict[str, Any]],
        video_duration: float,
    ) -> List[Dict[str, Any]]:
        """Snap peak windows to transcript segments so clips end on sentence boundaries."""

        if not transcript_segments or not peak_windows:
            return peak_windows

        transcription_cfg = self.config.get("transcription", {})
        min_duration_cfg = transcription_cfg.get("min_clip_duration")
        max_duration_cfg = transcription_cfg.get("max_clip_duration")
        min_duration = (
            float(min_duration_cfg)
            if min_duration_cfg is not None
            else self._clip_min_duration
        )
        max_duration = (
            float(max_duration_cfg)
            if max_duration_cfg is not None
            else self._clip_max_duration
        )
        min_duration = max(self._clip_min_duration, min_duration)
        max_duration = min(self._clip_max_duration, max_duration)
        if max_duration < min_duration:
            max_duration = max(min_duration, self._clip_max_duration)
        max_gap = float(transcription_cfg.get("max_merge_gap", 1.0))

        segments = sorted(transcript_segments, key=lambda seg: seg.get("start", 0.0))
        aligned_windows: List[Dict[str, float]] = []

        for window in peak_windows:
            peak_time = window.get("peak", (window.get("start", 0.0) + window.get("end", 0.0)) / 2)
            target_start = window.get("start", 0.0)
            target_end = window.get("end", target_start)

            overlapping_indices = [
                idx
                for idx, seg in enumerate(segments)
                if seg["end"] >= target_start and seg["start"] <= target_end
            ]

            if not overlapping_indices:
                # Pick the segment whose midpoint is closest to the peak
                closest_idx = min(
                    range(len(segments)),
                    key=lambda idx: abs((segments[idx]["start"] + segments[idx]["end"]) / 2 - peak_time),
                )
                overlapping_indices = [closest_idx]

            first_idx = overlapping_indices[0]
            last_idx = overlapping_indices[-1]

            # Merge small gaps around the selection to avoid chopping mid-sentence
            while first_idx > 0 and (
                segments[first_idx]["start"] - segments[first_idx - 1]["end"] <= max_gap
            ):
                first_idx -= 1
            while last_idx < len(segments) - 1 and (
                segments[last_idx + 1]["start"] - segments[last_idx]["end"] <= max_gap
            ):
                last_idx += 1

            def current_duration(fi: int, li: int) -> float:
                return segments[li]["end"] - segments[fi]["start"]

            # Expand to meet minimum duration, preferring sides closer to the peak
            while current_duration(first_idx, last_idx) < min_duration and (
                first_idx > 0 or last_idx < len(segments) - 1
            ):
                left_expand_possible = first_idx > 0
                right_expand_possible = last_idx < len(segments) - 1

                dist_to_left = (
                    peak_time - segments[first_idx]["start"] if left_expand_possible else float("inf")
                )
                dist_to_right = (
                    segments[last_idx]["end"] - peak_time if right_expand_possible else float("inf")
                )

                if dist_to_left <= dist_to_right and left_expand_possible:
                    first_idx -= 1
                elif right_expand_possible:
                    last_idx += 1
                else:
                    break

            # Trim to respect maximum duration while keeping the peak enclosed
            while current_duration(first_idx, last_idx) > max_duration and first_idx < last_idx:
                trim_left_duration = current_duration(first_idx + 1, last_idx)
                trim_right_duration = current_duration(first_idx, last_idx - 1)

                # Prefer trimming the side farthest from the peak if constraints allow
                left_distance = abs(peak_time - segments[first_idx]["end"])
                right_distance = abs(segments[last_idx]["start"] - peak_time)

                if (
                    trim_left_duration >= min_duration
                    and (left_distance >= right_distance or trim_right_duration < min_duration)
                ):
                    first_idx += 1
                elif trim_right_duration >= min_duration:
                    last_idx -= 1
                else:
                    break

            aligned_start = max(0.0, segments[first_idx]["start"])
            aligned_end = min(video_duration or segments[last_idx]["end"], segments[last_idx]["end"])

            aligned_window = dict(window)
            aligned_window.update(
                {
                    "start": aligned_start,
                    "end": aligned_end,
                    "peak": peak_time,
                    "aligned": True,
                    "transcript_text": " ".join(
                        segments[idx]["text"] for idx in range(first_idx, last_idx + 1)
                    ).strip(),
                }
            )

            aligned_windows.append(aligned_window)

        return aligned_windows
    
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
    
    def process_video(self, video_input: str, max_clips: int = 5) -> List[Dict[str, Any]]:
        """Process a video and create TikTok clips with transcript metadata."""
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
        
        if peak_moments:
            print(f"Found {len(peak_moments)} peak moments (including fallbacks if needed)")
        else:
            print("No peak moments detected from audio/visual cues.")

        transcript_segments: List[Dict[str, Any]] = []
        summary_windows: List[Dict[str, Any]] = []
        transcription_cfg = self.config.get("transcription", {})
        if transcription_cfg.get("enabled", False):
            print("Transcribing audio for sentence alignment...")
            transcript_segments = self.transcribe_audio(video_path)
            if transcript_segments:
                if peak_moments:
                    peak_moments = self.align_peaks_with_transcript(
                        peak_moments,
                        transcript_segments,
                        video_duration if video_duration is not None else 0.0,
                    )
                    print("Aligned clips to transcript sentence boundaries.")

                summary_windows = self.generate_transcript_highlights(
                    transcript_segments,
                    video_duration if video_duration is not None else None,
                )
                if summary_windows:
                    print(
                        f"Transcript summarization highlighted {len(summary_windows)} "
                        "high-energy segments."
                    )
                    if peak_moments:
                        peak_moments = self.merge_clip_windows(peak_moments, summary_windows)
                    else:
                        peak_moments = summary_windows
                else:
                    print("Transcript summarization found no standout segments.")
            else:
                print("Transcript unavailable; keeping original peak windows.")
        
        if not peak_moments:
            print("No clip candidates available after analysis.")
            return []

        print(f"Using {len(peak_moments)} candidate clips after summarization pass")

        # Limit to max_clips
        peak_moments = peak_moments[:max_clips]
        
        clip_results: List[Dict[str, Any]] = []
        # Create clips sequentially for now (parallel processing can be added later)
        for i, window in enumerate(peak_moments):
            start_time = float(window.get("start", 0.0))
            end_time = float(window.get("end", start_time))
            start_time, end_time = self._apply_clip_padding(start_time, end_time, video_duration)
            output_filename = f"clip_{i+1}_{int(start_time)}s_to_{int(end_time)}s.mp4"
            output_path = self.output_dir / output_filename
            
            print(f"Creating clip {i+1}/{len(peak_moments)}: {start_time:.1f}s - {end_time:.1f}s")
            transcript_preview = window.get("transcript_text")
            if transcript_preview:
                preview = transcript_preview
                if len(preview) > 120:
                    preview = preview[:117].rstrip() + "..."
                print(f"  Transcript excerpt: \"{preview}\"")
            
            if self.create_clip(video_path, start_time, end_time, str(output_path)):
                clip_info: Dict[str, Any] = {
                    "path": str(output_path),
                    "filename": output_filename,
                    "start": float(start_time),
                    "end": float(end_time),
                    "duration": float(max(0.0, end_time - start_time)),
                    "peak": float(window.get("peak", start_time)),
                    "aligned": bool(window.get("aligned", False)),
                    "confidence": float(window.get("confidence", 0.0)),
                    "reason": window.get("reason", "peak"),
                }

                transcript_full = window.get("transcript_text")
                if transcript_full:
                    clip_info["transcript"] = transcript_full

                clip_results.append(clip_info)
                print(f"[OK] Created: {output_filename}")
            else:
                print(f"[FAIL] Failed to create: {output_filename}")
        
        # Cleanup temp files
        if video_input.startswith(('http://', 'https://')):
            try:
                os.remove(video_path)
            except OSError:
                pass
        
        return clip_results
    
    def cleanup(self):
        """Clean up temporary files."""
        try:
            shutil.rmtree(self.temp_dir)
        except OSError:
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
                if isinstance(clip, dict):
                    clip_path = clip.get("path") or clip.get("filename")
                    print(f"  - {clip_path}")
                    if clip.get("aligned"):
                        print("      ↳ Transcript alignment enabled")
                    transcript = clip.get("transcript")
                    if transcript:
                        preview = transcript if len(transcript) <= 120 else transcript[:117].rstrip() + "..."
                        print(f'      ↳ "{preview}"')
                else:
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
