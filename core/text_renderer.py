"""
Text rendering and effects for video captions.
"""

import os
from typing import Tuple, Optional
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import ImageClip

# Pillow 10+ compatibility - use the most compatible resampling method
def get_resampling_filter():
    """Get the appropriate resampling filter for the current Pillow version."""
    if hasattr(Image, 'Resampling'):
        return Image.Resampling.LANCZOS
    else:
        return Image.LANCZOS  # Fallback for older versions


class TextRenderer:
    """Handles text rendering with various effects and styles."""

    def __init__(self):
        self._font_cache = {}

    def load_font(self, size: int) -> Tuple[ImageFont.ImageFont, bool]:
        """Load a scalable font with fallback to default."""
        if size in self._font_cache:
            return self._font_cache[size]

        font_candidates = [
            # Linux
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            # Windows
            "C:/Windows/Fonts/arialbd.ttf",
            "C:/Windows/Fonts/calibrib.ttf",
            # macOS
            "/Library/Fonts/Arial Bold.ttf",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/System/Library/Fonts/Supplemental/Helvetica.ttc",
        ]

        for font_path in font_candidates:
            if os.path.exists(font_path):
                try:
                    font = ImageFont.truetype(font_path, size=size)
                    self._font_cache[size] = (font, True)
                    return font, True
                except Exception:
                    continue

        # Fallback to default
        try:
            font = ImageFont.truetype("DejaVuSans-Bold.ttf", size=size)
            self._font_cache[size] = (font, True)
            return font, True
        except Exception:
            font = ImageFont.load_default()
            self._font_cache[size] = (font, False)
            return font, False

    def render_text_with_effects(
        self,
        text: str,
        font_size: int = 110,
        fill: str = "#FFFFFF",
        stroke_color: str = "black",
        stroke_width: int = 4,
        padding_lr: int = 10,
        padding_top: int = 10,
        style: str = "Bold",
        shadow_offset: int = 3,
        glow_radius: int = 5,
    ) -> Tuple[Image.Image, int, int]:
        """Render text with various visual effects."""

        font, is_scalable = self.load_font(font_size)

        # Create temporary image to measure text
        temp_img = Image.new("RGBA", (1, 1), (0, 0, 0, 0))
        temp_draw = ImageDraw.Draw(temp_img)
        bbox = temp_draw.textbbox((0, 0), text, font=font, stroke_width=stroke_width)

        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]

        # Get font metrics
        try:
            ascent, descent = font.getmetrics()
        except Exception:
            ascent, descent = (text_height, int(font_size * 0.25))

        # Calculate canvas size with padding for effects
        extra_padding = max(stroke_width, shadow_offset, glow_radius) * 2
        extra_bottom = descent + extra_padding

        canvas_width = text_width + padding_lr * 2 + extra_padding
        canvas_height = text_height + padding_top + extra_bottom + extra_padding

        # Create main canvas
        canvas = Image.new("RGBA", (canvas_width, canvas_height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(canvas)

        # Calculate text position
        text_x = padding_lr - bbox[0] + extra_padding // 2
        text_y = padding_top - bbox[1] + extra_padding // 2

        # Apply effects based on style
        if style == "Shadow":
            self._draw_shadow(draw, text, font, text_x, text_y, shadow_offset, fill)
        elif style == "Glow":
            self._draw_glow(draw, text, font, text_x, text_y, glow_radius, fill)
        elif style == "Outline":
            self._draw_outline(draw, text, font, text_x, text_y, fill, stroke_color, stroke_width)
        else:  # Bold (default)
            self._draw_bold(draw, text, font, text_x, text_y, fill, stroke_color, stroke_width)

        # Scale up if using default font to approximate size
        if not is_scalable:
            scale_factor = max(1, int(font_size / 12))
            new_size = (
                max(1, canvas.width * scale_factor),
                max(1, canvas.height * scale_factor)
            )
            canvas = canvas.resize(new_size, get_resampling_filter())
            text_height *= scale_factor
            padding_top *= scale_factor

        visual_height = text_height
        top_padding = padding_top + extra_padding // 2

        return canvas, visual_height, top_padding

    def _draw_shadow(self, draw: ImageDraw.Draw, text: str, font: ImageFont.ImageFont,
                    x: int, y: int, shadow_offset: int, fill: str) -> None:
        """Draw text with shadow effect."""
        # Draw shadow first
        shadow_x = x + shadow_offset
        shadow_y = y + shadow_offset
        draw.text((shadow_x, shadow_y), text, font=font, fill="black")

        # Draw main text
        draw.text((x, y), text, font=font, fill=fill)

    def _draw_glow(self, draw: ImageDraw.Draw, text: str, font: ImageFont.ImageFont,
                  x: int, y: int, glow_radius: int, fill: str) -> None:
        """Draw text with glow effect."""
        # Create glow layers
        for offset in range(glow_radius, 0, -1):
            alpha = int(255 * (1 - offset / glow_radius) * 0.3)
            try:
                from PIL import ImageColor
                glow_color = (*ImageColor.getrgb(fill), alpha)
            except:
                glow_color = (255, 255, 255, alpha)

            # Draw glow in multiple directions
            for dx in range(-offset, offset + 1):
                for dy in range(-offset, offset + 1):
                    if dx * dx + dy * dy <= offset * offset:
                        draw.text((x + dx, y + dy), text, font=font, fill=glow_color)

        # Draw main text
        draw.text((x, y), text, font=font, fill=fill)

    def _draw_outline(self, draw: ImageDraw.Draw, text: str, font: ImageFont.ImageFont,
                     x: int, y: int, fill: str, stroke_color: str, stroke_width: int) -> None:
        """Draw text with outline."""
        draw.text((x, y), text, font=font, fill=fill,
                 stroke_width=stroke_width, stroke_fill=stroke_color)

    def _draw_bold(self, draw: ImageDraw.Draw, text: str, font: ImageFont.ImageFont,
                  x: int, y: int, fill: str, stroke_color: str, stroke_width: int) -> None:
        """Draw bold text (same as outline for now)."""
        draw.text((x, y), text, font=font, fill=fill,
                 stroke_width=stroke_width, stroke_fill=stroke_color)

    def create_text_clip(self, text_image: Image.Image, start_time: float,
                        duration: float, position: Tuple) -> ImageClip:
        """Convert PIL Image to MoviePy ImageClip."""
        if text_image is None:
            raise ValueError("Text image is None")

        if duration <= 0:
            raise ValueError(f"Invalid duration: {duration}")

        try:
            # Convert PIL Image to numpy array
            img_array = np.array(text_image)

            if img_array is None or img_array.size == 0:
                raise ValueError("Image array is empty")

            # Create ImageClip
            clip = ImageClip(img_array, ismask=False)

            if clip is None:
                raise ValueError("ImageClip creation failed")

            clip = clip.set_start(start_time).set_duration(duration)
            clip = clip.set_position(position)

            # Validate the final clip
            if not hasattr(clip, 'duration') or clip.duration is None:
                raise ValueError("Created clip has invalid duration")

            return clip

        except Exception as e:
            raise ValueError(f"Failed to create text clip: {str(e)}")


# Global instance for easy access
text_renderer = TextRenderer()