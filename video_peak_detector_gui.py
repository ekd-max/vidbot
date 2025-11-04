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
from video_peak_detector import VideoPeakDetector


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
        
        # Advanced settings button
        ttk.Button(settings_frame, text="🔧 Advanced Settings", command=self.open_advanced_settings).grid(row=2, column=0, columnspan=2, pady=(15, 0))
    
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
        settings_window.geometry("500x400")
        settings_window.resizable(False, False)
        
        # Make window modal
        settings_window.transient(self.root)
        settings_window.grab_set()
        
        # Center the window
        settings_window.geometry("+%d+%d" % (
            self.root.winfo_rootx() + 50,
            self.root.winfo_rooty() + 50
        ))
        
        # Create settings content
        self.create_advanced_settings_content(settings_window)
    
    def create_advanced_settings_content(self, parent):
        """Create advanced settings content."""
        main_frame = ttk.Frame(parent, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Peak Detection Settings
        detection_frame = ttk.LabelFrame(main_frame, text="Peak Detection", padding="10")
        detection_frame.pack(fill=tk.X, pady=(0, 15))
        
        # Audio weight
        ttk.Label(detection_frame, text="Audio Weight:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.audio_weight = tk.DoubleVar(value=0.7)
        ttk.Scale(detection_frame, from_=0.0, to=1.0, variable=self.audio_weight, orient=tk.HORIZONTAL).grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(10, 0))
        ttk.Label(detection_frame, text="0.7").grid(row=0, column=2, padx=(5, 0))
        
        # Visual weight
        ttk.Label(detection_frame, text="Visual Weight:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.visual_weight = tk.DoubleVar(value=0.3)
        ttk.Scale(detection_frame, from_=0.0, to=1.0, variable=self.visual_weight, orient=tk.HORIZONTAL).grid(row=1, column=1, sticky=(tk.W, tk.E), padx=(10, 0))
        ttk.Label(detection_frame, text="0.3").grid(row=1, column=2, padx=(5, 0))
        
        # Min peak height
        ttk.Label(detection_frame, text="Min Peak Height (%):").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.min_peak_height = tk.IntVar(value=70)
        ttk.Scale(detection_frame, from_=50, to=95, variable=self.min_peak_height, orient=tk.HORIZONTAL).grid(row=2, column=1, sticky=(tk.W, tk.E), padx=(10, 0))
        ttk.Label(detection_frame, text="70%").grid(row=2, column=2, padx=(5, 0))
        
        # Video Processing Settings
        video_frame = ttk.LabelFrame(main_frame, text="Video Processing", padding="10")
        video_frame.pack(fill=tk.X, pady=(0, 15))
        
        # Max resolution
        ttk.Label(video_frame, text="Max Resolution:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.max_resolution = tk.StringVar(value="720")
        resolution_combo = ttk.Combobox(video_frame, textvariable=self.max_resolution, values=["480", "720", "1080"], state="readonly")
        resolution_combo.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=(10, 0))
        
        # Clip duration
        ttk.Label(video_frame, text="Clip Duration (seconds):").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.clip_duration = tk.IntVar(value=30)
        ttk.Scale(video_frame, from_=15, to=60, variable=self.clip_duration, orient=tk.HORIZONTAL).grid(row=1, column=1, sticky=(tk.W, tk.E), padx=(10, 0))
        ttk.Label(video_frame, text="30s").grid(row=1, column=2, padx=(5, 0))
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(15, 0))
        
        ttk.Button(button_frame, text="Save Settings", command=lambda: self.save_advanced_settings(parent)).pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(button_frame, text="Reset to Defaults", command=self.reset_advanced_settings).pack(side=tk.RIGHT)
    
    def save_advanced_settings(self, parent):
        """Save advanced settings."""
        settings = {
            "audio_weight": self.audio_weight.get(),
            "visual_weight": self.visual_weight.get(),
            "min_peak_height": self.min_peak_height.get(),
            "max_resolution": int(self.max_resolution.get()),
            "clip_duration": self.clip_duration.get()
        }
        
        with open("gui_settings.json", "w") as f:
            json.dump(settings, f, indent=2)
        
        self.log_output(" Advanced settings saved", "success")
        parent.destroy()
    
    def reset_advanced_settings(self):
        """Reset advanced settings to defaults."""
        self.audio_weight.set(0.7)
        self.visual_weight.set(0.3)
        self.min_peak_height.set(70)
        self.max_resolution.set("720")
        self.clip_duration.set(30)
    
    def process_video(self):
        """Process video in a separate thread."""
        print("DEBUG: process_video() method called")
        import traceback
        traceback.print_stack(limit=5)

        video_input = self.video_path.get().strip()
        print(f"DEBUG: video_input = '{video_input}'")
        if not video_input:
            messagebox.showerror("Error", "Please select a video file or enter a YouTube URL")
            return

        # Additional validation
        if not (video_input.startswith(('http://', 'https://')) or os.path.exists(video_input)):
            messagebox.showerror("Error", f"Invalid input: {video_input}\nPlease enter a valid YouTube URL or select an existing video file.")
            return
        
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
            print(f"DEBUG: Processing video input: '{video_input}'")
            if not video_input:
                self.log_output("[ERROR] No video input provided", "error")
                return

            if not (video_input.startswith(('http://', 'https://')) or os.path.exists(video_input)):
                self.log_output(f"[ERROR] Invalid input: {video_input}", "error")
                return

            self.log_output(" Starting video processing...", "info")
            self.update_progress(0, "Initializing...")
            
            # Create detector
            self.detector = VideoPeakDetector(self.output_dir.get())
            
            # Process video
            self.update_progress(20, "Downloading/loading video...")
            clips = self.detector.process_video(self.video_path.get(), self.max_clips.get())
            
            if clips:
                self.update_progress(100, f"Successfully created {len(clips)} clips!")
                self.log_output(f"[OK] Processing complete! Created {len(clips)} clips:", "success")
                for i, clip in enumerate(clips, 1):
                    self.log_output(f"  {i}. {os.path.basename(clip)}", "success")
            else:
                self.update_progress(100, "No clips were created")
                self.log_output("[WARNING] No peak moments detected in the video", "warning")
            
        except Exception as e:
            self.log_output(f"[ERROR] Error: {str(e)}", "error")
            self.update_progress(0, f"Error: {str(e)}")
        finally:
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
        self.status_label.config(text="Ready")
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
            self.status_label.config(text="Processing...")
        else:
            self.process_btn.config(state='normal')
            self.stop_btn.config(state='disabled')
            self.status_label.config(text="Ready")
    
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
        """Load saved settings."""
        try:
            if os.path.exists("gui_settings.json"):
                with open("gui_settings.json", "r") as f:
                    settings = json.load(f)
                
                self.audio_weight = tk.DoubleVar(value=settings.get("audio_weight", 0.7))
                self.visual_weight = tk.DoubleVar(value=settings.get("visual_weight", 0.3))
                self.min_peak_height = tk.IntVar(value=settings.get("min_peak_height", 70))
                self.max_resolution = tk.StringVar(value=str(settings.get("max_resolution", 720)))
                self.clip_duration = tk.IntVar(value=settings.get("clip_duration", 30))
        except Exception as e:
            self.log_output(f"[WARNING] Could not load settings: {e}", "warning")
    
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
