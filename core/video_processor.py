"""
Video processing utilities and functions.
This module contains the core video processing logic that was moved from the workers.
"""

import os
from moviepy.editor import VideoFileClip
from moviepy.video.fx.all import crop, resize
from config.constants import FINAL_SIZE


def process_video_for_vertical(video_path: str, duration: float) -> VideoFileClip:
    """
    Process input video for vertical format (9:16 aspect ratio).

    Args:
        video_path: Path to input video file
        duration: Target duration in seconds

    Returns:
        Processed VideoFileClip ready for composition
    """
    # Load original video
    original_clip = VideoFileClip(video_path)

    # Calculate crop for 9:16 aspect ratio
    width, height = original_clip.size
    target_ratio = 9.0 / 16.0
    crop_width = height * target_ratio

    if crop_width > width:
        crop_width = width

    # Center crop
    x_center = width / 2
    x1 = x_center - (crop_width / 2)

    # Apply crop and resize
    cropped_clip = crop(original_clip, x1=x1, width=crop_width)
    resized_clip = resize(cropped_clip, newsize=FINAL_SIZE)
    final_clip = resized_clip.subclip(0, duration)

    # Close intermediate clips to free memory
    cropped_clip.close()
    resized_clip.close()
    original_clip.close()

    return final_clip


def get_optimal_crop_params(video_size: tuple) -> dict:
    """
    Calculate optimal crop parameters for 9:16 conversion.

    Args:
        video_size: (width, height) tuple of original video

    Returns:
        Dictionary with crop parameters
    """
    width, height = video_size
    target_ratio = 9.0 / 16.0

    # Calculate target crop width
    crop_width = height * target_ratio

    if crop_width > width:
        # Video is already narrower than 9:16, use full width
        crop_width = width
        x_offset = 0
    else:
        # Center the crop
        x_offset = (width - crop_width) / 2

    return {
        'x_offset': x_offset,
        'crop_width': crop_width,
        'crop_height': height,
        'scale_factor': FINAL_SIZE[1] / height  # Scale based on target height
    }


def validate_video_file(video_path: str) -> bool:
    """
    Validate if a video file can be processed.

    Args:
        video_path: Path to video file

    Returns:
        True if video is valid and processable
    """
    if not video_path or not os.path.exists(video_path):
        return False

    try:
        with VideoFileClip(video_path) as clip:
            # Check if clip loaded successfully
            if clip is None:
                return False

            # Check basic properties
            if not hasattr(clip, 'duration') or clip.duration is None or clip.duration <= 0:
                return False

            if not hasattr(clip, 'size') or clip.size is None:
                return False

            width, height = clip.size
            if width <= 0 or height <= 0:
                return False

            # Try to read a frame to ensure the video is actually readable
            try:
                frame = clip.get_frame(0)
                if frame is None:
                    return False
            except Exception:
                return False

            return True
    except Exception:
        return False