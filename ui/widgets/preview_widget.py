"""
Caption preview widget for real-time style visualization.
"""

from typing import Dict, Any
from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QLineEdit, QHBoxLayout
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QPixmap, QImage
from PIL import Image

# Pillow compatibility function
def get_resampling_filter():
    """Get the appropriate resampling filter for the current Pillow version."""
    if hasattr(Image, 'Resampling'):
        return Image.Resampling.LANCZOS
    else:
        return Image.LANCZOS

from config.constants import FINAL_SIZE, SAFE_MARGIN_TOP, SAFE_MARGIN_BOTTOM
from core.text_renderer import text_renderer
from core.utils import clamp, apply_text_case, get_random_bold_color


class CaptionPreviewWidget(QWidget):
    """Widget for previewing caption styles in real-time."""

    preview_text_changed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.preview_text = "Sample Text"
        self.init_ui()

    def init_ui(self):
        """Initialize the user interface."""
        layout = QVBoxLayout(self)

        # Preview label header
        header_label = QLabel("Preview:")
        header_label.setStyleSheet("font-weight: 600; margin-bottom: 8px;")
        layout.addWidget(header_label)

        # Preview display
        self.preview_label = QLabel()
        self.preview_label.setObjectName("PreviewLabel")
        self.preview_label.setFixedSize(270, 480)  # 9:16 aspect ratio
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setStyleSheet("""
            #PreviewLabel { 
                border: 3px solid #007ACC; 
                background-color: #000000; 
                border-radius: 8px;
            }
        """)
        layout.addWidget(self.preview_label, alignment=Qt.AlignmentFlag.AlignCenter)

        # Preview text input
        input_layout = QHBoxLayout()
        input_layout.addWidget(QLabel("Preview Text:"))

        self.line_edit_preview_text = QLineEdit(self.preview_text)
        self.line_edit_preview_text.textChanged.connect(self.on_preview_text_changed)
        input_layout.addWidget(self.line_edit_preview_text)

        layout.addLayout(input_layout)

        # Initialize with default preview
        self.update_preview({})

    def on_preview_text_changed(self, text: str):
        """Handle preview text changes."""
        self.preview_text = text
        self.preview_text_changed.emit(text)

    def update_preview(self, style_settings: Dict[str, Any]):
        """Update the preview with new style settings."""
        try:
            # Get preview text
            preview_text = self.preview_text or "Sample Text"

            # Apply text case transformation
            case_option = style_settings.get('case', 'Default')
            preview_text = apply_text_case(preview_text, case_option)

            # Determine text color
            if style_settings.get('random_colors', False):
                text_color = get_random_bold_color()
            else:
                text_color = style_settings.get('color', '#FFFFFF')

            # Create preview image
            preview_pixmap = self._render_preview_image(preview_text, style_settings, text_color)
            self.preview_label.setPixmap(preview_pixmap)

        except Exception as e:
            # Fallback to simple text if rendering fails
            self.preview_label.setText("Preview\nUnavailable")
            print(f"Preview rendering error: {e}")

    def _render_preview_image(self, text: str, style_settings: Dict[str, Any], text_color: str) -> QPixmap:
        """Render preview image with caption styling."""
        # Create black background at video resolution
        background = Image.new("RGB", FINAL_SIZE, (0, 0, 0))

        # Get style parameters
        font_size = int(style_settings.get('font_size', 110))
        style = style_settings.get('style', 'Bold')
        position = style_settings.get('position', 0.8)

        # Render text with effects
        text_image, visual_height, top_padding = text_renderer.render_text_with_effects(
            text=text,
            font_size=font_size,
            fill=text_color,
            stroke_color="black",
            stroke_width=4,
            padding_lr=10,
            padding_top=10,
            style=style,
        )

        # Calculate position
        vid_width, vid_height = FINAL_SIZE

        # Center horizontally
        x = (vid_width - text_image.width) // 2

        # Position vertically based on position setting
        y_center = int(vid_height * position)
        y_top_visual = y_center - visual_height // 2
        y_top = y_top_visual - top_padding

        # Apply safe margins
        y_top = clamp(y_top, SAFE_MARGIN_TOP, vid_height - SAFE_MARGIN_BOTTOM - text_image.height)

        # Paste text onto background
        background.paste(text_image, (x, y_top), text_image)

        # Scale down to preview size
        preview_width = self.preview_label.width()
        preview_height = self.preview_label.height()
        preview_image = background.resize((preview_width, preview_height), get_resampling_filter())

        # Convert to QPixmap
        qimg = QImage(
            preview_image.tobytes(),
            preview_width,
            preview_height,
            preview_width * 3,
            QImage.Format.Format_RGB888
        )
        return QPixmap.fromImage(qimg)

    def get_preview_text(self) -> str:
        """Get the current preview text."""
        return self.preview_text

    def set_preview_text(self, text: str):
        """Set the preview text."""
        self.preview_text = text
        self.line_edit_preview_text.setText(text)