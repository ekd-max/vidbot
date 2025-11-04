"""
Video Peak Detector - Modern GUI Interface

A user-friendly graphical interface for the Video Peak Detector tool.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
import os
import sys
from pathlib import Path
import json
from typing import Optional, List
import webbrowser

# Import our video peak detector
from video_peak_detector import VideoPeakDetector, DEFAULT_CONFIG


class VideoPeakDetectorGUI:
    """Modern GUI for Video Peak Detector."""
    
    def __init__(self, root):
        self.root = root
        self.root.title("Video Peak Detector - TikTok Clip Generator")
        self.root.geometry("900x700")
        self.root.minsize(800, 600)
        
        # Configure style
        self.setup_styles()
        
        # Variables
        self.video_path = tk.StringVar()
        self.max_clips = tk.IntVar(value=5)
        self.output_dir = tk.StringVar(value="output_clips")
        self.is_processing = False
        self.detector = None
        self.settings_path = Path("gui_settings.json")
        self.gui_settings = self.get_default_gui_settings()
        
        # Create GUI
        self.create_widgets()
        
        # Load settings
        self.load_settings()

        # Clear any URL that might be lingering
        self.video_path.set("")

        # Log startup
        print("Video Peak Detector GUI started successfully")
        print("If processing starts automatically, check your clipboard for YouTube URLs")
    
    def setup_styles(self):
        """Configure modern styling."""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configure colors
        style.configure('Title.TLabel', font=('Arial', 16, 'bold'), foreground='#2c3e50')
        style.configure('Heading.TLabel', font=('Arial', 12, 'bold'), foreground='#34495e')
        style.configure('Info.TLabel', font=('Arial', 10), foreground='#7f8c8d')
        style.configure('Success.TLabel', font=('Arial', 10), foreground='#27ae60')
        style.configure('Error.TLabel', font=('Arial', 10), foreground='#e74c3c')
        
        # Configure buttons
        style.configure('Action.TButton', font=('Arial', 10, 'bold'))
        style.configure('Primary.TButton', font=('Arial', 10, 'bold'), foreground='white')
    
    def create_widgets(self):
        """Create all GUI widgets."""
        # Main container
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # Title
        title_label = ttk.Label(main_frame, text="🎬 Video Peak Detector", style='Title.TLabel')
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        subtitle_label = ttk.Label(main_frame, text="Create TikTok clips from peak moments in your videos", style='Info.TLabel')
        subtitle_label.grid(row=1, column=0, columnspan=3, pady=(0, 30))
        
        # Video Input Section
        self.create_video_input_section(main_frame, 2)
        
        # Settings Section
        self.create_settings_section(main_frame, 3)
        
        # Control Buttons
        self.create_control_buttons(main_frame, 4)
        
        # Progress Section
        self.create_progress_section(main_frame, 5)
        
        # Output Section
        self.create_output_section(main_frame, 6)
        
        # Status Bar
        self.create_status_bar(main_frame, 7)
    
    def create_video_input_section(self, parent, row):
        """Create video input section."""
        # Video Input Frame
        input_frame = ttk.LabelFrame(parent, text="Video Input", padding="15")
        input_frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 15))
        input_frame.columnconfigure(1, weight=1)
        
        # Video path entry
        ttk.Label(input_frame, text="Video File or YouTube URL:", style='Heading.TLabel').grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
        
        path_frame = ttk.Frame(input_frame)
        path_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        path_frame.columnconfigure(0, weight=1)
        
        self.path_entry = ttk.Entry(path_frame, textvariable=self.video_path, font=('Arial', 10))
        self.path_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 10))
        
        ttk.Button(path_frame, text="Browse", command=self.browse_file).grid(row=0, column=1)
        ttk.Button(path_frame, text="Paste URL", command=self.paste_url).grid(row=0, column=2, padx=(5, 0))
        
        # Drag and drop hint
        drop_hint = ttk.Label(input_frame, text="Tip: You can drag and drop video files here or paste YouTube URLs", style='Info.TLabel')
        drop_hint.grid(row=2, column=0, columnspan=3, pady=(5, 0))
        
        # Bind drag and drop
        self.setup_drag_drop()
    
    def create_settings_section(self, parent, row):
        """Create settings section."""
        settings_frame = ttk.LabelFrame(parent, text="Settings", padding="15")
        settings_frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 15))
        settings_frame.columnconfigure(1, weight=1)
        
        # Max clips
        ttk.Label(settings_frame, text="Maximum Clips:", style='Heading.TLabel').grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
        clips_frame = ttk.Frame(settings_frame)
        clips_frame.grid(row=0, column=1, sticky=(tk.W, tk.E), pady=(0, 5))
        
        self.clips_spinbox = ttk.Spinbox(clips_frame, from_=1, to=20, textvariable=self.max_clips, width=10)
        self.clips_spinbox.grid(row=0, column=0, sticky=tk.W)
        
        ttk.Label(clips_frame, text="clips (1-20)", style='Info.TLabel').grid(row=0, column=1, padx=(10, 0), sticky=tk.W)
        
        # Output directory
        ttk.Label(settings_frame, text="Output Directory:", style='Heading.TLabel').grid(row=1, column=0, sticky=tk.W, pady=(10, 5))
        
        output_frame = ttk.Frame(settings_frame)
        output_frame.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=(10, 5))
        output_frame.columnconfigure(0, weight=1)
        
        self.output_entry = ttk.Entry(output_frame, textvariable=self.output_dir, font=('Arial', 10))
        self.output_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 10))
        
        ttk.Button(output_frame, text="Browse", command=self.browse_output_dir).grid(row=0, column=1)
        
        # Settings actions
        button_frame = ttk.Frame(settings_frame)
        button_frame.grid(row=2, column=0, columnspan=2, pady=(15, 0), sticky=tk.W)

        ttk.Button(button_frame, text="🔧 Advanced Settings", command=self.open_advanced_settings).grid(row=0, column=0, sticky=tk.W)
        ttk.Button(button_frame, text="💾 Save Settings", command=self.save_primary_settings).grid(row=0, column=1, padx=(10, 0), sticky=tk.W)
    
    def create_control_buttons(self, parent, row):
        """Create control buttons."""
        button_frame = ttk.Frame(parent)
        button_frame.grid(row=row, column=0, columnspan=3, pady=(0, 15))
        
        # Process button
        self.process_btn = ttk.Button(button_frame, text="Process Video", command=self.process_video, style='Primary.TButton')
        self.process_btn.grid(row=0, column=0, padx=(0, 10))
        
        # Stop button
        self.stop_btn = ttk.Button(button_frame, text="Stop", command=self.stop_processing, state='disabled')
        self.stop_btn.grid(row=0, column=1, padx=(0, 10))
        
        # Clear button
        ttk.Button(button_frame, text="Clear", command=self.clear_all).grid(row=0, column=2, padx=(0, 10))

        # Open output folder button
        ttk.Button(button_frame, text="Open Output", command=self.open_output_folder).grid(row=0, column=3)
    
    def create_progress_section(self, parent, row):
        """Create progress section."""
        progress_frame = ttk.LabelFrame(parent, text="Progress", padding="15")
        progress_frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 15))
        progress_frame.columnconfigure(0, weight=1)
        
        # Progress bar
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Progress label
        self.progress_label = ttk.Label(progress_frame, text="Ready to process video", style='Info.TLabel')
        self.progress_label.grid(row=1, column=0, sticky=tk.W)
    
    def create_output_section(self, parent, row):
        """Create output section."""
        output_frame = ttk.LabelFrame(parent, text="📋 Output Log", padding="15")
        output_frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 15))
        output_frame.columnconfigure(0, weight=1)
        output_frame.rowconfigure(0, weight=1)
        parent.rowconfigure(row, weight=1)
        
        # Output text area
        self.output_text = scrolledtext.ScrolledText(output_frame, height=8, font=('Consolas', 9))
        self.output_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure text tags for colored output
        self.output_text.tag_configure("success", foreground="#27ae60")
        self.output_text.tag_configure("error", foreground="#e74c3c")
        self.output_text.tag_configure("info", foreground="#3498db")
        self.output_text.tag_configure("warning", foreground="#f39c12")
    
    def create_status_bar(self, parent, row):
        """Create status bar."""
        status_frame = ttk.Frame(parent)
        status_frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(10, 0))
        status_frame.columnconfigure(0, weight=1)
        
        self.status_label = ttk.Label(status_frame, text="Ready", style='Info.TLabel')
        self.status_label.grid(row=0, column=0, sticky=tk.W)
        
        # Version info
        version_label = ttk.Label(status_frame, text="v1.0.0", style='Info.TLabel')
        version_label.grid(row=0, column=1, sticky=tk.E)
    
    def setup_drag_drop(self):
        """Setup drag and drop functionality."""
        def drop(event):
            files = self.root.tk.splitlist(event.data)
            if files:
                file_path = files[0]
                if file_path.lower().endswith(('.mp4', '.avi', '.mov', '.mkv', '.wmv', '.flv', '.webm')):
                    self.video_path.set(file_path)
                    self.log_output(f"Video file loaded: {os.path.basename(file_path)}", "success")
                else:
                    self.log_output("Please drop a valid video file", "error")
        
        def drag_enter(event):
            self.root.configure(cursor="hand2")
        
        def drag_leave(event):
            self.root.configure(cursor="")
        
        # Try to setup drag and drop with tkinterdnd2
        try:
            import tkinterdnd2 as tkdnd
            # Check if root is already a tkinterdnd2 Tk instance
            if hasattr(self.root, 'drop_target_register'):
                # Register drop target
                self.root.drop_target_register(tkdnd.DND_FILES)
                self.root.dnd_bind('<<Drop>>', drop)
                self.log_output("[OK] Drag & drop enabled", "success")
            else:
                # Root is not tkinterdnd2 compatible, skip drag and drop
                self.log_output("[WARNING] Drag & drop not available (using standard tkinter)", "warning")
        except ImportError:
            # Fallback for systems without tkinterdnd2
            self.log_output("[WARNING] Drag & drop not available (tkinterdnd2 not installed)", "warning")
        except Exception as e:
            # Any other error with drag and drop
            self.log_output(f"[WARNING] Drag & drop setup failed: {e}", "warning")
    
    def browse_file(self):
        """Browse for video file."""
        filetypes = [
            ("Video files", "*.mp4 *.avi *.mov *.mkv *.wmv *.flv *.webm"),
            ("All files", "*.*")
        ]
        filename = filedialog.askopenfilename(title="Select Video File", filetypes=filetypes)
        if filename:
            self.video_path.set(filename)
            self.log_output(f" Video file selected: {os.path.basename(filename)}", "success")
    
    def paste_url(self):
        """Paste YouTube URL from clipboard."""
        try:
            clipboard_content = self.root.clipboard_get()
            if "youtube.com" in clipboard_content or "youtu.be" in clipboard_content:
                self.video_path.set(clipboard_content)
                self.log_output(" YouTube URL pasted from clipboard", "success")
            else:
                self.log_output("[ERROR] Clipboard doesn't contain a valid YouTube URL", "error")
        except tk.TclError:
            self.log_output("[ERROR] No content in clipboard", "error")
    
    def browse_output_dir(self):
        """Browse for output directory."""
        directory = filedialog.askdirectory(title="Select Output Directory")
        if directory:
            self.output_dir.set(directory)
            self.log_output(f" Output directory set: {directory}", "success")
    
    def open_advanced_settings(self):
        """Open advanced settings window."""
        settings_window = tk.Toplevel(self.root)
        settings_window.title("Advanced Settings")
        settings_window.geometry("550x650")
        settings_window.resizable(True, True)
        
        # Make window modal
        settings_window.transient(self.root)
        settings_window.grab_set()
        
        # Center the window
        settings_window.geometry("+%d+%d" % (
            self.root.winfo_rootx() + 50,
            self.root.winfo_rooty() + 50
        ))
        
        # Create scrollable frame for settings
        canvas = tk.Canvas(settings_window)
        scrollbar = ttk.Scrollbar(settings_window, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Create settings content
        self.create_advanced_settings_content(scrollable_frame)
    
    def create_advanced_settings_content(self, parent):
        """Create advanced settings content."""
        settings = self.gui_settings or self.get_default_gui_settings()

        main_frame = ttk.Frame(parent, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Peak Detection Settings
        detection_frame = ttk.LabelFrame(main_frame, text="Peak Detection", padding="10")
        detection_frame.pack(fill=tk.X, pady=(0, 15))
        detection_frame.columnconfigure(1, weight=1)

        ttk.Label(detection_frame, text="Audio Weight:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.audio_weight_var = tk.DoubleVar(value=settings.get("audio_weight", 0.7))
        ttk.Spinbox(
            detection_frame,
            from_=0.0,
            to=1.0,
            increment=0.05,
            textvariable=self.audio_weight_var,
            width=6,
            format="%.2f",
        ).grid(row=0, column=1, sticky=tk.W)

        ttk.Label(detection_frame, text="Visual Weight:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.visual_weight_var = tk.DoubleVar(value=settings.get("visual_weight", 0.3))
        ttk.Spinbox(
            detection_frame,
            from_=0.0,
            to=1.0,
            increment=0.05,
            textvariable=self.visual_weight_var,
            width=6,
            format="%.2f",
        ).grid(row=1, column=1, sticky=tk.W)

        ttk.Label(detection_frame, text="Min Peak Height (%):").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.min_peak_height_var = tk.IntVar(value=settings.get("min_peak_height", 70))
        ttk.Spinbox(
            detection_frame,
            from_=30,
            to=95,
            increment=1,
            textvariable=self.min_peak_height_var,
            width=6,
        ).grid(row=2, column=1, sticky=tk.W)

        # Video Processing Settings
        video_frame = ttk.LabelFrame(main_frame, text="Video Processing", padding="10")
        video_frame.pack(fill=tk.X, pady=(0, 15))
        video_frame.columnconfigure(1, weight=1)

        ttk.Label(video_frame, text="Max Resolution:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.max_resolution_var = tk.StringVar(value=str(settings.get("max_resolution", 720)))
        resolution_combo = ttk.Combobox(
            video_frame,
            textvariable=self.max_resolution_var,
            values=["480", "720", "1080"],
            state="readonly",
        )
        resolution_combo.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(10, 0))

        ttk.Label(video_frame, text="Target clip duration (seconds):").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.clip_duration_var = tk.IntVar(value=settings.get("clip_duration", 30))
        ttk.Spinbox(
            video_frame,
            from_=10,
            to=90,
            increment=1,
            textvariable=self.clip_duration_var,
            width=6,
        ).grid(row=1, column=1, sticky=tk.W)

        ttk.Label(video_frame, text="Duration tolerance (± seconds):").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.duration_tolerance_var = tk.DoubleVar(value=settings.get("duration_tolerance", 5.0))
        ttk.Spinbox(
            video_frame,
            from_=0.0,
            to=30.0,
            increment=0.5,
            textvariable=self.duration_tolerance_var,
            width=6,
            format="%.1f",
        ).grid(row=2, column=1, sticky=tk.W)

        ttk.Label(video_frame, text="Start padding (seconds):").grid(row=3, column=0, sticky=tk.W, pady=5)
        self.start_padding_var = tk.DoubleVar(value=settings.get("start_padding_seconds", 0.5))
        ttk.Spinbox(
            video_frame,
            from_=0.0,
            to=10.0,
            increment=0.1,
            textvariable=self.start_padding_var,
            width=6,
            format="%.1f",
        ).grid(row=3, column=1, sticky=tk.W)

        ttk.Label(video_frame, text="End padding (seconds):").grid(row=4, column=0, sticky=tk.W, pady=5)
        self.end_padding_var = tk.DoubleVar(value=settings.get("end_padding_seconds", 1.0))
        ttk.Spinbox(
            video_frame,
            from_=0.0,
            to=15.0,
            increment=0.1,
            textvariable=self.end_padding_var,
            width=6,
            format="%.1f",
        ).grid(row=4, column=1, sticky=tk.W)

        # Transcript Alignment Settings
        transcription_frame = ttk.LabelFrame(main_frame, text="Transcript Alignment", padding="10")
        transcription_frame.pack(fill=tk.X, pady=(0, 15))
        transcription_frame.columnconfigure(1, weight=1)

        self.transcription_enabled_var = tk.BooleanVar(value=settings.get("transcription_enabled", True))
        ttk.Checkbutton(
            transcription_frame,
            text="Enable transcript alignment",
            variable=self.transcription_enabled_var,
        ).grid(row=0, column=0, columnspan=2, sticky=tk.W, pady=(0, 5))

        ttk.Label(transcription_frame, text="Min clip duration (s):").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.min_clip_duration_var = tk.DoubleVar(value=settings.get("min_clip_duration", 12.0))
        ttk.Spinbox(
            transcription_frame,
            from_=5.0,
            to=60.0,
            increment=0.5,
            textvariable=self.min_clip_duration_var,
            width=6,
            format="%.1f",
        ).grid(row=1, column=1, sticky=tk.W)

        ttk.Label(transcription_frame, text="Max clip duration (s):").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.max_clip_duration_var = tk.DoubleVar(value=settings.get("max_clip_duration", 45.0))
        ttk.Spinbox(
            transcription_frame,
            from_=10.0,
            to=90.0,
            increment=0.5,
            textvariable=self.max_clip_duration_var,
            width=6,
            format="%.1f",
        ).grid(row=2, column=1, sticky=tk.W)

        ttk.Label(transcription_frame, text="Max merge gap (s):").grid(row=3, column=0, sticky=tk.W, pady=5)
        self.max_merge_gap_var = tk.DoubleVar(value=settings.get("max_merge_gap", 1.0))
        ttk.Spinbox(
            transcription_frame,
            from_=0.0,
            to=5.0,
            increment=0.1,
            textvariable=self.max_merge_gap_var,
            width=6,
            format="%.1f",
        ).grid(row=3, column=1, sticky=tk.W)

        ttk.Label(transcription_frame, text="Whisper model size:").grid(row=4, column=0, sticky=tk.W, pady=5)
        self.model_size_var = tk.StringVar(value=settings.get("model_size", "base"))
        ttk.Combobox(
            transcription_frame,
            textvariable=self.model_size_var,
            values=["tiny", "base", "small", "medium", "large-v2"],
            state="readonly",
        ).grid(row=4, column=1, sticky=(tk.W, tk.E))

        ttk.Label(transcription_frame, text="Compute type:").grid(row=5, column=0, sticky=tk.W, pady=5)
        self.compute_type_var = tk.StringVar(value=settings.get("compute_type", "int8"))
        ttk.Combobox(
            transcription_frame,
            textvariable=self.compute_type_var,
            values=["int8", "int8_float16", "float16", "float32"],
            state="readonly",
        ).grid(row=5, column=1, sticky=(tk.W, tk.E))

        ttk.Label(
            transcription_frame,
            text="Clips will automatically expand to include whole sentences when alignment is enabled.",
            style='Info.TLabel'
        ).grid(row=6, column=0, columnspan=2, sticky=tk.W, pady=(10, 0))

        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(15, 0))
        
        ttk.Button(button_frame, text="Save Settings", command=lambda: self.save_advanced_settings(parent)).pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(button_frame, text="Reset to Defaults", command=self.reset_advanced_settings).pack(side=tk.RIGHT)
    
    def save_advanced_settings(self, parent):
        """Save advanced settings."""
        try:
            audio_weight = float(self.audio_weight_var.get())
            visual_weight = float(self.visual_weight_var.get())
            if audio_weight + visual_weight <= 0:
                messagebox.showerror("Invalid Settings", "Audio and visual weights cannot both be zero.")
                return

            min_clip_duration = float(self.min_clip_duration_var.get())
            max_clip_duration = float(self.max_clip_duration_var.get())
            if min_clip_duration >= max_clip_duration:
                messagebox.showerror("Invalid Settings", "Minimum clip duration must be less than maximum clip duration.")
                return

            duration_tolerance = float(self.duration_tolerance_var.get())
            start_padding = float(self.start_padding_var.get())
            end_padding = float(self.end_padding_var.get())

            if duration_tolerance < 0:
                messagebox.showerror("Invalid Settings", "Duration tolerance cannot be negative.")
                return
            if start_padding < 0 or end_padding < 0:
                messagebox.showerror("Invalid Settings", "Padding seconds cannot be negative.")
                return

            settings = {
                "audio_weight": audio_weight,
                "visual_weight": visual_weight,
                "min_peak_height": int(self.min_peak_height_var.get()),
                "max_resolution": int(self.max_resolution_var.get()),
                "clip_duration": int(self.clip_duration_var.get()),
                "duration_tolerance": duration_tolerance,
                "start_padding_seconds": start_padding,
                "end_padding_seconds": end_padding,
                "transcription_enabled": bool(self.transcription_enabled_var.get()),
                "min_clip_duration": min_clip_duration,
                "max_clip_duration": max_clip_duration,
                "max_merge_gap": float(self.max_merge_gap_var.get()),
                "model_size": self.model_size_var.get(),
                "compute_type": self.compute_type_var.get(),
            }

            self.gui_settings.update(settings)
            self.persist_clip_settings(settings)
            self.save_settings()
            self.log_output(" Advanced settings saved", "success")
            parent.destroy()
            self.update_ready_status()
        except Exception as exc:
            messagebox.showerror("Error", f"Failed to save settings: {exc}")
    
    def reset_advanced_settings(self):
        """Reset advanced settings to defaults."""
        defaults = self.get_default_gui_settings()
        self.audio_weight_var.set(defaults["audio_weight"])
        self.visual_weight_var.set(defaults["visual_weight"])
        self.min_peak_height_var.set(defaults["min_peak_height"])
        self.max_resolution_var.set(str(defaults["max_resolution"]))
        self.clip_duration_var.set(defaults["clip_duration"])
        self.duration_tolerance_var.set(defaults["duration_tolerance"])
        self.start_padding_var.set(defaults["start_padding_seconds"])
        self.end_padding_var.set(defaults["end_padding_seconds"])
        self.transcription_enabled_var.set(defaults["transcription_enabled"])
        self.min_clip_duration_var.set(defaults["min_clip_duration"])
        self.max_clip_duration_var.set(defaults["max_clip_duration"])
        self.max_merge_gap_var.set(defaults["max_merge_gap"])
        self.model_size_var.set(defaults["model_size"])
        self.compute_type_var.set(defaults["compute_type"])
    
    def process_video(self):
        """Process video in a separate thread."""
        video_input = self.video_path.get().strip()
        if not video_input:
            messagebox.showerror("Error", "Please select a video file or enter a YouTube URL")
            return

        # Additional validation
        if not (video_input.startswith(('http://', 'https://')) or os.path.exists(video_input)):
            messagebox.showerror("Error", f"Invalid input: {video_input}\nPlease enter a valid YouTube URL or select an existing video file.")
            return
        
        # Persist the latest primary settings so they carry over to future sessions
        self.save_primary_settings(include_log=False)

        if self.is_processing:
            messagebox.showwarning("Warning", "Video is already being processed")
            return
        
        # Start processing in a separate thread
        self.is_processing = True
        self.update_ui_processing_state()
        
        thread = threading.Thread(target=self._process_video_thread)
        thread.daemon = True
        thread.start()
    
    def _process_video_thread(self):
        """Process video in background thread."""
        try:
            # Double-check we have valid input (safety check)
            video_input = self.video_path.get().strip()
            if not video_input:
                self.log_output("[ERROR] No video input provided", "error")
                return

            if not (video_input.startswith(('http://', 'https://')) or os.path.exists(video_input)):
                self.log_output(f"[ERROR] Invalid input: {video_input}", "error")
                return

            # Refresh settings from disk in case they changed externally
            self.load_settings()

            self.log_output(" Starting video processing...", "info")
            transcript_state = "enabled" if self.is_transcription_enabled() else "disabled"
            self.log_output(f" Transcript alignment is {transcript_state}.", "info")
            self.update_progress(0, "Initializing...")
            
            # Create detector
            self.detector = VideoPeakDetector(self.output_dir.get())
            self.apply_gui_settings_to_detector(self.detector)
            
            # Process video
            self.update_progress(20, "Downloading/loading video...")
            clips = self.detector.process_video(self.video_path.get(), self.max_clips.get())
            
            if clips:
                self.update_progress(100, f"Successfully created {len(clips)} clips!")
                self.log_output(f"[OK] Processing complete! Created {len(clips)} clips:", "success")
                for i, clip in enumerate(clips, 1):
                    if isinstance(clip, dict):
                        clip_path = clip.get("path") or clip.get("filename")
                    else:
                        clip_path = clip
                    clip_name = os.path.basename(clip_path) if clip_path else f"clip_{i}"
                    self.log_output(f"  {i}. {clip_name}", "success")

                    if isinstance(clip, dict):
                        if clip.get("aligned"):
                            self.log_output("     ↳ Transcript aligned", "info")
                        transcript = clip.get("transcript")
                        if transcript:
                            preview = transcript if len(transcript) <= 150 else transcript[:147].rstrip() + "..."
                            self.log_output(f"     ↳ \"{preview}\"", "info")
            else:
                self.update_progress(100, "No clips were created")
                self.log_output("[WARNING] No peak moments detected in the video", "warning")
            
        except Exception as e:
            self.log_output(f"[ERROR] Error: {str(e)}", "error")
            self.update_progress(0, f"Error: {str(e)}")
        finally:
            if self.detector:
                try:
                    self.detector.cleanup()
                except Exception:
                    pass
                self.detector = None
            self.is_processing = False
            self.root.after(0, self.update_ui_processing_state)
    
    def stop_processing(self):
        """Stop video processing."""
        if self.detector:
            self.detector.cleanup()
        self.is_processing = False
        self.update_ui_processing_state()
        self.log_output(" Processing stopped by user", "warning")
    
    def clear_all(self):
        """Clear all inputs and outputs."""
        self.video_path.set("")
        self.max_clips.set(5)
        self.output_dir.set("output_clips")
        self.output_text.delete(1.0, tk.END)
        self.progress_var.set(0)
        self.progress_label.config(text="Ready to process video")
        self.update_ready_status()
        self.log_output(" All fields cleared", "info")
    
    def open_output_folder(self):
        """Open output folder in file explorer."""
        output_path = Path(self.output_dir.get())
        if output_path.exists():
            os.startfile(str(output_path))
        else:
            messagebox.showwarning("Warning", "Output directory doesn't exist yet")
    
    def update_ui_processing_state(self):
        """Update UI based on processing state."""
        if self.is_processing:
            self.process_btn.config(state='disabled')
            self.stop_btn.config(state='normal')
            state = "On" if self.is_transcription_enabled() else "Off"
            self.status_label.config(text=f"Processing... (Transcript: {state})")
        else:
            self.process_btn.config(state='normal')
            self.stop_btn.config(state='disabled')
            self.update_ready_status()
    
    def update_progress(self, value, text):
        """Update progress bar and label."""
        self.root.after(0, lambda: self.progress_var.set(value))
        self.root.after(0, lambda: self.progress_label.config(text=text))
    
    def log_output(self, message, tag="info"):
        """Log message to output text area."""
        self.root.after(0, lambda: self._log_output_safe(message, tag))
    
    def _log_output_safe(self, message, tag):
        """Thread-safe logging."""
        self.output_text.insert(tk.END, f"{message}\n", tag)
        self.output_text.see(tk.END)
    
    def load_settings(self):
        """Load saved settings from disk into memory."""
        defaults = self.get_default_gui_settings()
        settings = dict(defaults)

        stored_data = {}
        try:
            if self.settings_path.exists():
                with self.settings_path.open("r", encoding="utf-8") as f:
                    stored = json.load(f)
                if isinstance(stored, dict):
                    stored_data = stored
                    for key, value in stored.items():
                        if key in defaults:
                            settings[key] = value
        except Exception as e:
            self.log_output(f"[WARNING] Could not load settings: {e}", "warning")

        self.gui_settings = settings
        self.apply_primary_settings_to_ui()
        # Persist updated defaults if new keys were added
        if self.settings_path.exists():
            missing_keys = [key for key in defaults if key not in stored_data]
            if missing_keys:
                self.save_settings()
        else:
            self.save_settings()

        self.update_ready_status()
        return settings

    def save_settings(self):
        """Persist GUI settings to disk."""
        try:
            with self.settings_path.open("w", encoding="utf-8") as f:
                json.dump(self.gui_settings, f, indent=2)
        except Exception as e:
            self.log_output(f"[ERROR] Failed to save settings: {e}", "error")

    def is_transcription_enabled(self) -> bool:
        """Return whether transcript alignment is enabled."""
        return bool(self.gui_settings.get("transcription_enabled", True))

    def update_ready_status(self):
        """Refresh ready-state text to reflect transcript alignment."""
        if not hasattr(self, "status_label"):
            return
        state = "On" if self.is_transcription_enabled() else "Off"
        if not self.is_processing:
            self.status_label.config(text=f"Ready (Transcript: {state})")
            if hasattr(self, "progress_label"):
                self.progress_label.config(text="Ready to process video")

    def get_default_gui_settings(self) -> dict:
        """Return default GUI-driven settings."""
        transcription_cfg = DEFAULT_CONFIG.get("transcription", {})
        return {
            "max_clips": DEFAULT_CONFIG["output"].get("default_max_clips", 5),
            "output_dir": DEFAULT_CONFIG["output"].get("default_output_dir", "output_clips"),
            "audio_weight": DEFAULT_CONFIG["peak_detection"].get("audio_weight", 0.7),
            "visual_weight": DEFAULT_CONFIG["peak_detection"].get("visual_weight", 0.3),
            "min_peak_height": DEFAULT_CONFIG["peak_detection"].get("min_peak_height_percentile", 50),
            "max_resolution": DEFAULT_CONFIG["video_processing"].get("max_resolution", 720),
            "clip_duration": DEFAULT_CONFIG["clip_creation"].get("clip_duration", 30),
            "duration_tolerance": DEFAULT_CONFIG["clip_creation"].get("duration_tolerance", 5.0),
            "start_padding_seconds": DEFAULT_CONFIG["clip_creation"].get("start_padding_seconds", 0.5),
            "end_padding_seconds": DEFAULT_CONFIG["clip_creation"].get("end_padding_seconds", 1.0),
            "transcription_enabled": transcription_cfg.get("enabled", True),
            "min_clip_duration": transcription_cfg.get("min_clip_duration", 12.0),
            "max_clip_duration": transcription_cfg.get("max_clip_duration", 45.0),
            "max_merge_gap": transcription_cfg.get("max_merge_gap", 1.0),
            "model_size": transcription_cfg.get("model_size", "base"),
            "compute_type": transcription_cfg.get("compute_type", "int8"),
        }

    def apply_gui_settings_to_detector(self, detector: VideoPeakDetector):
        """Apply user-configured settings to the detector instance."""
        settings = self.gui_settings or self.get_default_gui_settings()

        peak_cfg = detector.config.setdefault("peak_detection", {})
        audio_weight = float(settings.get("audio_weight", peak_cfg.get("audio_weight", 0.7)))
        visual_weight = float(settings.get("visual_weight", peak_cfg.get("visual_weight", 0.3)))
        audio_weight = max(0.0, min(1.0, audio_weight))
        visual_weight = max(0.0, min(1.0, visual_weight))
        peak_cfg["audio_weight"] = audio_weight
        peak_cfg["visual_weight"] = visual_weight
        peak_cfg["min_peak_height_percentile"] = int(settings.get("min_peak_height", peak_cfg.get("min_peak_height_percentile", 50)))
        
        video_cfg = detector.config.setdefault("video_processing", {})
        video_cfg["max_resolution"] = int(settings.get("max_resolution", video_cfg.get("max_resolution", 720)))

        clip_cfg = detector.config.setdefault("clip_creation", {})
        clip_cfg["clip_duration"] = int(settings.get("clip_duration", clip_cfg.get("clip_duration", 30)))
        clip_cfg["duration_tolerance"] = max(0.0, float(settings.get("duration_tolerance", clip_cfg.get("duration_tolerance", 5.0))))
        clip_cfg["start_padding_seconds"] = max(0.0, float(settings.get("start_padding_seconds", clip_cfg.get("start_padding_seconds", 0.0))))
        clip_cfg["end_padding_seconds"] = max(0.0, float(settings.get("end_padding_seconds", clip_cfg.get("end_padding_seconds", 0.0))))

        transcription_cfg = detector.config.setdefault("transcription", {})
        transcription_cfg["enabled"] = bool(settings.get("transcription_enabled", transcription_cfg.get("enabled", True)))
        min_clip_dur = float(settings.get("min_clip_duration", transcription_cfg.get("min_clip_duration", 12.0)))
        max_clip_dur = float(settings.get("max_clip_duration", transcription_cfg.get("max_clip_duration", 45.0)))
        max_merge_gap = float(settings.get("max_merge_gap", transcription_cfg.get("max_merge_gap", 1.0)))

        min_clip_dur = max(5.0, min_clip_dur)
        max_clip_dur = max(min_clip_dur + 0.5, max_clip_dur)
        max_merge_gap = max(0.0, max_merge_gap)

        transcription_cfg["min_clip_duration"] = min_clip_dur
        transcription_cfg["max_clip_duration"] = max_clip_dur
        transcription_cfg["max_merge_gap"] = max_merge_gap
        transcription_cfg["model_size"] = settings.get("model_size", transcription_cfg.get("model_size", "base"))
        transcription_cfg["compute_type"] = settings.get("compute_type", transcription_cfg.get("compute_type", "int8"))
        transcription_cfg.setdefault("device", "auto")
        transcription_cfg.setdefault("beam_size", DEFAULT_CONFIG["transcription"].get("beam_size", 1))
        transcription_cfg.setdefault("temperature", DEFAULT_CONFIG["transcription"].get("temperature", 0.0))

        detector._whisper_model = None
        detector._update_clip_preferences()

    def persist_clip_settings(self, settings: dict) -> None:
        """Persist relevant settings to config.json for CLI usage."""

        config_path = Path("config.json")
        try:
            if config_path.exists():
                with config_path.open("r", encoding="utf-8") as f:
                    config_data = json.load(f)
            else:
                config_data = {}
        except Exception as exc:
            self.log_output(f"[WARNING] Could not load config.json: {exc}", "warning")
            config_data = {}

        peak_cfg = config_data.setdefault("peak_detection", {})
        peak_cfg.update(
            {
                "audio_weight": float(settings.get("audio_weight", peak_cfg.get("audio_weight", DEFAULT_CONFIG["peak_detection"].get("audio_weight", 0.7)))),
                "visual_weight": float(settings.get("visual_weight", peak_cfg.get("visual_weight", DEFAULT_CONFIG["peak_detection"].get("visual_weight", 0.3)))),
                "min_peak_height_percentile": int(settings.get("min_peak_height", peak_cfg.get("min_peak_height_percentile", DEFAULT_CONFIG["peak_detection"].get("min_peak_height_percentile", 50)))),
            }
        )

        video_cfg = config_data.setdefault("video_processing", {})
        video_cfg.update(
            {
                "max_resolution": int(settings.get("max_resolution", video_cfg.get("max_resolution", DEFAULT_CONFIG["video_processing"].get("max_resolution", 720)))),
            }
        )

        clip_cfg = config_data.setdefault("clip_creation", {})
        clip_cfg.update(
            {
                "clip_duration": int(settings.get("clip_duration", clip_cfg.get("clip_duration", 30))),
                "duration_tolerance": float(settings.get("duration_tolerance", clip_cfg.get("duration_tolerance", 5.0))),
                "start_padding_seconds": float(settings.get("start_padding_seconds", clip_cfg.get("start_padding_seconds", 0.5))),
                "end_padding_seconds": float(settings.get("end_padding_seconds", clip_cfg.get("end_padding_seconds", 1.0))),
            }
        )

        transcription_cfg = config_data.setdefault("transcription", {})
        transcription_cfg.update(
            {
                "min_clip_duration": float(settings.get("min_clip_duration", transcription_cfg.get("min_clip_duration", 12.0))),
                "max_clip_duration": float(settings.get("max_clip_duration", transcription_cfg.get("max_clip_duration", 45.0))),
                "max_merge_gap": float(settings.get("max_merge_gap", transcription_cfg.get("max_merge_gap", 1.0))),
            }
        )

        try:
            with config_path.open("w", encoding="utf-8") as f:
                json.dump(config_data, f, indent=2)
        except Exception as exc:
            self.log_output(f"[WARNING] Could not update config.json: {exc}", "warning")

    def save_primary_settings(self, include_log: bool = True) -> None:
        """Persist primary settings from the main screen."""

        try:
            max_clips_value = int(self.max_clips.get())
        except (TypeError, ValueError):
            max_clips_value = self.get_default_gui_settings().get("max_clips", 5)

        max_clips_value = max(1, min(20, max_clips_value))

        output_dir_value = self.output_dir.get().strip() or self.get_default_gui_settings().get("output_dir", "output_clips")

        self.max_clips.set(max_clips_value)
        self.output_dir.set(output_dir_value)

        self.gui_settings["max_clips"] = max_clips_value
        self.gui_settings["output_dir"] = output_dir_value

        self.save_settings()

        if include_log:
            self.log_output(" Primary settings saved", "success")

        self.update_ready_status()

    def apply_primary_settings_to_ui(self) -> None:
        """Apply stored primary settings to main controls."""

        stored_max = self.gui_settings.get("max_clips")
        if stored_max is not None:
            try:
                stored_max = int(stored_max)
                stored_max = max(1, min(20, stored_max))
                self.max_clips.set(stored_max)
            except (TypeError, ValueError):
                pass

        stored_output = self.gui_settings.get("output_dir")
        if stored_output:
            self.output_dir.set(str(stored_output))
    
    def on_closing(self):
        """Handle window closing."""
        if self.is_processing:
            if messagebox.askokcancel("Quit", "Video is being processed. Are you sure you want to quit?"):
                self.stop_processing()
                self.root.destroy()
        else:
            self.root.destroy()


def main():
    """Main function to run the GUI."""
    # Check if we're in the virtual environment (optional check)
    try:
        import video_peak_detector
        # If we can import our module, we're good to go
    except ImportError as e:
        messagebox.showerror(
            "Import Error", 
            f"Could not import required modules: {e}\n\n"
            "Please ensure you're running from the virtual environment:\n\n"
            "1. Open Command Prompt or PowerShell\n"
            "2. Navigate to the project folder\n"
            "3. Run: venv\\Scripts\\activate.bat\n"
            "4. Run: python video_peak_detector_gui.py"
        )
        return
    
    try:
        # Try to use tkinterdnd2 for drag and drop support
        try:
            import tkinterdnd2 as tkdnd
            root = tkdnd.TkinterDnD.Tk()
        except ImportError:
            root = tk.Tk()
        
        app = VideoPeakDetectorGUI(root)
        
        # Handle window closing
        root.protocol("WM_DELETE_WINDOW", app.on_closing)
        
        # Start the GUI
        root.mainloop()
    except Exception as e:
        messagebox.showerror("Error", f"Failed to start GUI: {e}")
        print(f"GUI Error: {e}")


if __name__ == "__main__":
    main()
