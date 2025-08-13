"""
Debug script that replicates main app flow but bypasses AI services.
This will help isolate exactly where the subprocess error occurs.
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

# Configure MoviePy FFmpeg
try:
    import moviepy.config as moviepy_config
    result = subprocess.run(['which', 'ffmpeg'], capture_output=True, text=True, timeout=5)
    if result.returncode == 0 and hasattr(result, 'stdout'):
        ffmpeg_path = result.stdout.strip()
        if ffmpeg_path:
            moviepy_config.FFMPEG_BINARY = ffmpeg_path
except:
    pass

from moviepy.editor import VideoFileClip, AudioFileClip, CompositeVideoClip
from moviepy.video.fx import crop as crop_fx, resize as resize_fx

def create_dummy_audio(duration, output_path):
    """Create a dummy audio file to simulate voice synthesis."""
    try:
        print(f"🎵 Creating dummy audio file: {duration:.1f}s")

        # Create a simple audio file using MoviePy's audio generation
        from moviepy.audio.AudioClip import AudioClip
        import numpy as np

        def make_frame(t):
            # Simple sine wave - return as array
            return np.array([np.sin(2 * np.pi * 440 * t)])  # 440 Hz tone, mono

        # Create audio clip with proper fps
        audio_clip = AudioClip(make_frame, duration=duration, fps=44100)

        try:
            audio_clip.write_audiofile(output_path, logger=None, verbose=False)
            print(f"✅ Dummy audio created: {output_path}")
            return True
        except Exception as e:
            print(f"❌ Audio write failed: {e}")
            if "'NoneType' object has no attribute 'stdout'" in str(e):
                print("🎯 FOUND IT! The error is in audio file writing!")
                import traceback
                traceback.print_exc()
                return False

            # Try a simpler approach - just copy the audio from the video
            print("⚠️ Trying simpler approach - extracting audio from video...")
            return False

    except Exception as e:
        print(f"❌ Dummy audio creation failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def create_dummy_audio_simple(video_path, duration, output_path):
    """Create dummy audio by extracting from the source video."""
    try:
        print(f"🎵 Extracting audio from video for {duration:.1f}s")

        with VideoFileClip(video_path) as video_clip:
            if hasattr(video_clip, 'audio') and video_clip.audio is not None:
                audio_clip = video_clip.audio.subclip(0, duration)

                try:
                    audio_clip.write_audiofile(output_path, logger=None, verbose=False)
                    print(f"✅ Audio extracted: {output_path}")
                    return True
                except Exception as e:
                    print(f"❌ Audio extraction failed: {e}")
                    if "'NoneType' object has no attribute 'stdout'" in str(e):
                        print("🎯 FOUND IT! The error is in audio extraction/writing!")
                        import traceback
                        traceback.print_exc()
                        return False
                    raise e
            else:
                print("⚠️ No audio in source video, creating silent audio...")
                # Create silent audio
                from moviepy.audio.AudioClip import AudioClip
                import numpy as np

                def make_silent_frame(t):
                    return np.array([0.0])  # Silent audio

                silent_clip = AudioClip(make_silent_frame, duration=duration, fps=44100)

                try:
                    silent_clip.write_audiofile(output_path, logger=None, verbose=False)
                    print(f"✅ Silent audio created: {output_path}")
                    return True
                except Exception as e:
                    if "'NoneType' object has no attribute 'stdout'" in str(e):
                        print("🎯 FOUND IT! The error is in silent audio writing!")
                        import traceback
                        traceback.print_exc()
                        return False
                    raise e

    except Exception as e:
        print(f"❌ Audio creation failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def simulate_main_app_flow(video_path, output_path):
    """Simulate the exact flow of the main app without AI services."""

    try:
        print("🚀 Starting main app simulation...")

        # Step 1: Process video (same as working test)
        print("📹 Step 1: Processing video...")

        with VideoFileClip(video_path) as original_clip:
            width, height = original_clip.size
            target_ratio = 9.0 / 16.0
            crop_width = min(height * target_ratio, width)
            x1 = max(0, (width - crop_width) / 2)

            cropped = original_clip.fx(crop_fx.crop, x1=x1, width=crop_width)
            resized = cropped.fx(resize_fx.resize, newsize=(540, 960))
            video_clip = resized.subclip(0, min(10, original_clip.duration))

            print(f"✅ Video processed: {video_clip.duration:.1f}s, {video_clip.size}")

        # Step 2: Create dummy audio (simulates voice synthesis)
        print("🎙️ Step 2: Creating audio...")

        temp_audio_path = "temp_debug_audio.mp3"

        # Try the simple approach first
        if not create_dummy_audio_simple(video_path, video_clip.duration, temp_audio_path):
            print("⚠️ Simple audio creation failed, trying generated audio...")
            if not create_dummy_audio(video_clip.duration, temp_audio_path):
                print("❌ All audio creation methods failed!")
                return False

        # Step 3: Load audio (this might be where the error occurs)
        print("🎵 Step 3: Loading audio...")

        try:
            audio_clip = AudioFileClip(temp_audio_path)
            print(f"✅ Audio loaded: {audio_clip.duration:.1f}s")
        except Exception as e:
            print(f"❌ Audio loading failed: {e}")
            if "'NoneType' object has no attribute 'stdout'" in str(e):
                print("🎯 FOUND IT! The error is in AudioFileClip loading!")
                import traceback
                traceback.print_exc()
                return False
            raise e

        # Step 4: Compose final video (simulates main app composition)
        print("🎬 Step 4: Composing final video...")

        try:
            final_video = video_clip.copy()
            final_video.audio = audio_clip
            print("✅ Final video composed")
        except Exception as e:
            print(f"❌ Video composition failed: {e}")
            if "'NoneType' object has no attribute 'stdout'" in str(e):
                print("🎯 FOUND IT! The error is in video composition!")
                import traceback
                traceback.print_exc()
                return False
            raise e

        # Step 5: Export (same as working test)
        print("📤 Step 5: Exporting...")

        try:
            final_video.write_videofile(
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

            if os.path.exists(output_path):
                size = os.path.getsize(output_path)
                print(f"✅ Export successful: {size // 1024} KB")
                return True
            else:
                print("❌ Export failed - no output file")
                return False

        except Exception as e:
            print(f"❌ Export failed: {e}")
            if "'NoneType' object has no attribute 'stdout'" in str(e):
                print("🎯 FOUND IT! The error is in video export with audio!")
                import traceback
                traceback.print_exc()
                return False
            raise e

    except Exception as e:
        print(f"❌ Main app simulation failed: {e}")
        import traceback
        traceback.print_exc()
        return False

    finally:
        # Cleanup
        if os.path.exists("temp_debug_audio.mp3"):
            os.remove("temp_debug_audio.mp3")

if __name__ == "__main__":
    video_path = input("Enter path to test video: ").strip()

    if not os.path.exists(video_path):
        print("❌ Video file not found!")
        sys.exit(1)

    output_path = "debug_main_app_output.mp4"

    success = simulate_main_app_flow(video_path, output_path)

    if success:
        print("✅ Main app simulation successful!")
        print("The issue is likely in the AI services, not video processing.")
    else:
        print("❌ Found the exact location of the subprocess error!")