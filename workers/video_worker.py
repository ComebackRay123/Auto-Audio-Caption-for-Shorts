"""
Worker thread for video processing and generation.
"""

import os
import platform
import subprocess
from typing import Dict, Any, List
from PyQt6.QtCore import QObject, pyqtSignal
from moviepy.editor import VideoFileClip, AudioFileClip, CompositeVideoClip
from moviepy.video.fx.all import crop, resize

# --- FFmpeg binding (robust across OSes) ---
# Bind MoviePy to a concrete ffmpeg binary managed by imageio-ffmpeg.
# This avoids the rare 'NoneType .stdout' path during export on some systems.
try:
    import imageio_ffmpeg
    import moviepy.config as moviepy_config
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    os.environ["IMAGEIO_FFMPEG_EXE"] = ffmpeg_exe
    moviepy_config.FFMPEG_BINARY = ffmpeg_exe
    print(f"✅ MoviePy using FFmpeg at: {ffmpeg_exe}")
except Exception as _e:
    print(f"⚠️ Could not lock FFmpeg via imageio-ffmpeg: {_e}")
    # MoviePy will fall back to 'ffmpeg' on PATH.

from config.constants import FINAL_SIZE, SAFE_MARGIN_TOP, SAFE_MARGIN_BOTTOM
from core.ai_services import ai_services
from core.text_renderer import text_renderer
from core.utils import clamp, apply_text_case, get_random_bold_color, save_srt_file, cleanup_temp_files


class VideoWorker(QObject):
    """Worker for handling video processing in a separate thread."""

    finished = pyqtSignal()
    error = pyqtSignal(str)
    progress = pyqtSignal(str)
    success = pyqtSignal(str)
    progress_value = pyqtSignal(int)

    def __init__(self, video_path: str, script_text: str, deepgram_api_key: str,
                 deepgram_model: str, final_video_path: str, caption_style: Dict[str, Any],
                 use_gpu: bool = True, fast_encode: bool = True):
        super().__init__()
        self.video_path = video_path
        self.script_text = script_text
        self.deepgram_api_key = deepgram_api_key
        self.deepgram_model = deepgram_model
        self.final_video_path = final_video_path
        self.caption_style = caption_style
        self.use_gpu = use_gpu
        self.fast_encode = fast_encode

        # Clips to clean up
        self.clips_to_cleanup: List[Any] = []

    def run(self):
        """Run the video processing pipeline."""
        temp_audio_path = "temp_voiceover.mp3"

        try:
            # Validate inputs first
            if not self.video_path or not os.path.exists(self.video_path):
                raise ValueError(f"Video file not found: {self.video_path}")

            if not self.script_text or not self.script_text.strip():
                raise ValueError("Script text is empty")

            if not self.deepgram_api_key or not self.deepgram_api_key.strip():
                raise ValueError("Deepgram API key is missing")

            # Setup AI services
            ai_services.setup_deepgram(self.deepgram_api_key)

            # Step 1: Generate voiceover and captions
            self.progress.emit("🎙️ Generating voiceover...")
            self.progress_value.emit(10)

            try:
                audio_duration, captions_data = ai_services.generate_voiceover_and_captions(
                    self.script_text, self.deepgram_model, temp_audio_path
                )
            except Exception as e:
                raise ValueError(f"Voice generation failed: {str(e)}")

            if audio_duration <= 0:
                raise ValueError("Generated audio has zero duration")

            # Limit to max duration
            max_duration = 60.0
            final_duration = min(audio_duration, max_duration)

            if audio_duration > max_duration:
                self.progress.emit(f"⚠️ Audio is {audio_duration:.1f}s — trimming to {max_duration:.1f}s")
                captions_data = self._trim_captions_data(captions_data, final_duration)

            # Step 2: Process video
            self.progress.emit("✂️ Processing video...")
            self.progress_value.emit(25)

            try:
                video_clip = self._process_video(final_duration)
                if video_clip is None:
                    raise ValueError("Video processing returned None")

                # Validate processed video
                self.progress.emit("🔍 Validating processed video clip...")
                for test_time in [0, min(1.0, final_duration/2), max(0.0, final_duration-0.1)]:
                    try:
                        frm = video_clip.get_frame(test_time)
                        if frm is None:
                            raise ValueError(f"Cannot get frame at {test_time}s")
                    except Exception as e:
                        raise ValueError(f"Frame test failed at {test_time}s: {e}")

                if not hasattr(video_clip, 'duration') or video_clip.duration is None:
                    raise ValueError("Processed video has no duration")
                if not hasattr(video_clip, 'size') or video_clip.size is None:
                    raise ValueError("Processed video has no size")
                if not hasattr(video_clip, 'fps') or video_clip.fps is None:
                    raise ValueError("Processed video has no fps")

                self.progress.emit(f"✅ Video processing validated: {video_clip.duration:.1f}s, {video_clip.size}")
            except Exception as e:
                raise ValueError(f"Video processing failed: {str(e)}")

            # Step 2.5: Build audio clip
            try:
                audio_clip = AudioFileClip(temp_audio_path).subclip(0, final_duration)
                if audio_clip is None:
                    raise ValueError("Audio clip creation failed")

                self.progress.emit("🔍 Testing audio clip...")
                if not hasattr(audio_clip, 'duration') or audio_clip.duration is None:
                    raise ValueError("Audio clip has no duration")
                self.progress.emit(f"✅ Audio clip validated: {audio_clip.duration:.1f}s")
            except Exception as e:
                if video_clip:
                    video_clip.close()
                raise ValueError(f"Audio processing failed: {str(e)}")

            self.clips_to_cleanup.extend([video_clip, audio_clip])

            # Step 3: Generate captions (optional)
            self.progress.emit("✍️ Rendering captions...")
            self.progress_value.emit(50)

            try:
                text_clips = self._generate_caption_clips(captions_data)
                self.clips_to_cleanup.extend(text_clips)
                self.progress.emit(f"✅ Generated {len(text_clips)} caption clips")
            except Exception as e:
                self.progress.emit(f"⚠️ Caption generation failed, continuing without captions: {str(e)}")
                text_clips = []

            # Step 4: Compose (video + audio [+ captions])
            self.progress.emit("🎬 Creating video composition...")
            self.progress_value.emit(60)

            try:
                # Simple composition sanity check
                self.progress.emit("🔍 Testing simple composition (video + audio only)...")
                simple_video = video_clip.copy()
                simple_video.audio = audio_clip
                _ = simple_video.get_frame(0)
                self.progress.emit("✅ Simple composition successful")

                # Full composition with captions if available
                if text_clips:
                    self.progress.emit("🔍 Adding captions to composition...")
                    final_video = self._compose_final_video(video_clip, audio_clip, text_clips)
                    _ = final_video.get_frame(0)
                    self.progress.emit("✅ Full composition with captions successful")
                    simple_video.close()
                else:
                    final_video = simple_video

                self.clips_to_cleanup.append(final_video)
            except Exception as e:
                raise ValueError(f"Video composition failed: {str(e)}")

            # Step 5: Export video (with audio)
            self.progress.emit("📤 Exporting video...")
            self.progress_value.emit(75)

            try:
                # IMPORTANT: pass fallback voiceover path so we always have audio in the final mux
                self._export_video_simple(final_video, audio_fallback_path=temp_audio_path)
            except Exception as e:
                raise ValueError(f"Video export failed: {str(e)}")

            # Step 6: Save SRT file (non-fatal)
            try:
                self._save_subtitles(captions_data)
            except Exception as e:
                self.progress.emit(f"⚠️ Could not save subtitles: {str(e)}")

            self.progress_value.emit(100)
            self.success.emit(f"✨ Video saved successfully to {self.final_video_path}")

        except Exception as e:
            error_msg = f"Video processing error: {str(e)}"
            self.progress.emit(f"❌ {error_msg}")
            self.error.emit(error_msg)
        finally:
            # Cleanup
            self._cleanup_resources()
            cleanup_temp_files(temp_audio_path)
            self.finished.emit()

    def _trim_captions_data(self, captions_data: List[Dict], max_duration: float) -> List[Dict]:
        """Trim caption data to fit within max duration."""
        trimmed = []
        for word_data in captions_data:
            start = float(word_data.get("start", 0.0))
            end = float(word_data.get("end", start))
            if start >= max_duration:
                break
            trimmed.append({
                "word": str(word_data.get("word", "")),
                "start": start,
                "end": min(end, max_duration),
            })
        return trimmed

    def _process_video(self, duration: float) -> VideoFileClip:
        """Process the input video: crop to 9:16 and resize - BULLETPROOF & NON-CLOSING VERSION."""
        if not self.video_path or not os.path.exists(self.video_path):
            raise ValueError(f"Video file not found: {self.video_path}")

        self.progress.emit("📹 Loading video file...")
        original_clip = VideoFileClip(self.video_path)
        if original_clip is None:
            raise ValueError("VideoFileClip returned None - file may be corrupted")

        try:
            if not hasattr(original_clip, 'duration') or original_clip.duration is None:
                raise ValueError("Original clip has no duration")
            if not hasattr(original_clip, 'size') or original_clip.size is None:
                raise ValueError("Original clip has no size")
            if not hasattr(original_clip, 'fps') or original_clip.fps is None:
                raise ValueError("Original clip has no fps")

            try:
                _ = original_clip.get_frame(0)
            except Exception as e:
                raise ValueError(f"Frame access failed: {e}")

            self.progress.emit(
                f"✅ Video loaded: {original_clip.duration:.1f}s, {original_clip.size}, {original_clip.fps:.1f}fps"
            )

            width, height = original_clip.size
            if width <= 0 or height <= 0:
                raise ValueError(f"Invalid dimensions: {width}x{height}")

            target_ratio = 9.0 / 16.0
            crop_width = int(min(width, height * target_ratio))
            x_center = width / 2.0
            x1 = int(max(0, x_center - (crop_width / 2.0)))

            self.progress.emit(f"✂️ Cropping: from {width}x{height} to {crop_width}x{height}")

            cropped_clip = original_clip.fx(crop, x1=x1, width=crop_width)
            if cropped_clip is None:
                raise ValueError("Crop operation returned None")
            try:
                _ = cropped_clip.get_frame(0)
            except Exception as e:
                raise ValueError(f"Cropped clip test failed: {e}")
            self.progress.emit(f"✅ Cropped: {cropped_clip.size}")

            resized_clip = cropped_clip.fx(resize, newsize=FINAL_SIZE)
            if resized_clip is None:
                raise ValueError("Resize operation returned None")
            try:
                _ = resized_clip.get_frame(0)
            except Exception as e:
                raise ValueError(f"Resized clip test failed: {e}")
            self.progress.emit(f"✅ Resized: {resized_clip.size}")

            max_duration = float(min(duration, original_clip.duration))
            if max_duration <= 0:
                raise ValueError(f"Non-positive duration after limiting: {max_duration}")
            self.progress.emit(f"⏱️ Setting duration to {max_duration:.1f}s")

            final_clip = resized_clip.subclip(0, max_duration)
            if final_clip is None:
                raise ValueError("Subclip operation returned None")

            try:
                _ = final_clip.get_frame(0)
                if not hasattr(final_clip, 'duration') or final_clip.duration is None:
                    raise ValueError("Final clip has no duration")
                if not hasattr(final_clip, 'size') or final_clip.size is None:
                    raise ValueError("Final clip has no size")
            except Exception as e:
                raise ValueError(f"Final clip validation failed: {e}")

            self.progress.emit(f"✅ Final clip validated: {final_clip.duration:.1f}s, {final_clip.size}")

            # Keep strong references alive
            final_clip._pipeline_refs = (original_clip, cropped_clip, resized_clip)

            # Register for cleanup
            self.clips_to_cleanup.extend([original_clip, cropped_clip, resized_clip, final_clip])

            return final_clip

        except Exception as e:
            try:
                original_clip.close()
            except Exception:
                pass
            raise ValueError(f"Video processing failed: {str(e)}")

    def _generate_caption_clips(self, captions_data: List[Dict]) -> List:
        """Generate text clips for captions."""
        text_clips = []
        render_cache = {}

        if not captions_data:
            self.progress.emit("⚠️ No caption data available")
            return text_clips

        vid_width, vid_height = FINAL_SIZE
        y_center = int(vid_height * self.caption_style['position'])

        for i, word_data in enumerate(captions_data):
            try:
                word = str(word_data.get('word', '')).strip()
                start_time = float(word_data.get('start', 0.0))
                end_time = float(word_data.get('end', start_time))
                duration = max(0.0, end_time - start_time)

                if not word or duration <= 0:
                    continue

                # Apply text case transformation
                word = apply_text_case(word, self.caption_style['case'])

                # Determine text color
                if self.caption_style.get('random_colors', False):
                    text_color = get_random_bold_color()
                else:
                    text_color = self.caption_style.get('color', '#FFFFFF')

                # Cache key
                cache_key = (
                    word,
                    self.caption_style.get('font_size', 110),
                    self.caption_style.get('style', 'Bold'),
                    text_color
                )

                if cache_key in render_cache:
                    text_image, visual_height, top_padding = render_cache[cache_key]
                else:
                    try:
                        text_image, visual_height, top_padding = text_renderer.render_text_with_effects(
                            text=word,
                            font_size=int(self.caption_style.get('font_size', 110)),
                            fill=text_color,
                            stroke_color="black",
                            stroke_width=4,
                            padding_lr=10,
                            padding_top=10,
                            style=self.caption_style.get('style', 'Bold'),
                        )
                        render_cache[cache_key] = (text_image, visual_height, top_padding)
                    except Exception as e:
                        self.progress.emit(f"⚠️ Failed to render text '{word}': {str(e)}")
                        continue

                y_top_visual = y_center - visual_height // 2
                y_top = y_top_visual - top_padding
                y_top = clamp(y_top, SAFE_MARGIN_TOP, vid_height - SAFE_MARGIN_BOTTOM - text_image.height)

                try:
                    text_clip = text_renderer.create_text_clip(
                        text_image, start_time, duration, ("center", y_top)
                    )
                    if text_clip is not None:
                        _ = text_clip.duration
                        text_clips.append(text_clip)
                    else:
                        self.progress.emit(f"⚠️ Failed to create clip for word '{word}'")
                except Exception as e:
                    self.progress.emit(f"⚠️ Error creating clip for '{word}': {str(e)}")
                    continue

            except Exception as e:
                self.progress.emit(f"⚠️ Error processing caption {i}: {str(e)}")
                continue

        self.progress.emit(f"✅ Generated {len(text_clips)} caption clips")
        return text_clips

    def _compose_final_video(self, video_clip, audio_clip, text_clips) -> VideoFileClip:
        """Compose the final video - BULLETPROOF VERSION."""
        if video_clip is None:
            raise ValueError("Video clip is None")

        try:
            test_frame = video_clip.get_frame(0)
            if test_frame is None:
                raise ValueError("Video clip cannot generate frames")
            duration = video_clip.duration
            size = video_clip.size
            if duration is None or duration <= 0:
                raise ValueError(f"Video clip has invalid duration: {duration}")
            if size is None or len(size) != 2:
                raise ValueError(f"Video clip has invalid size: {size}")
        except Exception as e:
            raise ValueError(f"Video clip validation failed: {e}")

        if audio_clip is None:
            raise ValueError("Audio clip is None")

        try:
            audio_duration = audio_clip.duration
            if audio_duration is None or audio_duration <= 0:
                raise ValueError(f"Audio clip has invalid duration: {audio_duration}")
        except Exception as e:
            raise ValueError(f"Audio clip validation failed: {e}")

        self.progress.emit(f"🎬 Composing video: {video_clip.duration:.1f}s, {video_clip.size}")

        try:
            if text_clips:
                self.progress.emit(f"🔍 Validating {len(text_clips)} text clips...")
                valid_text_clips = []
                for i, text_clip in enumerate(text_clips):
                    if text_clip is not None:
                        try:
                            _ = text_clip.duration
                            _ = text_clip.start
                            valid_text_clips.append(text_clip)
                        except Exception as e:
                            self.progress.emit(f"⚠️ Skipping invalid text clip {i}: {str(e)}")
                            continue
                if not valid_text_clips:
                    self.progress.emit("⚠️ No valid text clips, creating video without captions")
                    valid_text_clips = []
            else:
                valid_text_clips = []
                self.progress.emit("📝 Creating video without captions")

            if valid_text_clips:
                try:
                    video_layers = [video_clip] + valid_text_clips
                    final_video = CompositeVideoClip(video_layers)
                    test_frame = final_video.get_frame(0)
                    if test_frame is None:
                        raise ValueError("Composite with captions failed frame test")
                    self.progress.emit("✅ Composite video with captions created successfully")
                except Exception as e:
                    self.progress.emit(f"⚠️ Captions composition failed, trying without captions: {str(e)}")
                    final_video = video_clip.copy()
            else:
                final_video = video_clip.copy()

            if hasattr(final_video, 'audio'):
                final_video.audio = audio_clip
            else:
                final_video = final_video.set_audio(audio_clip)

            try:
                test_frame = final_video.get_frame(0)
                if test_frame is None:
                    raise ValueError("Final composition failed frame test")
                if not hasattr(final_video, 'duration') or final_video.duration is None:
                    raise ValueError("Final video has no duration")
                if not hasattr(final_video, 'size') or final_video.size is None:
                    raise ValueError("Final video has no size")
            except Exception as e:
                raise ValueError(f"Final composition validation failed: {e}")

            self.progress.emit(f"✅ Final composition ready: {final_video.duration:.1f}s")
            return final_video

        except Exception as e:
            raise ValueError(f"Video composition failed: {str(e)}")

    def _export_video_simple(self, final_video, audio_fallback_path: str | None = None):
        """
        Robust export:
        1) Write video-only MP4.
        2) Get audio from final_video.audio OR fallback file path (e.g., temp_voiceover.mp3).
        3) Mux with ffmpeg using explicit stream mapping, AAC re-encode, -shortest, +faststart.
        """
        if final_video is None:
            raise ValueError("Final video is None")

        # Validate clip
        try:
            duration = float(final_video.duration)
            w, h = final_video.size
            if duration <= 0 or w <= 0 or h <= 0:
                raise ValueError(f"Invalid clip: duration={duration}, size={w}x{h}")
            self.progress.emit(f"📊 Exporting video: {duration:.1f}s, {w}x{h}")
        except Exception as e:
            raise ValueError(f"Video validation failed: {e}")

        # Resolve & probe ffmpeg
        from shutil import which
        try:
            try:
                import imageio_ffmpeg
                ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
            except Exception:
                ffmpeg_exe = which("ffmpeg")
            if not ffmpeg_exe:
                raise RuntimeError("FFmpeg not found via imageio-ffmpeg or PATH")
            proc = subprocess.run([ffmpeg_exe, "-version"], capture_output=True, text=True, timeout=10)
            if proc.returncode != 0:
                raise RuntimeError(proc.stderr.strip() or "ffmpeg -version returned nonzero exit code")
            os.environ["IMAGEIO_FFMPEG_EXE"] = ffmpeg_exe
            try:
                import moviepy.config as mp_config
                mp_config.FFMPEG_BINARY = ffmpeg_exe
            except Exception:
                pass
            self.progress.emit(f"🎞️ Using FFmpeg at: {ffmpeg_exe}")
        except Exception as e:
            raise RuntimeError(f"FFmpeg probe failed: {e}")

        # Paths
        output_dir = os.path.dirname(self.final_video_path) or "."
        os.makedirs(output_dir, exist_ok=True)
        temp_video_only = self.final_video_path + ".video_only.mp4"
        temp_audio_wav  = self.final_video_path + ".audio.wav"   # if we render from clip
        temp_muxed      = self.final_video_path + ".tmp.mp4"

        for p in (temp_video_only, temp_audio_wav, temp_muxed, self.final_video_path):
            if os.path.exists(p):
                try:
                    os.remove(p)
                except Exception:
                    pass

        # Quiet logger (avoid None)
        try:
            from proglog import ProgressBarLogger
            class QuietLogger(ProgressBarLogger):
                def callback(self, *args, **kwargs): pass
            logger = QuietLogger()
        except Exception:
            logger = "bar"

        # 1) VIDEO-ONLY MP4
        try:
            self.progress.emit("🎬 Writing video-only file...")
            vo = final_video.without_audio()
            vo.write_videofile(
                temp_video_only,
                logger=logger,
                fps=24,
                codec="libx264",
                preset="veryfast",
                threads=1,
                bitrate="2500k",
                audio=False,
                ffmpeg_params=["-pix_fmt", "yuv420p", "-movflags", "+faststart", "-loglevel", "error"],
                verbose=False,
                write_logfile=False,
            )
            if not os.path.exists(temp_video_only) or os.path.getsize(temp_video_only) < 10 * 1024:
                raise RuntimeError("Video-only export failed or file too small")
        except Exception as e:
            try:
                if os.path.exists(temp_video_only): os.remove(temp_video_only)
            except Exception:
                pass
            raise RuntimeError(f"Video-only export failed: {e}")

        # 2) DETERMINE AUDIO SOURCE
        audio_input_path = None
        has_clip_audio = getattr(final_video, "audio", None) is not None \
                         and getattr(final_video.audio, "duration", 0) and final_video.audio.duration > 0

        if has_clip_audio:
            try:
                self.progress.emit("🔊 Writing audio WAV from clip audio...")
                final_video.audio.write_audiofile(
                    temp_audio_wav,
                    logger=logger,
                    codec="pcm_s16le",   # WAV PCM 16-bit
                    fps=48000,
                    nbytes=2,
                    ffmpeg_params=["-ac", "2", "-loglevel", "error"],
                    verbose=False,
                    write_logfile=False,
                )
                if os.path.exists(temp_audio_wav) and os.path.getsize(temp_audio_wav) >= 2 * 1024:
                    audio_input_path = temp_audio_wav
                else:
                    self.progress.emit("⚠️ Clip audio export too small; falling back to provided file (if any).")
            except Exception as e:
                self.progress.emit(f"⚠️ Clip audio export failed ({e}); falling back to provided file (if any).")

        if audio_input_path is None and audio_fallback_path and os.path.exists(audio_fallback_path):
            audio_input_path = audio_fallback_path
            self.progress.emit(f"🎧 Using fallback audio: {audio_input_path}")

        if audio_input_path is None:
            self.progress.emit("⚠️ No usable audio found; delivering video-only output.")
            audio_present = False
        else:
            audio_present = True

        # 3) MUX with explicit mapping; re-encode audio to AAC; -shortest
        try:
            if audio_present:
                self.progress.emit("🔗 Muxing video + audio...")
                cmd = [
                    ffmpeg_exe, "-y",
                    "-i", temp_video_only,
                    "-i", audio_input_path,
                    "-map", "0:v:0",
                    "-map", "1:a:0",
                    "-c:v", "copy",
                    "-c:a", "aac",
                    "-b:a", "192k",
                    "-ar", "48000",
                    "-ac", "2",
                    "-movflags", "+faststart",
                    "-shortest",
                    "-loglevel", "error",
                    temp_muxed,
                ]
                r = subprocess.run(cmd, capture_output=True, text=True, timeout=max(60, int(duration) + 60))
                if r.returncode != 0 or not os.path.exists(temp_muxed):
                    raise RuntimeError(r.stderr.strip() or "ffmpeg mux failed")
            else:
                temp_muxed = temp_video_only
                temp_video_only = None
        except Exception as e:
            raise RuntimeError(f"Muxing failed: {e}")

        # 4) Finalize
        try:
            if not os.path.exists(temp_muxed):
                raise RuntimeError("No output produced after mux")
            file_size = os.path.getsize(temp_muxed)
            if file_size < 10 * 1024:
                raise RuntimeError(f"Output file too small: {file_size} bytes")
            os.replace(temp_muxed, self.final_video_path)
            self.progress.emit(f"✅ Export successful: {file_size // 1024} KB")
        finally:
            for p in (temp_video_only, temp_audio_wav, temp_muxed):
                if p and os.path.exists(p):
                    try:
                        os.remove(p)
                    except Exception:
                        pass

    # No experimental encoder testers; keep export simple and robust.

    def _save_subtitles(self, captions_data: List[Dict]):
        """Save subtitle file in SRT format."""
        try:
            srt_path = os.path.splitext(self.final_video_path)[0] + ".srt"
            save_srt_file(captions_data, srt_path)
        except Exception as e:
            print(f"Warning: Could not save subtitle file: {e}")

    def _cleanup_resources(self):
        """Clean up all video clips and resources."""
        # Deduplicate and close
        seen = set()
        for clip in self.clips_to_cleanup:
            try:
                if clip and hasattr(clip, 'close'):
                    cid = id(clip)
                    if cid not in seen:
                        clip.close()
                        seen.add(cid)
            except Exception:
                pass
        self.clips_to_cleanup.clear()
