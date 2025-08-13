"""
Application constants and configuration values.
"""

# File paths
VOICEOVER_AUDIO_PATH = "temp_voiceover.mp3"
CONFIG_FILE = "config.json"

# Default settings
DEFAULT_SCRIPT_TEXT = "Enter your script here, or generate one using the AI prompt below."
FINAL_SIZE = (1080, 1920)  # (w, h) for 9:16 output

# Safe margins (in pixels)
SAFE_MARGIN_TOP = 60
SAFE_MARGIN_BOTTOM = 120

# Voice models
DEEPGRAM_VOICES = {
    "Asteria (Female, Energetic)": "aura-2-asteria-en",
    "Athena (Female, Storytelling)": "aura-2-athena-en",
    "Hera (Female, Professional)": "aura-2-hera-en",
    "Luna (Female, Friendly)": "aura-2-luna-en",
    "Orion (Male, Approachable)": "aura-2-orion-en",
    "Apollo (Male, Casual)": "aura-2-apollo-en",
    "Odysseus (Male, Professional)": "aura-2-odysseus-en",
    "Zeus (Male, Authoritative)": "aura-2-zeus-en",
}

# AI models
OPENAI_MODELS = {
    "GPT-4o Mini (Fast & Good)": "gpt-4o-mini",
    "GPT-4o (High Quality)": "gpt-4o",
    "GPT-3.5 Turbo (Fastest)": "gpt-3.5-turbo",
}

# Text styling options
TEXT_CASE_OPTIONS = ["Default", "UPPERCASE", "lowercase", "Title Case"]
CAPTION_STYLES = ["Bold", "Outline", "Shadow", "Glow"]
ANIMATION_STYLES = ["None", "Fade In", "Slide Up", "Scale In", "Bounce"]
PRESET_COLORS = ["#FFFFFF", "#FF0000", "#00FF00", "#FFFF00", "#FF00FF", "#00FFFF", "#FFA500", "#FFB6C1"]

# Script generation settings
SCRIPT_LENGTHS = ["30 seconds", "45 seconds", "60 seconds", "Custom"]
SCRIPT_STYLES = ["Conversational", "Educational", "Entertaining", "Professional", "Casual"]

# Video settings
RESOLUTIONS = ["1080x1920 (Full HD)", "720x1280 (HD)", "540x960 (SD)"]
QUALITY_PRESETS = ["Ultra Fast", "Fast", "Medium", "Slow", "High Quality"]
CAPTION_GROUPING = ["By Word", "By Phrase", "By Sentence"]

# Additional video constants
VIDEO_EXTENSIONS = ["*.mp4", "*.mov", "*.avi", "*.mkv", "*.wmv", "*.flv"]
AUDIO_BITRATES = ["128 kbps", "192 kbps", "256 kbps", "320 kbps"]