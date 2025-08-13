"""
Simple debug script to test video processing without captions.
Run this to isolate the video processing issue.
"""

import os
import sys

# Pillow compatibility patch - apply before any other imports
def apply_pillow_patch():
    try:
        from PIL import Image
        if not hasattr(Image, 'ANTIALIAS'):
            Image.ANTIALIAS = Image.Resampling.LANCZOS
            print("✅ Applied Pillow ANTIALIAS compatibility patch")
        if not hasattr(Image, 'NEAREST'):
            Image.NEAREST = Image.Resampling.NEAREST
        if not hasattr(Image, 'BILINEAR'):
            Image.BILINEAR = Image.Resampling.BILINEAR
        if not hasattr(Image, 'BICUBIC'):
            Image.BICUBIC = Image.Resampling.BICUBIC
        return True
    except ImportError:
        print("⚠️ PIL/Pillow not found")
        return False
    except Exception as e:
        print(f"⚠️ Pillow patch failed: {e}")
        return False

# Apply patch immediately
apply_pillow_patch()

from moviepy.editor import VideoFileClip, AudioFileClip
from moviepy.video.fx.all import crop, resize

def test_simple_video_processing(video_path, output_path):
    """Test basic video processing without any complex features."""
    try:
        print(f"📹 Loading video: {video_path}")

        # Load video
        with VideoFileClip(video_path) as original_clip:
            print(f"✅ Original video loaded: {original_clip.duration:.1f}s, {original_clip.size}")

            # Test frame access
            test_frame = original_clip.get_frame(0)
            print(f"✅ Can read frames: {test_frame.shape}")

            # Basic crop and resize
            width, height = original_clip.size
            target_ratio = 9.0 / 16.0
            crop_width = min(height * target_ratio, width)
            x_center = width / 2
            x1 = max(0, x_center - (crop_width / 2))

            print(f"📏 Cropping: x1={x1}, width={crop_width}")

            # Apply transformations
            cropped_clip = crop(original_clip, x1=x1, width=crop_width)
            print(f"✅ Cropped: {cropped_clip.size}")

            print("📏 Resizing to 1080x1920...")
            resized_clip = resize(cropped_clip, newsize=(1080, 1920))
            print(f"✅ Resized: {resized_clip.size}")

            # Test final clip
            final_clip = resized_clip.subclip(0, min(10, original_clip.duration))  # Max 10 seconds for testing
            print(f"✅ Final clip: {final_clip.duration:.1f}s")

            # Test frame access on final clip
            test_frame = final_clip.get_frame(0)
            print(f"✅ Final clip can generate frames: {test_frame.shape}")

            # Export without audio first
            print("📤 Exporting video (no audio)...")
            final_clip.write_videofile(
                output_path,
                fps=30,
                codec="libx264",
                preset="ultrafast",
                logger=None,
                verbose=False
            )

            print(f"✅ Video exported successfully to {output_path}")
            return True

    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    # Test with a video file
    video_path = input("Enter path to test video file: ").strip()

    if not os.path.exists(video_path):
        print("❌ Video file not found!")
        sys.exit(1)

    output_path = "debug_test_output.mp4"

    print("🚀 Starting simple video processing test...")
    success = test_simple_video_processing(video_path, output_path)

    if success:
        print("✅ Test completed successfully!")
        print(f"Check the output file: {output_path}")
    else:
        print("❌ Test failed - check the error messages above")