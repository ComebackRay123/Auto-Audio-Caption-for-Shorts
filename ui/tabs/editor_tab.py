"""
Main editor tab containing script generation, video input, and caption styling.
"""

import os
from typing import Dict, Any
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QTextEdit,
    QFileDialog, QLineEdit, QComboBox, QGroupBox, QSplitter, QFrame,
    QSlider, QCheckBox, QSpinBox, QColorDialog
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QPixmap, QImage, QColor

from config.constants import (
    DEFAULT_SCRIPT_TEXT, SCRIPT_LENGTHS, SCRIPT_STYLES, TEXT_CASE_OPTIONS,
    CAPTION_STYLES, ANIMATION_STYLES, PRESET_COLORS, FINAL_SIZE
)
from ui.widgets.preview_widget import CaptionPreviewWidget
from ui.widgets.script_editor import ScriptEditorWidget
from core.utils import get_video_info, format_duration, count_words, get_output_filename, ensure_directory_exists


class EditorTab(QWidget):
    """Main editor tab for the video editor application."""

    # Signals
    script_generation_requested = pyqtSignal(str, str, str)  # prompt, style, length
    video_generation_requested = pyqtSignal(str, str, str, dict, dict)  # video_path, script, output_path, caption_style, video_settings
    api_test_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_window = parent
        self.input_video_path = ""
        self.current_text_color = "#FFFFFF"

        self.init_ui()
        self.connect_signals()

    def init_ui(self):
        """Initialize the user interface."""
        # Main splitter for left and right panels
        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        layout = QHBoxLayout(self)
        layout.addWidget(main_splitter)

        # Create left and right panels
        left_panel = self.create_left_panel()
        right_panel = self.create_right_panel()

        main_splitter.addWidget(left_panel)
        main_splitter.addWidget(right_panel)
        main_splitter.setSizes([500, 600])

    def create_left_panel(self) -> QWidget:
        """Create the left panel with AI generation and video input."""
        panel = QWidget()
        layout = QVBoxLayout(panel)

        # AI Script Generation Group
        ai_group = self.create_ai_generation_group()
        layout.addWidget(ai_group)

        # Video Input Group
        video_group = self.create_video_input_group()
        layout.addWidget(video_group)

        # Script Editor
        self.script_editor = ScriptEditorWidget()
        layout.addWidget(self.script_editor)

        return panel

    def create_right_panel(self) -> QWidget:
        """Create the right panel with styling and generation controls."""
        panel = QWidget()
        layout = QVBoxLayout(panel)

        # Caption Styling & Preview Group
        style_group = self.create_caption_styling_group()
        layout.addWidget(style_group)

        # Generation Controls
        gen_group = self.create_generation_controls_group()
        layout.addWidget(gen_group)

        return panel

    def create_ai_generation_group(self) -> QGroupBox:
        """Create AI script generation controls."""
        group = QGroupBox("🤖 AI Script Generation")
        layout = QVBoxLayout(group)

        # Script parameters
        params_layout = QHBoxLayout()

        # Target length
        params_layout.addWidget(QLabel("Length:"))
        self.combo_script_length = QComboBox()
        self.combo_script_length.addItems(SCRIPT_LENGTHS)
        params_layout.addWidget(self.combo_script_length)

        # Style
        params_layout.addWidget(QLabel("Style:"))
        self.combo_script_style = QComboBox()
        self.combo_script_style.addItems(SCRIPT_STYLES)
        params_layout.addWidget(self.combo_script_style)

        layout.addLayout(params_layout)

        # Prompt input
        layout.addWidget(QLabel("Enter a prompt to generate a script:"))
        self.line_edit_prompt = QLineEdit()
        self.line_edit_prompt.setPlaceholderText(
            "e.g., 'Create an engaging video about space exploration with surprising facts'"
        )
        layout.addWidget(self.line_edit_prompt)

        # Generate button
        self.button_generate_script = QPushButton("🚀 Generate Script with AI")
        self.button_generate_script.setObjectName("GenerateButton")
        layout.addWidget(self.button_generate_script)

        return group

    def create_video_input_group(self) -> QGroupBox:
        """Create video input controls."""
        group = QGroupBox("📁 Video Input")
        layout = QVBoxLayout(group)

        # Select video button
        self.button_select_video = QPushButton("📂 Select Video File")
        layout.addWidget(self.button_select_video)

        # Video path display
        self.label_video_path = QLabel("No video selected")
        self.label_video_path.setStyleSheet("color: #888888; font-style: italic;")
        layout.addWidget(self.label_video_path)

        # Video info display
        self.label_video_info = QLabel("")
        self.label_video_info.setStyleSheet("color: #cccccc; font-size: 11px;")
        layout.addWidget(self.label_video_info)

        return group

    def create_caption_styling_group(self) -> QGroupBox:
        """Create caption styling and preview controls."""
        group = QGroupBox("🎨 Caption Styling & Preview")
        layout = QHBoxLayout(group)

        # Style controls
        controls_frame = self.create_style_controls()
        layout.addWidget(controls_frame)

        # Preview widget
        self.preview_widget = CaptionPreviewWidget()
        layout.addWidget(self.preview_widget)

        return group

    def create_style_controls(self) -> QFrame:
        """Create caption style control widgets."""
        frame = QFrame()
        layout = QVBoxLayout(frame)

        # Position control
        pos_layout = QHBoxLayout()
        pos_layout.addWidget(QLabel("Vertical Position:"))
        self.label_position_value = QLabel("80%")
        pos_layout.addWidget(self.label_position_value)
        layout.addLayout(pos_layout)

        self.slider_position = QSlider(Qt.Orientation.Horizontal)
        self.slider_position.setRange(10, 90)
        self.slider_position.setValue(80)
        layout.addWidget(self.slider_position)

        # Font size
        font_layout = QHBoxLayout()
        font_layout.addWidget(QLabel("Font Size:"))
        self.spinbox_fontsize = QSpinBox()
        self.spinbox_fontsize.setRange(24, 200)
        self.spinbox_fontsize.setValue(110)
        self.spinbox_fontsize.setSuffix("px")
        font_layout.addWidget(self.spinbox_fontsize)
        layout.addLayout(font_layout)

        # Text case
        layout.addWidget(QLabel("Text Case:"))
        self.combo_case = QComboBox()
        self.combo_case.addItems(TEXT_CASE_OPTIONS)
        layout.addWidget(self.combo_case)

        # Caption style
        layout.addWidget(QLabel("Caption Style:"))
        self.combo_caption_style = QComboBox()
        self.combo_caption_style.addItems(CAPTION_STYLES)
        layout.addWidget(self.combo_caption_style)

        # Text color
        color_layout = QHBoxLayout()
        color_layout.addWidget(QLabel("Text Color:"))
        self.button_text_color = QPushButton()
        self.button_text_color.setFixedSize(30, 25)
        self.update_color_button()
        color_layout.addWidget(self.button_text_color)
        color_layout.addStretch()
        layout.addLayout(color_layout)

        # Animation style
        layout.addWidget(QLabel("Animation:"))
        self.combo_animation = QComboBox()
        self.combo_animation.addItems(ANIMATION_STYLES)
        layout.addWidget(self.combo_animation)

        # Random colors checkbox
        self.checkbox_random_colors = QCheckBox("Use Random Colors")
        self.checkbox_random_colors.setChecked(True)
        layout.addWidget(self.checkbox_random_colors)

        layout.addStretch()
        return frame

    def create_generation_controls_group(self) -> QGroupBox:
        """Create video generation controls."""
        group = QGroupBox("⚡ Video Generation")
        layout = QVBoxLayout(group)

        # Performance options
        perf_layout = QHBoxLayout()
        self.checkbox_gpu = QCheckBox("Use GPU Acceleration")
        self.checkbox_gpu.setChecked(True)
        self.checkbox_fast_encode = QCheckBox("Fast Encoding")
        self.checkbox_fast_encode.setChecked(True)
        perf_layout.addWidget(self.checkbox_gpu)
        perf_layout.addWidget(self.checkbox_fast_encode)
        layout.addLayout(perf_layout)

        # Output folder selection
        folder_layout = QHBoxLayout()
        folder_layout.addWidget(QLabel("Output Folder:"))
        self.line_edit_output_folder = QLineEdit()
        self.line_edit_output_folder.setReadOnly(True)
        self.line_edit_output_folder.setPlaceholderText("Select output folder...")
        folder_layout.addWidget(self.line_edit_output_folder)

        self.button_select_folder = QPushButton("Browse...")
        folder_layout.addWidget(self.button_select_folder)
        layout.addLayout(folder_layout)

        # Generation button
        self.button_generate_video = QPushButton("🎬 Generate Video")
        self.button_generate_video.setObjectName("GenerateButton")
        self.button_generate_video.setFixedHeight(50)
        layout.addWidget(self.button_generate_video)

        return group

    def connect_signals(self):
        """Connect widget signals to handlers."""
        # AI generation
        self.button_generate_script.clicked.connect(self.on_generate_script_clicked)

        # Video input
        self.button_select_video.clicked.connect(self.select_video_file)

        # Caption styling
        self.slider_position.valueChanged.connect(self.update_position_label)
        self.slider_position.valueChanged.connect(self.update_preview)
        self.spinbox_fontsize.valueChanged.connect(self.update_preview)
        self.combo_case.currentTextChanged.connect(self.update_preview)
        self.combo_caption_style.currentTextChanged.connect(self.update_preview)
        self.combo_animation.currentTextChanged.connect(self.update_preview)
        self.checkbox_random_colors.toggled.connect(self.update_preview)
        self.button_text_color.clicked.connect(self.choose_text_color)

        # Preview
        self.preview_widget.preview_text_changed.connect(self.update_preview)

        # Output folder
        self.button_select_folder.clicked.connect(self.select_output_folder)

        # Video generation
        self.button_generate_video.clicked.connect(self.on_generate_video_clicked)

    # Event Handlers
    def on_generate_script_clicked(self):
        """Handle script generation button click."""
        prompt = self.line_edit_prompt.text().strip()
        style = self.combo_script_style.currentText().lower()
        length = self.combo_script_length.currentText()

        if not prompt:
            if self.parent_window:
                self.parent_window.show_error("Please enter a prompt for script generation.")
            return

        self.script_generation_requested.emit(prompt, style, length)

    def on_generate_video_clicked(self):
        """Handle video generation button click."""
        # Validate inputs
        if not self.input_video_path:
            if self.parent_window:
                self.parent_window.show_error("Please select a video file.")
            return

        script_text = self.script_editor.get_script_text().strip()
        if not script_text:
            if self.parent_window:
                self.parent_window.show_error("Please enter or generate a script.")
            return

        output_folder = self.line_edit_output_folder.text().strip()
        if not output_folder:
            if self.parent_window:
                self.parent_window.show_error("Please select an output folder.")
            return

        # Ensure output folder exists
        if not ensure_directory_exists(output_folder):
            if self.parent_window:
                self.parent_window.show_error("Could not create output folder.")
            return

        # Generate output path
        output_path = get_output_filename("video_output", output_folder, True)

        # Get caption style settings
        caption_style = self.get_caption_style_settings()

        # Get video settings
        video_settings = {
            "use_gpu": self.checkbox_gpu.isChecked(),
            "fast_encode": self.checkbox_fast_encode.isChecked()
        }

        self.video_generation_requested.emit(
            self.input_video_path, script_text, output_path, caption_style, video_settings
        )

    def select_video_file(self):
        """Open file dialog to select video file."""
        path, _ = QFileDialog.getOpenFileName(
            self, "Select a Video File", "",
            "Video Files (*.mp4 *.mov *.avi *.mkv *.wmv *.flv);;All Files (*)"
        )
        if path:
            self.set_video_path(path)

    def select_output_folder(self):
        """Open dialog to select output folder."""
        folder = QFileDialog.getExistingDirectory(self, "Select Output Folder")
        if folder:
            self.line_edit_output_folder.setText(folder)

    def choose_text_color(self):
        """Open color dialog to choose text color."""
        color = QColorDialog.getColor(QColor(self.current_text_color), self, "Choose Text Color")
        if color.isValid():
            self.current_text_color = color.name()
            self.update_color_button()
            self.update_preview()

    def update_color_button(self):
        """Update the color button appearance."""
        self.button_text_color.setStyleSheet(
            f"background-color: {self.current_text_color}; "
            f"border: 2px solid #555555; border-radius: 4px;"
        )

    def update_position_label(self, value):
        """Update position label with current slider value."""
        self.label_position_value.setText(f"{value}%")

    def update_preview(self):
        """Update the caption preview."""
        if hasattr(self, 'preview_widget'):
            style_settings = self.get_caption_style_settings()
            self.preview_widget.update_preview(style_settings)

    # Settings Management
    def get_caption_style_settings(self) -> Dict[str, Any]:
        """Get current caption style settings."""
        from core.utils import get_random_bold_color

        return {
            'position': self.slider_position.value() / 100.0,
            'case': self.combo_case.currentText(),
            'font_size': int(self.spinbox_fontsize.value()),
            'style': self.combo_caption_style.currentText(),
            'color': get_random_bold_color() if self.checkbox_random_colors.isChecked() else self.current_text_color,
            'animation': self.combo_animation.currentText(),
            'random_colors': self.checkbox_random_colors.isChecked()
        }

    def get_settings(self) -> Dict[str, Any]:
        """Get all settings from this tab."""
        return {
            # Video input
            "video_path": self.input_video_path,

            # Script settings
            "script_text": self.script_editor.get_script_text(),
            "last_prompt": self.line_edit_prompt.text(),
            "script_length": self.combo_script_length.currentText(),
            "script_style": self.combo_script_style.currentText(),

            # Caption styling
            "caption_position_percent": self.slider_position.value(),
            "caption_font_size": int(self.spinbox_fontsize.value()),
            "caption_case": self.combo_case.currentText(),
            "caption_style": self.combo_caption_style.currentText(),
            "animation_style": self.combo_animation.currentText(),
            "text_color": self.current_text_color,
            "random_colors": self.checkbox_random_colors.isChecked(),

            # Output settings
            "output_folder": self.line_edit_output_folder.text(),

            # Performance settings
            "use_gpu": self.checkbox_gpu.isChecked(),
            "fast_encode": self.checkbox_fast_encode.isChecked(),

            # Preview
            "preview_text": self.preview_widget.get_preview_text() if hasattr(self, 'preview_widget') else "Sample Text",
        }

    def apply_settings(self, settings: Dict[str, Any]):
        """Apply settings to this tab."""
        # Video input
        video_path = settings.get("video_path", "")
        if video_path and os.path.exists(video_path):
            self.set_video_path(video_path)

        # Script settings
        self.script_editor.set_script_text(settings.get("script_text", DEFAULT_SCRIPT_TEXT))
        self.line_edit_prompt.setText(settings.get("last_prompt", ""))

        # Set combo box selections safely
        self._set_combo_text(self.combo_script_length, settings.get("script_length", "60 seconds"))
        self._set_combo_text(self.combo_script_style, settings.get("script_style", "Conversational"))
        self._set_combo_text(self.combo_case, settings.get("caption_case", "Default"))
        self._set_combo_text(self.combo_caption_style, settings.get("caption_style", "Bold"))
        self._set_combo_text(self.combo_animation, settings.get("animation_style", "None"))

        # Caption styling
        self.slider_position.setValue(settings.get("caption_position_percent", 80))
        self.spinbox_fontsize.setValue(settings.get("caption_font_size", 110))
        self.current_text_color = settings.get("text_color", "#FFFFFF")
        self.update_color_button()
        self.checkbox_random_colors.setChecked(settings.get("random_colors", True))

        # Output settings
        self.line_edit_output_folder.setText(settings.get("output_folder", ""))

        # Performance settings
        self.checkbox_gpu.setChecked(settings.get("use_gpu", True))
        self.checkbox_fast_encode.setChecked(settings.get("fast_encode", True))

        # Preview
        if hasattr(self, 'preview_widget'):
            self.preview_widget.set_preview_text(settings.get("preview_text", "Sample Text"))
            self.update_preview()

    def _set_combo_text(self, combo: QComboBox, text: str):
        """Safely set combo box text."""
        index = combo.findText(text)
        if index >= 0:
            combo.setCurrentIndex(index)

    # Public Interface
    def set_video_path(self, path: str):
        """Set the video file path and update UI."""
        # Handle empty or invalid paths
        if not path or not path.strip():
            return

        # Validate the video file first
        from core.video_processor import validate_video_file

        if not validate_video_file(path):
            self.label_video_path.setText("Invalid video file")
            self.label_video_path.setStyleSheet("color: #ff4444; font-weight: 500;")
            self.label_video_info.setText("Could not read video file - it may be corrupted or in an unsupported format")
            if self.parent_window:
                self.parent_window.show_error("The selected video file appears to be corrupted or in an unsupported format.")
            return

        self.input_video_path = path
        filename = os.path.basename(path)
        self.label_video_path.setText(filename)
        self.label_video_path.setStyleSheet("color: #ffffff; font-weight: 500;")

        # Get and display video info
        video_info = get_video_info(path)
        if "error" in video_info:
            self.label_video_info.setText(f"Warning: {video_info['error']}")
        else:
            duration_str = format_duration(video_info.get("duration", 0))
            size = video_info.get("size", (0, 0))
            fps = video_info.get("fps", 0)
            self.label_video_info.setText(
                f"Duration: {duration_str} | Size: {size[0]}x{size[1]} | FPS: {fps:.1f}"
            )

    def set_generated_script(self, script: str):
        """Set the generated script text."""
        self.script_editor.set_script_text(script)

    def set_script_generation_state(self, processing: bool):
        """Update UI state during script generation."""
        self.button_generate_script.setEnabled(not processing)
        if processing:
            self.button_generate_script.setText("🔄 Generating Script...")
        else:
            self.button_generate_script.setText("🚀 Generate Script with AI")

    def set_video_generation_state(self, processing: bool):
        """Update UI state during video generation."""
        self.button_generate_video.setEnabled(not processing)
        if processing:
            self.button_generate_video.setText("🎬 Processing Video...")
        else:
            self.button_generate_video.setText("🎬 Generate Video")