"""
Settings management for the video editor application.
"""

import json
import os
from typing import Dict, Any
from .constants import CONFIG_FILE, DEFAULT_SCRIPT_TEXT


class SettingsManager:
    """Manages application settings persistence."""

    def __init__(self):
        self.default_settings = {
            # API settings
            "deepgram_api_key": "",
            "openai_api_key": "",
            "output_folder": "",

            # Model selections
            "deepgram_model": "aura-2-asteria-en",
            "openai_model": "gpt-4o-mini",

            # Content
            "video_path": "",
            "script_text": DEFAULT_SCRIPT_TEXT,
            "last_prompt": "",

            # Caption styling
            "caption_position_percent": 80,
            "caption_font_size": 110,
            "caption_case": "Default",
            "caption_style": "Bold",
            "animation_style": "None",
            "text_color": "#FFFFFF",

            # Preferences
            "random_colors": True,
            "use_gpu": True,
            "fast_encode": True,
            "auto_timestamp": True,
            "preview_text": "Sample Text",

            # Advanced settings
            "output_resolution": "1080x1920 (Full HD)",
            "fps": 30,
            "encoding_quality": "Fast",
            "max_caption_duration": 2.5,
            "caption_grouping": "By Word",
            "export_srt": True,
        }

    def load_settings(self) -> Dict[str, Any]:
        """Load settings from file, falling back to defaults."""
        if not os.path.exists(CONFIG_FILE):
            return self.default_settings.copy()

        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                saved_settings = json.load(f)

            # Merge with defaults to handle missing keys
            settings = self.default_settings.copy()
            settings.update(saved_settings)
            return settings

        except (json.JSONDecodeError, OSError) as e:
            print(f"Error loading settings: {e}")
            return self.default_settings.copy()

    def save_settings(self, settings: Dict[str, Any]) -> bool:
        """Save settings to file."""
        try:
            with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(settings, f, indent=4, ensure_ascii=False)
            return True
        except OSError as e:
            print(f"Error saving settings: {e}")
            return False

    def clear_settings(self) -> bool:
        """Clear all settings and remove config file."""
        try:
            if os.path.exists(CONFIG_FILE):
                os.remove(CONFIG_FILE)
            return True
        except OSError as e:
            print(f"Error clearing settings: {e}")
            return False

    def get_api_settings(self, settings: Dict[str, Any]) -> Dict[str, str]:
        """Extract API-related settings."""
        return {
            "deepgram_api_key": settings.get("deepgram_api_key", ""),
            "openai_api_key": settings.get("openai_api_key", ""),
            "deepgram_model": settings.get("deepgram_model", "aura-2-asteria-en"),
            "openai_model": settings.get("openai_model", "gpt-4o-mini"),
        }

    def get_caption_style(self, settings: Dict[str, Any]) -> Dict[str, Any]:
        """Extract caption styling settings."""
        return {
            "position": settings.get("caption_position_percent", 80) / 100.0,
            "case": settings.get("caption_case", "Default"),
            "font_size": int(settings.get("caption_font_size", 110)),
            "style": settings.get("caption_style", "Bold"),
            "color": settings.get("text_color", "#FFFFFF"),
            "animation": settings.get("animation_style", "None"),
            "random_colors": settings.get("random_colors", True),
        }

    def get_video_settings(self, settings: Dict[str, Any]) -> Dict[str, Any]:
        """Extract video processing settings."""
        return {
            "use_gpu": settings.get("use_gpu", True),
            "fast_encode": settings.get("fast_encode", True),
            "output_resolution": settings.get("output_resolution", "1080x1920 (Full HD)"),
            "fps": int(settings.get("fps", 30)),
            "quality": settings.get("encoding_quality", "Fast"),
        }