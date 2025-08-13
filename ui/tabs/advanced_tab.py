"""
Advanced settings tab for video processing and system options.
"""

import platform
import psutil
from typing import Dict, Any
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QGridLayout, QHBoxLayout, QLabel,
    QComboBox, QSpinBox, QDoubleSpinBox, QCheckBox, QGroupBox, QTextEdit
)
from PyQt6.QtCore import pyqtSignal

from config.constants import RESOLUTIONS, QUALITY_PRESETS, CAPTION_GROUPING
from core.utils import check_ffmpeg


class AdvancedTab(QWidget):
    """Advanced settings tab for video processing and system configuration."""

    settings_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_window = parent
        self.init_ui()
        self.connect_signals()
        self.update_system_info()

    def init_ui(self):
        """Initialize the user interface."""
        layout = QVBoxLayout(self)

        # Video Processing Options
        video_group = self.create_video_processing_group()
        layout.addWidget(video_group)

        # Caption Advanced Options
        caption_group = self.create_caption_options_group()
        layout.addWidget(caption_group)

        # System Information
        system_group = self.create_system_info_group()
        layout.addWidget(system_group)

        # Debug Options
        debug_group = self.create_debug_options_group()
        layout.addWidget(debug_group)

        layout.addStretch()

    def create_video_processing_group(self) -> QGroupBox:
        """Create video processing options."""
        group = QGroupBox("🎥 Video Processing")
        layout = QGridLayout(group)

        # Output Resolution
        layout.addWidget(QLabel("Output Resolution:"), 0, 0)
        self.combo_resolution = QComboBox()
        self.combo_resolution.addItems(RESOLUTIONS)
        self.combo_resolution.setToolTip("Select output video resolution")
        layout.addWidget(self.combo_resolution, 0, 1)

        # Frame Rate
        layout.addWidget(QLabel("Frame Rate:"), 1, 0)
        self.spinbox_fps = QSpinBox()
        self.spinbox_fps.setRange(24, 60)
        self.spinbox_fps.setValue(30)
        self.spinbox_fps.setSuffix(" fps")
        self.spinbox_fps.setToolTip("Output video frame rate")
        layout.addWidget(self.spinbox_fps, 1, 1)

        # Encoding Quality
        layout.addWidget(QLabel("Encoding Quality:"), 2, 0)
        self.combo_quality = QComboBox()
        self.combo_quality.addItems(QUALITY_PRESETS)
        self.combo_quality.setCurrentText("Fast")
        self.combo_quality.setToolTip("Encoding speed vs quality tradeoff")
        layout.addWidget(self.combo_quality, 2, 1)

        # Bitrate Control
        layout.addWidget(QLabel("Video Bitrate:"), 3, 0)
        bitrate_layout = QHBoxLayout()

        self.checkbox_auto_bitrate = QCheckBox("Automatic")
        self.checkbox_auto_bitrate.setChecked(True)
        self.checkbox_auto_bitrate.setToolTip("Automatically determine optimal bitrate")
        bitrate_layout.addWidget(self.checkbox_auto_bitrate)

        self.spinbox_bitrate = QSpinBox()
        self.spinbox_bitrate.setRange(1000, 50000)
        self.spinbox_bitrate.setValue(5000)
        self.spinbox_bitrate.setSuffix(" kbps")
        self.spinbox_bitrate.setEnabled(False)
        self.spinbox_bitrate.setToolTip("Custom video bitrate")
        bitrate_layout.addWidget(self.spinbox_bitrate)

        bitrate_layout.addStretch()
        layout.addLayout(bitrate_layout, 3, 1)

        # Audio Settings
        layout.addWidget(QLabel("Audio Quality:"), 4, 0)
        audio_layout = QHBoxLayout()

        self.combo_audio_bitrate = QComboBox()
        self.combo_audio_bitrate.addItems(["128 kbps", "192 kbps", "256 kbps", "320 kbps"])
        self.combo_audio_bitrate.setCurrentText("192 kbps")
        audio_layout.addWidget(self.combo_audio_bitrate)

        self.checkbox_stereo = QCheckBox("Stereo")
        self.checkbox_stereo.setChecked(True)
        audio_layout.addWidget(self.checkbox_stereo)

        audio_layout.addStretch()
        layout.addLayout(audio_layout, 4, 1)

        return group

    def create_caption_options_group(self) -> QGroupBox:
        """Create advanced caption options."""
        group = QGroupBox("📝 Advanced Caption Options")
        layout = QGridLayout(group)

        # Max Caption Duration
        layout.addWidget(QLabel("Max Caption Duration:"), 0, 0)
        self.spinbox_max_duration = QDoubleSpinBox()
        self.spinbox_max_duration.setRange(0.5, 5.0)
        self.spinbox_max_duration.setValue(2.5)
        self.spinbox_max_duration.setSingleStep(0.1)
        self.spinbox_max_duration.setSuffix(" sec")
        self.spinbox_max_duration.setToolTip("Maximum duration for individual captions")
        layout.addWidget(self.spinbox_max_duration, 0, 1)

        # Caption Grouping
        layout.addWidget(QLabel("Caption Grouping:"), 1, 0)
        self.combo_grouping = QComboBox()
        self.combo_grouping.addItems(CAPTION_GROUPING)
        self.combo_grouping.setCurrentText("By Word")
        self.combo_grouping.setToolTip("How to group words into caption blocks")
        layout.addWidget(self.combo_grouping, 1, 1)

        # Word Timing Adjustment
        layout.addWidget(QLabel("Timing Adjustment:"), 2, 0)
        timing_layout = QHBoxLayout()

        self.spinbox_word_gap = QDoubleSpinBox()
        self.spinbox_word_gap.setRange(0.0, 1.0)
        self.spinbox_word_gap.setValue(0.2)
        self.spinbox_word_gap.setSingleStep(0.05)
        self.spinbox_word_gap.setSuffix(" sec gap")
        self.spinbox_word_gap.setToolTip("Maximum gap between words in same caption")
        timing_layout.addWidget(self.spinbox_word_gap)

        timing_layout.addStretch()
        layout.addLayout(timing_layout, 2, 1)

        # Export Options
        layout.addWidget(QLabel("Export Options:"), 3, 0)
        export_layout = QHBoxLayout()

        self.checkbox_export_srt = QCheckBox("Export SRT subtitle file")
        self.checkbox_export_srt.setChecked(True)
        self.checkbox_export_srt.setToolTip("Generate subtitle file alongside video")
        export_layout.addWidget(self.checkbox_export_srt)

        self.checkbox_export_transcript = QCheckBox("Export transcript")
        self.checkbox_export_transcript.setChecked(False)
        self.checkbox_export_transcript.setToolTip("Generate plain text transcript")
        export_layout.addWidget(self.checkbox_export_transcript)

        export_layout.addStretch()
        layout.addLayout(export_layout, 3, 1)

        return group

    def create_system_info_group(self) -> QGroupBox:
        """Create system information display."""
        group = QGroupBox("💻 System Information")
        layout = QVBoxLayout(group)

        self.text_system_info = QTextEdit()
        self.text_system_info.setReadOnly(True)
        self.text_system_info.setMaximumHeight(150)
        self.text_system_info.setStyleSheet("""
            QTextEdit {
                background-color: #2d2d2d;
                border: 1px solid #4a4a4a;
                border-radius: 4px;
                padding: 8px;
                font-family: 'Courier New', monospace;
                font-size: 11px;
            }
        """)
        layout.addWidget(self.text_system_info)

        return group

    def create_debug_options_group(self) -> QGroupBox:
        """Create debug and development options."""
        group = QGroupBox("🔧 Debug Options")
        layout = QGridLayout(group)

        # Verbose Logging
        layout.addWidget(QLabel("Logging Level:"), 0, 0)
        self.combo_log_level = QComboBox()
        self.combo_log_level.addItems(["ERROR", "WARNING", "INFO", "DEBUG"])
        self.combo_log_level.setCurrentText("INFO")
        self.combo_log_level.setToolTip("Set application logging verbosity")
        layout.addWidget(self.combo_log_level, 0, 1)

        # Development Options
        layout.addWidget(QLabel("Development:"), 1, 0)
        dev_layout = QHBoxLayout()

        self.checkbox_keep_temp_files = QCheckBox("Keep temporary files")
        self.checkbox_keep_temp_files.setChecked(False)
        self.checkbox_keep_temp_files.setToolTip("Don't delete temporary files for debugging")
        dev_layout.addWidget(self.checkbox_keep_temp_files)

        self.checkbox_detailed_errors = QCheckBox("Detailed error messages")
        self.checkbox_detailed_errors.setChecked(False)
        self.checkbox_detailed_errors.setToolTip("Show full stack traces in error dialogs")
        dev_layout.addWidget(self.checkbox_detailed_errors)

        dev_layout.addStretch()
        layout.addLayout(dev_layout, 1, 1)

        # Performance Monitoring
        layout.addWidget(QLabel("Performance:"), 2, 0)
        perf_layout = QHBoxLayout()

        self.checkbox_show_fps = QCheckBox("Show processing FPS")
        self.checkbox_show_fps.setChecked(False)
        self.checkbox_show_fps.setToolTip("Display processing frame rate during encoding")
        perf_layout.addWidget(self.checkbox_show_fps)

        self.checkbox_memory_monitoring = QCheckBox("Monitor memory usage")
        self.checkbox_memory_monitoring.setChecked(False)
        self.checkbox_memory_monitoring.setToolTip("Track memory usage during processing")
        perf_layout.addWidget(self.checkbox_memory_monitoring)

        perf_layout.addStretch()
        layout.addLayout(perf_layout, 2, 1)

        return group

    def connect_signals(self):
        """Connect widget signals."""
        # Video processing settings
        self.combo_resolution.currentTextChanged.connect(self.settings_changed.emit)
        self.spinbox_fps.valueChanged.connect(self.settings_changed.emit)
        self.combo_quality.currentTextChanged.connect(self.settings_changed.emit)
        self.checkbox_auto_bitrate.toggled.connect(self.on_auto_bitrate_toggled)
        self.checkbox_auto_bitrate.toggled.connect(self.settings_changed.emit)
        self.spinbox_bitrate.valueChanged.connect(self.settings_changed.emit)
        self.combo_audio_bitrate.currentTextChanged.connect(self.settings_changed.emit)
        self.checkbox_stereo.toggled.connect(self.settings_changed.emit)

        # Caption options
        self.spinbox_max_duration.valueChanged.connect(self.settings_changed.emit)
        self.combo_grouping.currentTextChanged.connect(self.settings_changed.emit)
        self.spinbox_word_gap.valueChanged.connect(self.settings_changed.emit)
        self.checkbox_export_srt.toggled.connect(self.settings_changed.emit)
        self.checkbox_export_transcript.toggled.connect(self.settings_changed.emit)

        # Debug options
        self.combo_log_level.currentTextChanged.connect(self.settings_changed.emit)
        self.checkbox_keep_temp_files.toggled.connect(self.settings_changed.emit)
        self.checkbox_detailed_errors.toggled.connect(self.settings_changed.emit)
        self.checkbox_show_fps.toggled.connect(self.settings_changed.emit)
        self.checkbox_memory_monitoring.toggled.connect(self.settings_changed.emit)

    def on_auto_bitrate_toggled(self, checked: bool):
        """Handle auto bitrate checkbox toggle."""
        self.spinbox_bitrate.setEnabled(not checked)

    def update_system_info(self):
        """Update system information display."""
        try:
            # Gather system information
            system_info = []

            # Basic system info
            system_info.append(f"OS: {platform.system()} {platform.release()}")
            system_info.append(f"Architecture: {platform.machine()}")
            system_info.append(f"Python: {platform.python_version()}")

            # CPU information
            try:
                cpu_count = psutil.cpu_count(logical=True)
                cpu_freq = psutil.cpu_freq()
                system_info.append(f"CPU Cores: {cpu_count}")
                if cpu_freq:
                    system_info.append(f"CPU Frequency: {cpu_freq.current:.0f} MHz")
            except:
                system_info.append("CPU: Information unavailable")

            # Memory information
            try:
                memory = psutil.virtual_memory()
                total_gb = memory.total / (1024**3)
                available_gb = memory.available / (1024**3)
                system_info.append(f"RAM: {total_gb:.1f} GB total, {available_gb:.1f} GB available")
            except:
                system_info.append("RAM: Information unavailable")

            # Disk space
            try:
                disk = psutil.disk_usage('/')
                free_gb = disk.free / (1024**3)
                total_gb = disk.total / (1024**3)
                system_info.append(f"Disk: {free_gb:.1f} GB free of {total_gb:.1f} GB")
            except:
                system_info.append("Disk: Information unavailable")

            # FFmpeg status
            ffmpeg_status = "✅ Available" if check_ffmpeg() else "❌ Not Found"
            system_info.append(f"FFmpeg: {ffmpeg_status}")

            # GPU information (basic)
            try:
                gpu_info = self.get_gpu_info()
                if gpu_info:
                    system_info.append(f"GPU: {gpu_info}")
            except:
                pass

            # Set the information
            self.text_system_info.setPlainText("\n".join(system_info))

        except Exception as e:
            self.text_system_info.setPlainText(f"Could not gather system information: {e}")

    def get_gpu_info(self) -> str:
        """Get basic GPU information."""
        try:
            import subprocess

            if platform.system() == "Windows":
                # Try to get GPU info on Windows
                result = subprocess.run(
                    ["wmic", "path", "win32_VideoController", "get", "name"],
                    capture_output=True, text=True, timeout=5, check=False
                )
                if result and hasattr(result, 'stdout') and result.returncode == 0:
                    lines = result.stdout.strip().split('\n')
                    gpus = [line.strip() for line in lines[1:] if line.strip()]
                    return gpus[0] if gpus else "Unknown"

            elif platform.system() == "Darwin":  # macOS
                # Try to get GPU info on macOS
                result = subprocess.run(
                    ["system_profiler", "SPDisplaysDataType"],
                    capture_output=True, text=True, timeout=5, check=False
                )
                if result and hasattr(result, 'stdout') and result.returncode == 0:
                    # Parse for GPU name (simplified)
                    for line in result.stdout.split('\n'):
                        if 'Chipset Model:' in line:
                            return line.split(':')[1].strip()

            elif platform.system() == "Linux":
                # Try lspci for GPU info
                result = subprocess.run(
                    ["lspci", "-nn"],
                    capture_output=True, text=True, timeout=5, check=False
                )
                if result and hasattr(result, 'stdout') and result.returncode == 0:
                    for line in result.stdout.split('\n'):
                        if 'VGA' in line or 'Display' in line:
                            # Extract GPU name
                            parts = line.split(': ')
                            if len(parts) > 1:
                                return parts[1].split(' [')[0]

        except Exception:
            pass

        return "Detection failed"

    def get_settings(self) -> Dict[str, Any]:
        """Get all settings from this tab."""
        return {
            # Video processing
            "output_resolution": self.combo_resolution.currentText(),
            "fps": int(self.spinbox_fps.value()),
            "encoding_quality": self.combo_quality.currentText(),
            "auto_bitrate": self.checkbox_auto_bitrate.isChecked(),
            "video_bitrate": int(self.spinbox_bitrate.value()),
            "audio_bitrate": self.combo_audio_bitrate.currentText(),
            "stereo_audio": self.checkbox_stereo.isChecked(),

            # Caption options
            "max_caption_duration": float(self.spinbox_max_duration.value()),
            "caption_grouping": self.combo_grouping.currentText(),
            "word_gap_threshold": float(self.spinbox_word_gap.value()),
            "export_srt": self.checkbox_export_srt.isChecked(),
            "export_transcript": self.checkbox_export_transcript.isChecked(),

            # Debug options
            "log_level": self.combo_log_level.currentText(),
            "keep_temp_files": self.checkbox_keep_temp_files.isChecked(),
            "detailed_errors": self.checkbox_detailed_errors.isChecked(),
            "show_processing_fps": self.checkbox_show_fps.isChecked(),
            "monitor_memory": self.checkbox_memory_monitoring.isChecked(),
        }

    def apply_settings(self, settings: Dict[str, Any]):
        """Apply settings to this tab."""
        # Video processing
        resolution = settings.get("output_resolution", "1080x1920 (Full HD)")
        if resolution in RESOLUTIONS:
            self.combo_resolution.setCurrentText(resolution)

        self.spinbox_fps.setValue(settings.get("fps", 30))

        quality = settings.get("encoding_quality", "Fast")
        if quality in QUALITY_PRESETS:
            self.combo_quality.setCurrentText(quality)

        self.checkbox_auto_bitrate.setChecked(settings.get("auto_bitrate", True))
        self.spinbox_bitrate.setValue(settings.get("video_bitrate", 5000))

        audio_bitrate = settings.get("audio_bitrate", "192 kbps")
        index = self.combo_audio_bitrate.findText(audio_bitrate)
        if index >= 0:
            self.combo_audio_bitrate.setCurrentIndex(index)

        self.checkbox_stereo.setChecked(settings.get("stereo_audio", True))

        # Caption options
        self.spinbox_max_duration.setValue(settings.get("max_caption_duration", 2.5))

        grouping = settings.get("caption_grouping", "By Word")
        if grouping in CAPTION_GROUPING:
            self.combo_grouping.setCurrentText(grouping)

        self.spinbox_word_gap.setValue(settings.get("word_gap_threshold", 0.2))
        self.checkbox_export_srt.setChecked(settings.get("export_srt", True))
        self.checkbox_export_transcript.setChecked(settings.get("export_transcript", False))

        # Debug options
        log_level = settings.get("log_level", "INFO")
        index = self.combo_log_level.findText(log_level)
        if index >= 0:
            self.combo_log_level.setCurrentIndex(index)

        self.checkbox_keep_temp_files.setChecked(settings.get("keep_temp_files", False))
        self.checkbox_detailed_errors.setChecked(settings.get("detailed_errors", False))
        self.checkbox_show_fps.setChecked(settings.get("show_processing_fps", False))
        self.checkbox_memory_monitoring.setChecked(settings.get("monitor_memory", False))