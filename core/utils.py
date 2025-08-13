"""
Utility functions for the video editor application.
"""

import os
import random
import subprocess
from typing import List, Dict, Any
from config.constants import PRESET_COLORS


def clamp(value: float, minimum: float, maximum: float) -> float:
    """Clamp a value between minimum and maximum."""
    return max(minimum, min(maximum, value))


def get_random_bold_color() -> str:
    """Get a random color from the preset colors."""
    return random.choice(PRESET_COLORS)


def estimate_seconds_from_text(text: str, words_per_sec: float = 2.5) -> float:
    """Estimate duration in seconds based on text length."""
    words = len([w for w in text.strip().split() if w.strip()])
    return words / max(0.1, words_per_sec)


def seconds_to_srt_timestamp(seconds: float) -> str:
    """Convert seconds to SRT timestamp format."""
    if seconds < 0:
        seconds = 0

    ms = int(round((seconds - int(seconds)) * 1000))
    s = int(seconds) % 60
    m = (int(seconds) // 60) % 60
    h = int(seconds) // 3600

    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def save_srt_file(words: List[Dict[str, Any]], file_path: str) -> None:
    """Save word timing data as SRT subtitle file."""
    groups = []
    current_group = []
    current_start = None
    last_end = None

    for word_data in words:
        word_text = str(word_data.get("word", "")).strip()
        word_start = float(word_data.get("start", 0.0))
        word_end = float(word_data.get("end", word_start))

        if not word_text:
            continue

        if not current_group:
            current_group = [word_text]
            current_start = word_start
            last_end = word_end
            continue

        # Group words if they're close together and not too long
        if (word_start - last_end) <= 0.2 and (word_end - current_start) <= 2.2:
            current_group.append(word_text)
            last_end = word_end
        else:
            groups.append((current_start, last_end, " ".join(current_group)))
            current_group = [word_text]
            current_start = word_start
            last_end = word_end

    if current_group:
        groups.append((current_start, last_end, " ".join(current_group)))

    with open(file_path, "w", encoding="utf-8") as f:
        for i, (start, end, text) in enumerate(groups, 1):
            f.write(f"{i}\n")
            f.write(f"{seconds_to_srt_timestamp(start)} --> {seconds_to_srt_timestamp(end)}\n")
            f.write(text + "\n\n")


def check_ffmpeg() -> bool:
    """Check if FFmpeg is available in the system."""
    try:
        result = subprocess.run(
            ['ffmpeg', '-version'],
            capture_output=True,
            check=True,
            timeout=10,
            text=True
        )
        return result.returncode == 0
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired):
        return False
    except Exception:
        # Catch any other subprocess-related errors
        return False


def validate_api_key(api_key: str) -> bool:
    """Basic validation for API key format."""
    return bool(api_key and api_key.strip() and len(api_key.strip()) > 10)


def get_video_info(video_path: str) -> Dict[str, Any]:
    """Get basic video information."""
    if not video_path or not os.path.exists(video_path):
        return {"error": "Video file not found"}

    try:
        from moviepy.editor import VideoFileClip

        # Use context manager to ensure proper cleanup
        with VideoFileClip(video_path) as clip:
            # Check if clip loaded successfully
            if clip is None:
                return {"error": "Could not load video file"}

            # Get basic properties with safe defaults
            duration = getattr(clip, 'duration', 0) or 0
            fps = getattr(clip, 'fps', 0) or 0
            size = getattr(clip, 'size', (0, 0)) or (0, 0)

            # Verify the clip has actual content
            if duration <= 0:
                return {"error": "Video has no duration"}

            return {
                "duration": duration,
                "fps": fps,
                "size": size,
                "aspect_ratio": size[0] / size[1] if size[1] > 0 else 1.0
            }
    except Exception as e:
        return {"error": f"Error reading video: {str(e)}"}


def format_duration(seconds: float) -> str:
    """Format duration in a human-readable way."""
    if seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        minutes = int(seconds // 60)
        secs = seconds % 60
        return f"{minutes}m {secs:.1f}s"
    else:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = seconds % 60
        return f"{hours}h {minutes}m {secs:.1f}s"


def count_words(text: str) -> int:
    """Count words in text."""
    return len([w for w in text.strip().split() if w.strip()])


def apply_text_case(text: str, case_option: str) -> str:
    """Apply text case transformation."""
    if case_option == 'UPPERCASE':
        return text.upper()
    elif case_option == 'lowercase':
        return text.lower()
    elif case_option == 'Title Case':
        return text.title()
    else:  # Default
        return text


def get_output_filename(base_name: str, output_folder: str, include_timestamp: bool = True) -> str:
    """Generate output filename with optional timestamp."""
    from datetime import datetime

    if include_timestamp:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{base_name}_{timestamp}.mp4"
    else:
        filename = f"{base_name}_{random.randint(1000, 9999)}.mp4"

    return os.path.join(output_folder, filename)


def ensure_directory_exists(directory: str) -> bool:
    """Ensure a directory exists, creating it if necessary."""
    try:
        os.makedirs(directory, exist_ok=True)
        return True
    except OSError:
        return False


def cleanup_temp_files(*file_paths: str) -> None:
    """Clean up temporary files safely."""
    for file_path in file_paths:
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
        except OSError:
            pass  # Ignore cleanup errors