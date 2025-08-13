"""
Simple test to verify video export works.
"""

import os
import sys


# Apply Pillow patch
def apply_pillow_patch():
    try:
        from PIL import Image
        if not hasattr(Image, 'ANTIALIAS'):
            Image.ANTIALIAS = Image.Resampling.LANCZOS
            print("✅ Applied Pillow compatibility patch")
        return True
    except:
        return False


apply_pillow_patch()

from moviepy.editor import VideoFileClip
from moviepy.video.fx import crop as crop_fx, resize as resize_fx


def test_export(video_path, output_path):
    """Test simple video export."""
    try:
        print(f"📹 Loading video: {video_path}")

        # Load and process video
        with VideoFileClip(video_path) as original_clip:
            print(f"✅ Original: {original_clip.duration:.1f}s, {original_clip.size}")

            # Simple processing
            width, height = original_clip.size
            target_ratio = 9.0 / 16.0
            crop_width = min(height * target_ratio, width)
            x1 = max(0, (width - crop_width) / 2)

            # Process using fx method
            cropped = original_clip.fx(crop_fx.crop, x1=x1, width=crop_width)
            resized = cropped.fx(resize_fx.resize, newsize=(540, 960))  # Smaller size for testing
            final_clip = resized.subclip(0, min(5, original_clip.duration))  # Just 5 seconds

            print(f"✅ Processed: {final_clip.duration:.1f}s, {final_clip.size}")

            # Test export with simple settings
            print("📤 Exporting with simple settings...")

            final_clip.write_videofile(
                output_path,
                fps=24,
                codec="libx264",
                preset="fast",
                threads=1,
                bitrate="2000k",
                temp_audiofile=None,
                logger=None,
                verbose=False,
                ffmpeg_params=["-pix_fmt", "yuv420p"]
            )

            # Check result
            if os.path.exists(output_path):
                size = os.path.getsize(output_path)
                print(f"✅ Export successful: {size // 1024} KB")
                return True
            else:
                print("❌ Export failed - no output file")
                return False

    except Exception as e:
        print(f"❌ Export test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    video_path = input("Enter path to test video: ").strip()

    if not os.path.exists(video_path):
        print("❌ Video file not found!")
        sys.exit(1)

    output_path = "test_export_output.mp4"

    print("🚀 Testing video export...")
    success = test_export(video_path, output_path)

    if success:
        print("✅ Export test passed!")
    else:
        print("❌ Export test failed!")