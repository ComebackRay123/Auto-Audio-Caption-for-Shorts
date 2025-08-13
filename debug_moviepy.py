"""
Debug MoviePy export issue to find the exact source of the stdout error.
"""

import os
import sys


# Apply Pillow patch
def apply_pillow_patch():
    try:
        from PIL import Image
        if not hasattr(Image, 'ANTIALIAS'):
            Image.ANTIALIAS = Image.Resampling.LANCZOS
        return True
    except:
        return False


apply_pillow_patch()

# Set MoviePy to use a specific FFmpeg path if needed
import moviepy.config as moviepy_config

# Try to set FFmpeg path explicitly
try:
    # Check if ffmpeg is in PATH
    import subprocess

    result = subprocess.run(['which', 'ffmpeg'], capture_output=True, text=True)
    if result.returncode == 0:
        ffmpeg_path = result.stdout.strip()
        print(f"✅ Found FFmpeg at: {ffmpeg_path}")
        moviepy_config.FFMPEG_BINARY = ffmpeg_path
    else:
        print("⚠️ FFmpeg not found in PATH")
except Exception as e:
    print(f"⚠️ Could not locate FFmpeg: {e}")

from moviepy.editor import VideoFileClip, AudioFileClip, CompositeVideoClip
from moviepy.video.fx import crop as crop_fx, resize as resize_fx


def debug_export_with_audio(video_path):
    """Debug export with audio to replicate the main app scenario."""
    try:
        print(f"📹 Loading video: {video_path}")

        # Create a very simple test case similar to main app
        with VideoFileClip(video_path) as original_clip:
            # Simple processing
            width, height = original_clip.size
            target_ratio = 9.0 / 16.0
            crop_width = min(height * target_ratio, width)
            x1 = max(0, (width - crop_width) / 2)

            # Process
            cropped = original_clip.fx(crop_fx.crop, x1=x1, width=crop_width)
            resized = cropped.fx(resize_fx.resize, newsize=(540, 960))
            video_clip = resized.subclip(0, min(5, original_clip.duration))

            print(f"✅ Video processed: {video_clip.duration:.1f}s, {video_clip.size}")

            # Create dummy audio (this might be where the issue is)
            print("🎵 Creating audio...")
            try:
                # Get audio from original clip
                if hasattr(original_clip, 'audio') and original_clip.audio is not None:
                    audio_clip = original_clip.audio.subclip(0, video_clip.duration)
                    print("✅ Audio extracted from video")
                else:
                    print("⚠️ No audio in original video")
                    audio_clip = None
            except Exception as e:
                print(f"⚠️ Audio extraction failed: {e}")
                audio_clip = None

            # Create final composition
            print("🎬 Creating composition...")
            if audio_clip:
                final_video = video_clip.copy()
                final_video.audio = audio_clip
            else:
                final_video = video_clip

            # Test export with different settings
            output_path = "debug_moviepy_output.mp4"

            print("📤 Testing export...")

            # Try the exact same export as working test but with audio
            final_video.write_videofile(
                output_path,
                fps=24,
                codec="libx264",
                preset="fast",
                threads=1,
                bitrate="2000k",
                temp_audiofile=None,  # This might be the issue
                logger=None,
                verbose=True,  # Enable verbose to see what's happening
                ffmpeg_params=["-pix_fmt", "yuv420p"]
            )

            if os.path.exists(output_path):
                size = os.path.getsize(output_path)
                print(f"✅ Export successful: {size // 1024} KB")
                return True
            else:
                print("❌ Export failed")
                return False

    except Exception as e:
        print(f"❌ Export failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    video_path = input("Enter path to test video: ").strip()

    if not os.path.exists(video_path):
        print("❌ Video file not found!")
        sys.exit(1)

    print("🚀 Testing MoviePy export with audio...")
    success = debug_export_with_audio(video_path)

    if success:
        print("✅ Debug test passed!")
    else:
        print("❌ Debug test failed - this shows us where the issue is!")