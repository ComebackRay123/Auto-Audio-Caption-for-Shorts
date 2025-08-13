# Enhanced Automated Video Editor with PyQt6 GUI, MoviePy, Deepgram, and OpenAI
#
# Author: Enhanced Version
# Date: August 12, 2025
#
# --- SETUP ---
# pip install moviepy deepgram-sdk-v3 PyQt6 openai Pillow numpy

import os
import sys
import json
import random
import numpy as np
import subprocess
import threading
from datetime import datetime

from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QTextEdit,
    QFileDialog, QMessageBox, QLineEdit, QComboBox, QGroupBox, QStatusBar, QMainWindow, QTabWidget,
    QSlider, QCheckBox, QSpinBox, QProgressBar, QSplitter, QFrame, QGridLayout, QScrollArea,
    QButtonGroup, QRadioButton, QColorDialog, QDoubleSpinBox
)
from PyQt6.QtCore import QObject, QThread, pyqtSignal, Qt, QTimer, QSize
from PyQt6.QtGui import QPixmap, QImage, QFont, QIcon, QPalette, QColor

from deepgram import DeepgramClient, SpeakOptions
from openai import OpenAI

# MoviePy
from moviepy.editor import (
    VideoFileClip,
    AudioFileClip,
    CompositeVideoClip,
    ImageClip,
)
from moviepy.video.fx.all import crop, resize

# Pillow
from PIL import Image, ImageDraw, ImageFont

# Pillow 10+ compatibility patch
if not hasattr(Image, 'ANTIALIAS'):
    Image.ANTIALIAS = Image.Resampling.LANCZOS

# --- ENHANCED CONFIGURATION ---
VOICEOVER_AUDIO_PATH = "temp_voiceover.mp3"
CONFIG_FILE = "config.json"
DEFAULT_SCRIPT_TEXT = "Enter your script here, or generate one using the AI prompt below."
FINAL_SIZE = (1080, 1920)  # (w, h) for 9:16 output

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

OPENAI_MODELS = {
    "GPT-4o Mini (Fast & Good)": "gpt-4o-mini",
    "GPT-4o (High Quality)": "gpt-4o",
    "GPT-3.5 Turbo (Fastest)": "gpt-3.5-turbo",
}

TEXT_CASE_OPTIONS = ["Default", "UPPERCASE", "lowercase", "Title Case"]
CAPTION_STYLES = ["Bold", "Outline", "Shadow", "Glow"]
ANIMATION_STYLES = ["None", "Fade In", "Slide Up", "Scale In", "Bounce"]
PRESET_COLORS = ["#FFFFFF", "#FF0000", "#00FF00", "#FFFF00", "#FF00FF", "#00FFFF", "#FFA500", "#FFB6C1"]

# Safe margins (in pixels) to keep captions inside the frame
SAFE_MARGIN_TOP = 60
SAFE_MARGIN_BOTTOM = 120


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


# --- ENHANCED HELPERS ---

def get_random_bold_color():
    return random.choice(PRESET_COLORS)


def load_safe_bold_font(size: int):
    """Try scalable fonts with fallback to default."""
    candidates = [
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
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size), True
            except Exception:
                continue
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size=size), True
    except Exception:
        return ImageFont.load_default(), False


def render_text_with_effects(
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
) -> tuple[Image.Image, int, int]:
    """Enhanced text rendering with multiple effects."""
    font, is_scalable = load_safe_bold_font(font_size)
    if not is_scalable:
        base_size = 12
        font = ImageFont.load_default()

    # Measure text
    dummy = Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    d = ImageDraw.Draw(dummy)
    bbox = d.textbbox((0, 0), text, font=font, stroke_width=stroke_width)
    ink_w = bbox[2] - bbox[0]
    ink_h = bbox[3] - bbox[1]

    try:
        ascent, descent = font.getmetrics()
    except Exception:
        ascent, descent = (ink_h, int(font_size * 0.25))

    extra_padding = max(stroke_width, shadow_offset, glow_radius) * 2
    extra_bottom = descent + extra_padding

    W = ink_w + padding_lr * 2 + extra_padding
    H = ink_h + padding_top + extra_bottom + extra_padding

    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    text_x = padding_lr - bbox[0] + extra_padding // 2
    text_y = padding_top - bbox[1] + extra_padding // 2

    if style == "Shadow":
        # Draw shadow first
        shadow_x = text_x + shadow_offset
        shadow_y = text_y + shadow_offset
        draw.text((shadow_x, shadow_y), text, font=font, fill="black")
        draw.text((text_x, text_y), text, font=font, fill=fill)
    elif style == "Glow":
        # Create glow effect
        for offset in range(glow_radius, 0, -1):
            alpha = int(255 * (1 - offset / glow_radius) * 0.3)
            glow_color = (*ImageColor.getrgb(fill), alpha) if hasattr(ImageColor, 'getrgb') else (255, 255, 255, alpha)
            for dx in range(-offset, offset + 1):
                for dy in range(-offset, offset + 1):
                    if dx * dx + dy * dy <= offset * offset:
                        draw.text((text_x + dx, text_y + dy), text, font=font, fill=glow_color)
        draw.text((text_x, text_y), text, font=font, fill=fill)
    elif style == "Outline":
        draw.text((text_x, text_y), text, font=font, fill=fill,
                  stroke_width=stroke_width, stroke_fill=stroke_color)
    else:  # Bold
        draw.text((text_x, text_y), text, font=font, fill=fill,
                  stroke_width=stroke_width, stroke_fill=stroke_color)

    if not is_scalable:
        scale = max(1, int(font_size / 12))
        img = img.resize((max(1, img.width * scale), max(1, img.height * scale)), Image.ANTIALIAS)
        ink_h *= scale
        padding_top *= scale

    visual_h = ink_h
    top_pad = padding_top + extra_padding // 2
    return img, visual_h, top_pad


def image_to_clip(img: Image.Image) -> ImageClip:
    arr = np.array(img)
    return ImageClip(arr, ismask=False)


def deepgram_tts_save_mp3(script_text: str, api_key: str, model: str, out_path: str) -> None:
    if not api_key:
        raise ValueError("Deepgram API key is missing.")
    try:
        deepgram = DeepgramClient(api_key=api_key)
        options = SpeakOptions(model=model, encoding="mp3")
        deepgram.speak.v("1").save(out_path, {"text": script_text}, options)
    except Exception as e:
        raise Exception(f"Deepgram TTS error: {e}")


def estimate_seconds_from_text(txt: str, words_per_sec: float = 2.5) -> float:
    words = len([w for w in txt.strip().split() if w.strip()])
    return words / max(0.1, words_per_sec)


def deepgram_transcribe_words(api_key: str, audio_path: str):
    if not api_key:
        raise ValueError("Deepgram API key is missing.")
    if not os.path.exists(audio_path):
        raise FileNotFoundError(f"Audio file not found: {audio_path}")
    try:
        deepgram = DeepgramClient(api_key=api_key)
        with open(audio_path, "rb") as f:
            buffer = f.read()
        source = {"buffer": buffer, "mimetype": "audio/mp3"}
        options = {"model": "nova-2-general", "smart_format": True, "punctuate": True}
        resp = deepgram.listen.prerecorded.v("1").transcribe_file(source, options)
        data = json.loads(resp.to_json())
        words = []
        alts = data["results"]["channels"][0]["alternatives"][0]
        for w in alts.get("words", []):
            word_text = w.get("punctuated_word") or w.get("word")
            if word_text:
                words.append({
                    "word": word_text,
                    "start": float(w.get("start", 0.0)),
                    "end": float(w.get("end", 0.0)),
                })
        return words
    except Exception as e:
        raise Exception(f"Deepgram Transcription error: {e}")


def generate_voiceover_and_captions(script_text, api_key, model):
    deepgram_tts_save_mp3(script_text, api_key, model, VOICEOVER_AUDIO_PATH)
    try:
        audio_clip = AudioFileClip(VOICEOVER_AUDIO_PATH)
        audio_duration = float(audio_clip.duration or 0.0)
        audio_clip.close()
    except Exception as e:
        raise Exception(f"Could not open synthesized audio for duration: {e}")

    words = deepgram_transcribe_words(api_key, VOICEOVER_AUDIO_PATH)
    if not words:
        words = [{"word": script_text, "start": 0.0, "end": min(audio_duration, 60.0)}]
    return audio_duration, words


def seconds_to_srt_ts(t):
    if t < 0:
        t = 0
    ms = int(round((t - int(t)) * 1000))
    s = int(t) % 60
    m = (int(t) // 60) % 60
    h = int(t) // 3600
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def save_srt(words, path):
    groups = []
    cur = []
    cur_start = None
    last_end = None
    for w in words:
        wtxt = (w.get("word") or "").strip()
        ws = float(w.get("start", 0.0))
        we = float(w.get("end", ws))
        if not wtxt:
            continue
        if not cur:
            cur = [wtxt];
            cur_start = ws;
            last_end = we
            continue
        if (ws - last_end) <= 0.2 and (we - cur_start) <= 2.2:
            cur.append(wtxt);
            last_end = we
        else:
            groups.append((cur_start, last_end, " ".join(cur)))
            cur = [wtxt];
            cur_start = ws;
            last_end = we
    if cur:
        groups.append((cur_start, last_end, " ".join(cur)))

    with open(path, "w", encoding="utf-8") as f:
        for i, (s, e, text) in enumerate(groups, 1):
            f.write(f"{i}\n")
            f.write(f"{seconds_to_srt_ts(s)} --> {seconds_to_srt_ts(e)}\n")
            f.write(text + "\n\n")


def check_ffmpeg():
    """Check if FFmpeg is available."""
    try:
        subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


class ScriptWorker(QObject):
    finished = pyqtSignal()
    error = pyqtSignal(str)
    success = pyqtSignal(str)

    WPS_CAL = 4.5
    MIN_SEC = 55.0
    MAX_SEC = 60.0

    def __init__(self, api_key, prompt, model):
        super().__init__()
        self.api_key = api_key
        self.prompt = prompt
        self.model = model

    @staticmethod
    def _count_words(txt: str) -> int:
        return len([w for w in txt.strip().split() if w.strip()])

    def _targets(self):
        import math
        min_words = math.ceil(self.MIN_SEC * self.WPS_CAL)
        max_words = math.floor(self.MAX_SEC * self.WPS_CAL)
        mid_words = round((min_words + max_words) / 2)
        return min_words, max_words, mid_words

    def _build_first_messages(self, user_prompt: str):
        min_w, max_w, mid_w = self._targets()
        sys = (
            "You write voiceover scripts for short-form vertical videos.\n"
            "OUTPUT RULES (STRICT):\n"
            f"- Produce ONE continuous narration between {min_w} and {max_w} words (aim ~{mid_w}).\n"
            "- No headings, lists, brackets, speaker names, or stage directions—spoken narration only.\n"
            "- Start with a compelling HOOK in the first sentence.\n"
            "- Body: 3–5 punchy beats; conversational, concrete.\n"
            "- End with a natural closing PLUS a spoken CTA like: 'Subscribe for more videos like this.'\n"
            "- Keep sentences tight; avoid fluff; no emojis."
        )
        usr = f"Topic/angle: {user_prompt}\nWrite the final narration now (stay within the word range)."
        return [
            {"role": "system", "content": sys},
            {"role": "user", "content": usr},
        ]

    def _build_adjust_messages(self, draft: str, too_short: bool):
        min_w, max_w, mid_w = self._targets()
        if too_short:
            sys = (
                f"Expand to land BETWEEN {min_w} and {max_w} words (aim ~{mid_w}). "
                "Preserve tone and flow; keep the hook up front and the spoken subscribe CTA at the end. "
                "Output ONLY the narration—no labels."
            )
        else:
            sys = (
                f"Compress to land BETWEEN {min_w} and {max_w} words (aim ~{mid_w}). "
                "Preserve clarity, the opening hook, and the spoken subscribe CTA. "
                "Output ONLY the narration—no labels."
            )
        return [
            {"role": "system", "content": sys},
            {"role": "user", "content": draft},
        ]

    def run(self):
        try:
            client = OpenAI(api_key=self.api_key)
            min_w, max_w, mid_w = self._targets()

            resp = client.chat.completions.create(
                model=self.model,
                messages=self._build_first_messages(self.prompt),
            )
            script = (resp.choices[0].message.content or "").strip()
            wc = self._count_words(script)

            attempts = 0
            while (wc < min_w or wc > max_w) and attempts < 3:
                msgs = self._build_adjust_messages(script, too_short=(wc < min_w))
                resp = client.chat.completions.create(model=self.model, messages=msgs)
                new_script = (resp.choices[0].message.content or "").strip()
                if new_script:
                    script = new_script
                    wc = self._count_words(script)
                attempts += 1

            if wc > max_w:
                parts = [p.strip() for p in script.split(".") if p.strip()]
                while parts and self._count_words(". ".join(parts) + ".") > max_w:
                    parts.pop()
                if parts:
                    script = ". ".join(parts).rstrip() + "."

            script = " ".join(script.split())
            self.success.emit(script)

        except Exception as e:
            self.error.emit(f"OpenAI API Error: {e}")
        finally:
            self.finished.emit()


class VideoWorker(QObject):
    finished = pyqtSignal()
    error = pyqtSignal(str)
    progress = pyqtSignal(str)
    success = pyqtSignal(str)
    progress_value = pyqtSignal(int)

    def __init__(self, video_path, script_text, deepgram_api_key, deepgram_model, final_video_path,
                 caption_style, use_gpu=True, fast_encode=True):
        super().__init__()
        self.video_path = video_path
        self.script_text = script_text
        self.deepgram_api_key = deepgram_api_key
        self.deepgram_model = deepgram_model
        self.final_video_path = final_video_path
        self.caption_style = caption_style
        self.use_gpu = use_gpu
        self.fast_encode = fast_encode

    def run(self):
        MAX_VOICEOVER_SECS = 60.0
        original_clip = None
        cropped_clip = None
        final_clip = None
        voiceover_clip = None
        final_video = None
        text_clips = []

        try:
            self.progress.emit("🎙️ Generating voiceover...")
            self.progress_value.emit(10)

            audio_duration, captions_data = generate_voiceover_and_captions(
                self.script_text, self.deepgram_api_key, self.deepgram_model
            )

            if audio_duration <= 0:
                raise ValueError("Synthesized audio duration is 0s.")

            final_dur = min(audio_duration, MAX_VOICEOVER_SECS)
            if audio_duration > MAX_VOICEOVER_SECS:
                self.progress.emit(f"⚠️ Audio is {audio_duration:.1f}s — trimming to {MAX_VOICEOVER_SECS:.1f}s.")

            # Trim captions
            trimmed_words = []
            for w in captions_data:
                s = float(w.get("start", 0.0))
                e = float(w.get("end", s))
                if s >= final_dur:
                    break
                trimmed_words.append({
                    "word": str(w.get("word", "")),
                    "start": s,
                    "end": min(e, final_dur),
                })
            captions_data = trimmed_words

            self.progress.emit("✂️ Processing video...")
            self.progress_value.emit(25)

            original_clip = VideoFileClip(self.video_path)
            (w, h) = original_clip.size
            target_ratio = 9.0 / 16.0
            crop_width = h * target_ratio
            if crop_width > w:
                crop_width = w
            x_center = w / 2
            x1 = x_center - (crop_width / 2)

            cropped_clip = crop(original_clip, x1=x1, width=crop_width)
            final_clip = resize(cropped_clip, newsize=FINAL_SIZE).subclip(0, final_dur)
            voiceover_clip = AudioFileClip(VOICEOVER_AUDIO_PATH).subclip(0, final_dur)

            self.progress.emit("✍️ Rendering captions...")
            self.progress_value.emit(50)

            vid_w, vid_h = FINAL_SIZE
            y_center = int(vid_h * self.caption_style['position'])
            case_opt = self.caption_style['case']
            font_size = int(self.caption_style.get('font_size', 110))
            style = self.caption_style.get('style', 'Bold')
            text_color = self.caption_style.get('color', '#FFFFFF')

            _render_cache = {}

            for wd in captions_data:
                word = str(wd.get('word', '')).strip()
                start = float(wd.get('start', 0.0))
                end = float(wd.get('end', start))
                dur = max(0.0, end - start)

                if not word or dur <= 0:
                    continue

                if case_opt == 'UPPERCASE':
                    word = word.upper()
                elif case_opt == 'lowercase':
                    word = word.lower()
                elif case_opt == 'Title Case':
                    word = word.title()

                key = (word, font_size, style, text_color)
                triple = _render_cache.get(key)
                if triple is None:
                    triple = render_text_with_effects(
                        text=word,
                        font_size=font_size,
                        fill=text_color,
                        stroke_color="black",
                        stroke_width=4,
                        padding_lr=10,
                        padding_top=10,
                        style=style,
                    )
                    _render_cache[key] = triple

                img, visual_h, top_pad = triple

                y_top_visual = y_center - visual_h // 2
                y_top = y_top_visual - top_pad
                y_top = clamp(y_top, SAFE_MARGIN_TOP, vid_h - SAFE_MARGIN_BOTTOM - img.height)

                clip = image_to_clip(img).set_start(start).set_duration(dur)
                clip = clip.set_position(("center", y_top))
                text_clips.append(clip)

            self.progress.emit("🎬 Exporting final video...")
            self.progress_value.emit(75)

            out_dir = os.path.dirname(self.final_video_path) or "."
            os.makedirs(out_dir, exist_ok=True)
            tmp_path = self.final_video_path + ".tmp.mp4"

            for p in (tmp_path, self.final_video_path):
                if os.path.exists(p):
                    try:
                        os.remove(p)
                    except:
                        pass

            layers = [final_clip] + text_clips if text_clips else [final_clip]
            final_video = CompositeVideoClip(layers)
            final_video.audio = voiceover_clip

            # Enhanced encoding options with macOS compatibility
            import platform
            system = platform.system().lower()

            # Default codec and parameters
            codec = "libx264"
            ffmpeg_params = ["-movflags", "+faststart", "-pix_fmt", "yuv420p"]

            # GPU acceleration logic with proper fallbacks
            if self.use_gpu:
                if system == "darwin":  # macOS
                    # Try VideoToolbox hardware acceleration first
                    try:
                        # Test if VideoToolbox encoder is available
                        test_result = subprocess.run(
                            ['ffmpeg', '-f', 'lavfi', '-i', 'testsrc=duration=1:size=320x240:rate=1',
                             '-t', '1', '-c:v', 'h264_videotoolbox', '-f', 'null', '-'],
                            capture_output=True, timeout=5
                        )
                        if test_result.returncode == 0:
                            codec = "h264_videotoolbox"
                            ffmpeg_params.extend(["-allow_sw", "1"])  # Allow software fallback
                            self.progress.emit("🚀 Using macOS VideoToolbox hardware acceleration")
                        else:
                            self.progress.emit("⚠️ VideoToolbox not available, using software encoding")
                    except (subprocess.TimeoutExpired, subprocess.CalledProcessError, FileNotFoundError):
                        self.progress.emit("⚠️ Hardware acceleration test failed, using software encoding")

                elif system == "linux":
                    # Try NVIDIA NVENC first, then VAAPI
                    try:
                        # Test NVENC
                        test_result = subprocess.run(
                            ['ffmpeg', '-f', 'lavfi', '-i', 'testsrc=duration=1:size=320x240:rate=1',
                             '-t', '1', '-c:v', 'h264_nvenc', '-f', 'null', '-'],
                            capture_output=True, timeout=5
                        )
                        if test_result.returncode == 0:
                            codec = "h264_nvenc"
                            ffmpeg_params.extend(["-preset", "fast"])
                            self.progress.emit("🚀 Using NVIDIA NVENC hardware acceleration")
                        else:
                            # Try VAAPI
                            test_result = subprocess.run(
                                ['ffmpeg', '-f', 'lavfi', '-i', 'testsrc=duration=1:size=320x240:rate=1',
                                 '-t', '1', '-c:v', 'h264_vaapi', '-f', 'null', '-'],
                                capture_output=True, timeout=5
                            )
                            if test_result.returncode == 0:
                                codec = "h264_vaapi"
                                self.progress.emit("🚀 Using VAAPI hardware acceleration")
                            else:
                                self.progress.emit("⚠️ Hardware acceleration not available, using software encoding")
                    except (subprocess.TimeoutExpired, subprocess.CalledProcessError, FileNotFoundError):
                        self.progress.emit("⚠️ Hardware acceleration test failed, using software encoding")

                elif system == "windows":
                    # Try NVENC first, then fallback to software
                    try:
                        test_result = subprocess.run(
                            ['ffmpeg', '-f', 'lavfi', '-i', 'testsrc=duration=1:size=320x240:rate=1',
                             '-t', '1', '-c:v', 'h264_nvenc', '-f', 'null', '-'],
                            capture_output=True, timeout=5
                        )
                        if test_result.returncode == 0:
                            codec = "h264_nvenc"
                            ffmpeg_params.extend(["-preset", "fast"])
                            self.progress.emit("🚀 Using NVIDIA NVENC hardware acceleration")
                        else:
                            self.progress.emit("⚠️ NVENC not available, using software encoding")
                    except (subprocess.TimeoutExpired, subprocess.CalledProcessError, FileNotFoundError):
                        self.progress.emit("⚠️ Hardware acceleration test failed, using software encoding")

            # Set encoding preset based on fast_encode setting
            if self.fast_encode:
                preset = "ultrafast" if codec == "libx264" else None
            else:
                preset = "medium" if codec == "libx264" else None

            # Additional codec-specific parameters
            if codec == "libx264":
                ffmpeg_params.extend(["-crf", "23"])  # Good quality/size balance
            elif codec == "h264_videotoolbox":
                ffmpeg_params.extend(["-b:v", "5000k"])  # Set bitrate for VideoToolbox
            elif codec == "h264_nvenc":
                ffmpeg_params.extend(["-b:v", "5000k", "-maxrate", "7500k", "-bufsize", "10000k"])

            try:
                # Write video file with error handling
                final_video.write_videofile(
                    tmp_path,
                    fps=30,
                    codec=codec,
                    audio_codec="aac",
                    preset=preset,
                    threads=0,
                    temp_audiofile="temp-audio.m4a",
                    remove_temp=True,
                    ffmpeg_params=ffmpeg_params,
                    logger=None
                )
            except Exception as video_write_error:
                # If hardware encoding fails, try software fallback
                if codec != "libx264":
                    self.progress.emit("⚠️ Hardware encoding failed, retrying with software encoding...")
                    codec = "libx264"
                    preset = "ultrafast" if self.fast_encode else "medium"
                    ffmpeg_params = ["-movflags", "+faststart", "-pix_fmt", "yuv420p", "-crf", "23"]

                    final_video.write_videofile(
                        tmp_path,
                        fps=30,
                        codec=codec,
                        audio_codec="aac",
                        preset=preset,
                        threads=0,
                        temp_audiofile="temp-audio.m4a",
                        remove_temp=True,
                        ffmpeg_params=ffmpeg_params,
                        logger=None
                    )
                else:
                    # Re-raise the original error if already using software encoding
                    raise video_write_error

            # Cleanup
            try:
                final_video.close()
            except:
                pass
            for c in text_clips:
                try:
                    c.close()
                except:
                    pass
            try:
                voiceover_clip.close()
                final_clip.close()
                cropped_clip.close()
                original_clip.close()
            except:
                pass

            # Validate and move
            size_bytes = os.path.getsize(tmp_path) if os.path.exists(tmp_path) else 0
            if size_bytes < 1024 * 50:
                raise RuntimeError(f"Output appears truncated (size={size_bytes} bytes).")

            try:
                _probe = VideoFileClip(tmp_path)
                _ = _probe.duration
                _probe.close()
            except Exception as e:
                raise RuntimeError(f"Output validation failed: {e}")

            os.replace(tmp_path, self.final_video_path)

            # Save SRT
            try:
                srt_path = os.path.splitext(self.final_video_path)[0] + ".srt"
                save_srt(captions_data, srt_path)
            except Exception:
                pass

            self.progress_value.emit(100)
            self.success.emit(f"✨ Done! Video saved to {self.final_video_path}")

        except Exception as e:
            self.error.emit(f"Error: {e}")
        finally:
            # Cleanup all clips
            for clip in [final_video, voiceover_clip, final_clip, cropped_clip, original_clip] + text_clips:
                try:
                    if clip:
                        clip.close()
                except:
                    pass
            try:
                if os.path.exists(VOICEOVER_AUDIO_PATH):
                    os.remove(VOICEOVER_AUDIO_PATH)
            except:
                pass
            self.finished.emit()

class VideoEditorApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.input_video_path = ""
        self.thread = None
        self.worker = None
        self.initUI()
        self.load_settings()
        self.check_system()

    def check_system(self):
        """Check system capabilities."""
        if not check_ffmpeg():
            QMessageBox.warning(self, "FFmpeg Not Found",
                                "FFmpeg is not installed or not in PATH. Video processing may fail.")

    def initUI(self):
        self.setWindowTitle("Video Editor Pro - Enhanced Edition")
        self.setGeometry(100, 100, 1200, 900)

        # Enhanced modern dark theme
        self.setStyleSheet("""
            QMainWindow, QWidget { 
                background-color: #1e1e1e; 
                color: #ffffff; 
                font-family: 'Segoe UI', 'Ubuntu', sans-serif;
                font-size: 13px; 
            }
            QTabWidget::pane { 
                border: 1px solid #3c3c3c; 
                background-color: #2d2d2d;
                border-radius: 8px;
            }
            QTabBar::tab { 
                background: #3c3c3c; 
                color: #cccccc; 
                padding: 12px 20px; 
                margin-right: 2px;
                border-top-left-radius: 6px; 
                border-top-right-radius: 6px; 
                font-weight: 500;
            }
            QTabBar::tab:selected { 
                background: #2d2d2d; 
                color: #ffffff; 
                border-bottom: 2px solid #007ACC;
            }
            QTabBar::tab:hover:!selected {
                background: #404040;
                color: #ffffff;
            }
            QGroupBox { 
                font-size: 14px; 
                font-weight: 600; 
                border: 2px solid #4a4a4a; 
                border-radius: 8px; 
                margin-top: 12px;
                padding-top: 8px;
                background-color: #252525;
            }
            QGroupBox::title { 
                subcontrol-origin: margin; 
                subcontrol-position: top left; 
                padding: 0 8px;
                color: #ffffff;
                left: 10px;
            }
            QPushButton { 
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #0078d7, stop:1 #005a9e); 
                border: none; 
                padding: 12px 20px; 
                border-radius: 6px;
                font-weight: 500;
                font-size: 13px;
            }
            QPushButton:hover { 
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #106ebe, stop:1 #005a9e); 
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #005a9e, stop:1 #004578);
            }
            QPushButton:disabled { 
                background-color: #555555; 
                color: #888888;
            }
            #ClearButton { 
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #d13438, stop:1 #a32317); 
            }
            #ClearButton:hover { 
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #e74c3c, stop:1 #c0392b); 
            }
            #GenerateButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #27ae60, stop:1 #229954);
                font-size: 14px;
                font-weight: 600;
                padding: 15px 25px;
            }
            #GenerateButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #2ecc71, stop:1 #27ae60);
            }
            QLabel { 
                font-size: 13px; 
                color: #e0e0e0;
                font-weight: normal; 
            }
            QLineEdit, QComboBox, QTextEdit, QSpinBox, QDoubleSpinBox { 
                background-color: #3c3c3c; 
                border: 2px solid #555555; 
                border-radius: 6px; 
                padding: 8px 12px;
                color: #ffffff;
                font-size: 13px;
            }
            QLineEdit:focus, QComboBox:focus, QTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {
                border-color: #007ACC;
                background-color: #404040;
            }
            QSlider::groove:horizontal { 
                border: 1px solid #555; 
                height: 10px; 
                background: #3c3c3c; 
                margin: 2px 0; 
                border-radius: 5px;
            }
            QSlider::handle:horizontal { 
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #007ACC, stop:1 #005a9e); 
                border: 2px solid #005a9e; 
                width: 20px; 
                margin: -6px 0; 
                border-radius: 10px; 
            }
            QSlider::handle:horizontal:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                    stop:0 #106ebe, stop:1 #007ACC);
            }
            QProgressBar {
                border: 2px solid #555555;
                border-radius: 8px;
                text-align: center;
                background-color: #3c3c3c;
                color: #ffffff;
                font-weight: 500;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                    stop:0 #007ACC, stop:1 #106ebe);
                border-radius: 6px;
            }
            #PreviewLabel { 
                border: 3px solid #007ACC; 
                background-color: #000000; 
                border-radius: 8px;
            }
            QCheckBox {
                spacing: 8px;
                color: #e0e0e0;
                font-size: 13px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
            }
            QCheckBox::indicator:unchecked {
                border: 2px solid #555555;
                background-color: #3c3c3c;
                border-radius: 3px;
            }
            QCheckBox::indicator:checked {
                border: 2px solid #007ACC;
                background-color: #007ACC;
                border-radius: 3px;
            }
            QRadioButton {
                spacing: 8px;
                color: #e0e0e0;
                font-size: 13px;
            }
            QRadioButton::indicator {
                width: 16px;
                height: 16px;
            }
            QRadioButton::indicator:unchecked {
                border: 2px solid #555555;
                background-color: #3c3c3c;
                border-radius: 8px;
            }
            QRadioButton::indicator:checked {
                border: 2px solid #007ACC;
                background-color: #007ACC;
                border-radius: 8px;
            }
            QScrollArea {
                border: 1px solid #4a4a4a;
                border-radius: 6px;
                background-color: #2d2d2d;
            }
            QSplitter::handle {
                background-color: #4a4a4a;
            }
            QFrame {
                border: 1px solid #4a4a4a;
                border-radius: 6px;
                background-color: #2d2d2d;
            }
        """)

        # Create main tabs
        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        # Create tabs
        self.create_editor_tab()
        self.create_settings_tab()
        self.create_advanced_tab()

        # Status bar with progress
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setFixedWidth(200)
        self.status_bar.addPermanentWidget(self.progress_bar)

        self.status_bar.showMessage("Ready - Select video and generate script to begin")

    def create_editor_tab(self):
        """Create the main editor tab with enhanced UI."""
        self.editor_tab = QWidget()
        self.tabs.addTab(self.editor_tab, "📹 Editor")

        # Main splitter for better layout
        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.editor_tab.setLayout(QHBoxLayout())
        self.editor_tab.layout().addWidget(main_splitter)

        # Left panel
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)

        # AI Script Generation Group
        ai_group = QGroupBox("🤖 AI Script Generation")
        ai_layout = QVBoxLayout(ai_group)

        # Script length controls
        length_layout = QHBoxLayout()
        length_layout.addWidget(QLabel("Target Length:"))
        self.combo_script_length = QComboBox()
        self.combo_script_length.addItems(["30 seconds", "45 seconds", "60 seconds", "Custom"])
        length_layout.addWidget(self.combo_script_length)
        ai_layout.addLayout(length_layout)

        ai_layout.addWidget(QLabel("Enter a prompt to generate a script:"))
        self.line_edit_prompt = QLineEdit()
        self.line_edit_prompt.setPlaceholderText(
            "e.g., 'Create an engaging video about space exploration with surprising facts'")
        ai_layout.addWidget(self.line_edit_prompt)

        # Script style options
        style_layout = QHBoxLayout()
        style_layout.addWidget(QLabel("Style:"))
        self.combo_script_style = QComboBox()
        self.combo_script_style.addItems(["Conversational", "Educational", "Entertaining", "Professional", "Casual"])
        style_layout.addWidget(self.combo_script_style)
        ai_layout.addLayout(style_layout)

        self.button_generate_script = QPushButton("🚀 Generate Script with AI")
        self.button_generate_script.setObjectName("GenerateButton")
        self.button_generate_script.clicked.connect(self.start_script_generation)
        ai_layout.addWidget(self.button_generate_script)

        left_layout.addWidget(ai_group)

        # Video Input Group
        video_group = QGroupBox("📁 Video Input")
        video_layout = QVBoxLayout(video_group)

        self.button_select_video = QPushButton("📂 Select Video File")
        self.button_select_video.clicked.connect(self.select_video_file)
        video_layout.addWidget(self.button_select_video)

        self.label_video_path = QLabel("No video selected")
        self.label_video_path.setStyleSheet("color: #888888; font-style: italic;")
        video_layout.addWidget(self.label_video_path)

        # Video info display
        self.label_video_info = QLabel("")
        self.label_video_info.setStyleSheet("color: #cccccc; font-size: 11px;")
        video_layout.addWidget(self.label_video_info)

        left_layout.addWidget(video_group)

        # Script Editor Group
        script_group = QGroupBox("📝 Script Editor")
        script_layout = QVBoxLayout(script_group)

        # Script tools
        script_tools = QHBoxLayout()
        self.button_clear_script = QPushButton("🗑️ Clear")
        self.button_clear_script.clicked.connect(lambda: self.textbox_script.clear())
        self.button_save_script = QPushButton("💾 Save")
        self.button_save_script.clicked.connect(self.save_script)
        self.button_load_script = QPushButton("📂 Load")
        self.button_load_script.clicked.connect(self.load_script)

        script_tools.addWidget(self.button_clear_script)
        script_tools.addWidget(self.button_save_script)
        script_tools.addWidget(self.button_load_script)
        script_tools.addStretch()

        # Word count display
        self.label_word_count = QLabel("Words: 0")
        self.label_word_count.setStyleSheet("color: #007ACC; font-weight: 500;")
        script_tools.addWidget(self.label_word_count)

        script_layout.addLayout(script_tools)

        self.textbox_script = QTextEdit()
        self.textbox_script.setPlaceholderText("Your video script will appear here...")
        self.textbox_script.textChanged.connect(self.update_word_count)
        script_layout.addWidget(self.textbox_script)

        left_layout.addWidget(script_group)

        main_splitter.addWidget(left_panel)

        # Right panel
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)

        # Caption Styling & Preview Group
        style_group = QGroupBox("🎨 Caption Styling & Preview")
        style_layout = QHBoxLayout(style_group)

        # Style controls
        controls_frame = QFrame()
        controls_layout = QVBoxLayout(controls_frame)

        # Position control
        pos_layout = QHBoxLayout()
        pos_layout.addWidget(QLabel("Vertical Position:"))
        self.label_position_value = QLabel("80%")
        pos_layout.addWidget(self.label_position_value)
        controls_layout.addLayout(pos_layout)

        self.slider_position = QSlider(Qt.Orientation.Horizontal)
        self.slider_position.setRange(10, 90)
        self.slider_position.setValue(80)
        self.slider_position.valueChanged.connect(self.update_position_label)
        self.slider_position.valueChanged.connect(self.update_preview)
        controls_layout.addWidget(self.slider_position)

        # Font size control
        font_layout = QHBoxLayout()
        font_layout.addWidget(QLabel("Font Size:"))
        self.spinbox_fontsize = QSpinBox()
        self.spinbox_fontsize.setRange(24, 200)
        self.spinbox_fontsize.setValue(110)
        self.spinbox_fontsize.setSuffix("px")
        self.spinbox_fontsize.valueChanged.connect(self.update_preview)
        font_layout.addWidget(self.spinbox_fontsize)
        controls_layout.addLayout(font_layout)

        # Text case
        controls_layout.addWidget(QLabel("Text Case:"))
        self.combo_case = QComboBox()
        self.combo_case.addItems(TEXT_CASE_OPTIONS)
        self.combo_case.currentTextChanged.connect(self.update_preview)
        controls_layout.addWidget(self.combo_case)

        # Caption style
        controls_layout.addWidget(QLabel("Caption Style:"))
        self.combo_caption_style = QComboBox()
        self.combo_caption_style.addItems(CAPTION_STYLES)
        self.combo_caption_style.currentTextChanged.connect(self.update_preview)
        controls_layout.addWidget(self.combo_caption_style)

        # Text color
        color_layout = QHBoxLayout()
        color_layout.addWidget(QLabel("Text Color:"))
        self.button_text_color = QPushButton()
        self.button_text_color.setFixedSize(30, 25)
        self.button_text_color.setStyleSheet(
            "background-color: #FFFFFF; border: 2px solid #555555; border-radius: 4px;")
        self.button_text_color.clicked.connect(self.choose_text_color)
        self.current_text_color = "#FFFFFF"
        color_layout.addWidget(self.button_text_color)
        color_layout.addStretch()
        controls_layout.addLayout(color_layout)

        # Animation style
        controls_layout.addWidget(QLabel("Animation:"))
        self.combo_animation = QComboBox()
        self.combo_animation.addItems(ANIMATION_STYLES)
        controls_layout.addWidget(self.combo_animation)

        # Random colors checkbox
        self.checkbox_random_colors = QCheckBox("Use Random Colors")
        self.checkbox_random_colors.setChecked(True)
        self.checkbox_random_colors.toggled.connect(self.update_preview)
        controls_layout.addWidget(self.checkbox_random_colors)

        controls_layout.addStretch()
        style_layout.addWidget(controls_frame)

        # Preview area
        preview_frame = QFrame()
        preview_layout = QVBoxLayout(preview_frame)
        preview_layout.addWidget(QLabel("Preview:", styleSheet="font-weight: 600; margin-bottom: 8px;"))

        self.preview_label = QLabel()
        self.preview_label.setObjectName("PreviewLabel")
        self.preview_label.setFixedSize(270, 480)  # 9:16 aspect ratio
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        preview_layout.addWidget(self.preview_label, alignment=Qt.AlignmentFlag.AlignCenter)

        # Preview text input
        preview_input_layout = QHBoxLayout()
        preview_input_layout.addWidget(QLabel("Preview Text:"))
        self.line_edit_preview_text = QLineEdit("Sample Text")
        self.line_edit_preview_text.textChanged.connect(self.update_preview)
        preview_input_layout.addWidget(self.line_edit_preview_text)
        preview_layout.addLayout(preview_input_layout)

        style_layout.addWidget(preview_frame)
        right_layout.addWidget(style_group)

        # Generation Controls
        gen_group = QGroupBox("⚡ Video Generation")
        gen_layout = QVBoxLayout(gen_group)

        # Performance options
        perf_layout = QHBoxLayout()
        self.checkbox_gpu = QCheckBox("Use GPU Acceleration")
        self.checkbox_gpu.setChecked(True)
        self.checkbox_fast_encode = QCheckBox("Fast Encoding")
        self.checkbox_fast_encode.setChecked(True)
        perf_layout.addWidget(self.checkbox_gpu)
        perf_layout.addWidget(self.checkbox_fast_encode)
        gen_layout.addLayout(perf_layout)

        # Generation button
        self.button_generate_video = QPushButton("🎬 Generate Video")
        self.button_generate_video.setObjectName("GenerateButton")
        self.button_generate_video.clicked.connect(self.start_video_processing)
        self.button_generate_video.setFixedHeight(50)
        gen_layout.addWidget(self.button_generate_video)

        right_layout.addWidget(gen_group)

        main_splitter.addWidget(right_panel)
        main_splitter.setSizes([400, 500])

    def create_settings_tab(self):
        """Create settings tab with enhanced organization."""
        self.settings_tab = QWidget()
        self.tabs.addTab(self.settings_tab, "⚙️ Settings")
        settings_layout = QVBoxLayout(self.settings_tab)

        # API Configuration
        api_group = QGroupBox("🔑 API Configuration")
        api_layout = QGridLayout(api_group)

        # Deepgram settings
        api_layout.addWidget(QLabel("Deepgram API Key:"), 0, 0)
        self.line_edit_deepgram_key = QLineEdit()
        self.line_edit_deepgram_key.setEchoMode(QLineEdit.EchoMode.Password)
        self.line_edit_deepgram_key.setPlaceholderText("Enter your Deepgram API key")
        api_layout.addWidget(self.line_edit_deepgram_key, 0, 1)

        api_layout.addWidget(QLabel("Voice Model:"), 1, 0)
        self.combo_deepgram_model = QComboBox()
        self.combo_deepgram_model.addItems(DEEPGRAM_VOICES.keys())
        api_layout.addWidget(self.combo_deepgram_model, 1, 1)

        # OpenAI settings
        api_layout.addWidget(QLabel("OpenAI API Key:"), 2, 0)
        self.line_edit_openai_key = QLineEdit()
        self.line_edit_openai_key.setEchoMode(QLineEdit.EchoMode.Password)
        self.line_edit_openai_key.setPlaceholderText("Enter your OpenAI API key")
        api_layout.addWidget(self.line_edit_openai_key, 2, 1)

        api_layout.addWidget(QLabel("Script Model:"), 3, 0)
        self.combo_openai_model = QComboBox()
        self.combo_openai_model.addItems(OPENAI_MODELS.keys())
        api_layout.addWidget(self.combo_openai_model, 3, 1)

        settings_layout.addWidget(api_group)

        # Output Configuration
        output_group = QGroupBox("📁 Output Configuration")
        output_layout = QGridLayout(output_group)

        output_layout.addWidget(QLabel("Output Folder:"), 0, 0)
        self.line_edit_output_folder = QLineEdit()
        self.line_edit_output_folder.setReadOnly(True)
        self.line_edit_output_folder.setPlaceholderText("Select output folder...")
        output_layout.addWidget(self.line_edit_output_folder, 0, 1)

        self.button_select_folder = QPushButton("Browse...")
        self.button_select_folder.clicked.connect(self.select_output_folder)
        output_layout.addWidget(self.button_select_folder, 0, 2)

        # Auto-naming options
        output_layout.addWidget(QLabel("Auto-naming:"), 1, 0)
        self.checkbox_auto_timestamp = QCheckBox("Include timestamp in filename")
        self.checkbox_auto_timestamp.setChecked(True)
        output_layout.addWidget(self.checkbox_auto_timestamp, 1, 1)

        settings_layout.addWidget(output_group)

        # Actions
        actions_layout = QHBoxLayout()
        self.button_clear_settings = QPushButton("🗑️ Clear All Settings")
        self.button_clear_settings.setObjectName("ClearButton")
        self.button_clear_settings.clicked.connect(self.clear_settings)

        self.button_test_apis = QPushButton("🧪 Test API Connections")
        self.button_test_apis.clicked.connect(self.test_apis)

        actions_layout.addWidget(self.button_clear_settings)
        actions_layout.addWidget(self.button_test_apis)
        actions_layout.addStretch()

        settings_layout.addLayout(actions_layout)
        settings_layout.addStretch()

    def create_advanced_tab(self):
        """Create advanced settings tab."""
        self.advanced_tab = QWidget()
        self.tabs.addTab(self.advanced_tab, "🔧 Advanced")
        advanced_layout = QVBoxLayout(self.advanced_tab)

        # Video Processing Options
        video_group = QGroupBox("🎥 Video Processing")
        video_layout = QGridLayout(video_group)

        video_layout.addWidget(QLabel("Output Resolution:"), 0, 0)
        self.combo_resolution = QComboBox()
        self.combo_resolution.addItems(["1080x1920 (Full HD)", "720x1280 (HD)", "540x960 (SD)"])
        video_layout.addWidget(self.combo_resolution, 0, 1)

        video_layout.addWidget(QLabel("Frame Rate:"), 1, 0)
        self.spinbox_fps = QSpinBox()
        self.spinbox_fps.setRange(24, 60)
        self.spinbox_fps.setValue(30)
        self.spinbox_fps.setSuffix(" fps")
        video_layout.addWidget(self.spinbox_fps, 1, 1)

        video_layout.addWidget(QLabel("Encoding Quality:"), 2, 0)
        self.combo_quality = QComboBox()
        self.combo_quality.addItems(["Ultra Fast", "Fast", "Medium", "Slow", "High Quality"])
        self.combo_quality.setCurrentText("Fast")
        video_layout.addWidget(self.combo_quality, 2, 1)

        advanced_layout.addWidget(video_group)

        # Caption Advanced Options
        caption_group = QGroupBox("📝 Advanced Caption Options")
        caption_layout = QGridLayout(caption_group)

        caption_layout.addWidget(QLabel("Max Caption Duration:"), 0, 0)
        self.spinbox_max_duration = QDoubleSpinBox()
        self.spinbox_max_duration.setRange(0.5, 5.0)
        self.spinbox_max_duration.setValue(2.5)
        self.spinbox_max_duration.setSuffix(" sec")
        caption_layout.addWidget(self.spinbox_max_duration, 0, 1)

        caption_layout.addWidget(QLabel("Caption Grouping:"), 1, 0)
        self.combo_grouping = QComboBox()
        self.combo_grouping.addItems(["By Word", "By Phrase", "By Sentence"])
        self.combo_grouping.setCurrentText("By Word")
        caption_layout.addWidget(self.combo_grouping, 1, 1)

        self.checkbox_export_srt = QCheckBox("Export SRT subtitle file")
        self.checkbox_export_srt.setChecked(True)
        caption_layout.addWidget(self.checkbox_export_srt, 2, 0, 1, 2)

        advanced_layout.addWidget(caption_group)

        # System Information
        system_group = QGroupBox("💻 System Information")
        system_layout = QVBoxLayout(system_group)

        self.label_system_info = QLabel()
        self.update_system_info()
        system_layout.addWidget(self.label_system_info)

        advanced_layout.addWidget(system_group)
        advanced_layout.addStretch()

    # UI Helper Methods
    def update_position_label(self, value):
        self.label_position_value.setText(f"{value}%")

    def update_word_count(self):
        text = self.textbox_script.toPlainText()
        word_count = len([w for w in text.split() if w.strip()])
        self.label_word_count.setText(f"Words: {word_count}")

        # Estimate duration
        estimated_duration = word_count / 2.5  # words per second
        if estimated_duration > 0:
            self.label_word_count.setText(f"Words: {word_count} (~{estimated_duration:.1f}s)")

    def update_system_info(self):
        try:
            import platform
            import psutil

            system_info = f"""
            OS: {platform.system()} {platform.release()}
            Python: {platform.python_version()}
            CPU Cores: {psutil.cpu_count(logical=True)}
            RAM: {psutil.virtual_memory().total // (1024 ** 3)} GB
            FFmpeg: {'✅ Available' if check_ffmpeg() else '❌ Not Found'}
            """
            self.label_system_info.setText(system_info.strip())
        except ImportError:
            self.label_system_info.setText("System information requires psutil package")

    def choose_text_color(self):
        color = QColorDialog.getColor(QColor(self.current_text_color), self, "Choose Text Color")
        if color.isValid():
            self.current_text_color = color.name()
            self.button_text_color.setStyleSheet(
                f"background-color: {self.current_text_color}; border: 2px solid #555555; border-radius: 4px;")
            self.update_preview()

    def _render_preview_pixmap(self, sample_text: str) -> QPixmap:
        """Enhanced preview rendering with all style options."""
        base = Image.new("RGB", FINAL_SIZE, (0, 0, 0))

        text_color = get_random_bold_color() if self.checkbox_random_colors.isChecked() else self.current_text_color
        style = self.combo_caption_style.currentText()

        # Apply text case
        case = self.combo_case.currentText()
        if case == 'UPPERCASE':
            sample_text = sample_text.upper()
        elif case == 'lowercase':
            sample_text = sample_text.lower()
        elif case == 'Title Case':
            sample_text = sample_text.title()

        img, visual_h, top_pad = render_text_with_effects(
            text=sample_text,
            font_size=int(self.spinbox_fontsize.value()),
            fill=text_color,
            stroke_color="black",
            stroke_width=4,
            padding_lr=10,
            padding_top=10,
            style=style,
        )

        x = (FINAL_SIZE[0] - img.width) // 2
        y_center = int(FINAL_SIZE[1] * (self.slider_position.value() / 100.0))
        y_top_visual = y_center - visual_h // 2
        y_top = y_top_visual - top_pad
        y_top = clamp(y_top, SAFE_MARGIN_TOP, FINAL_SIZE[1] - SAFE_MARGIN_BOTTOM - img.height)

        base.paste(img, (x, y_top), img)

        # Downscale to preview
        pw, ph = self.preview_label.width(), self.preview_label.height()
        preview_img = base.resize((pw, ph), Image.ANTIALIAS)

        qimg = QImage(preview_img.tobytes(), pw, ph, pw * 3, QImage.Format.Format_RGB888)
        return QPixmap.fromImage(qimg)

    def update_preview(self):
        sample_text = self.line_edit_preview_text.text() or "Sample Text"
        pixmap = self._render_preview_pixmap(sample_text)
        self.preview_label.setPixmap(pixmap)

    # File Operations
    def select_video_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select a Video File", "",
            "Video Files (*.mp4 *.mov *.avi *.mkv *.wmv *.flv);;All Files (*)"
        )
        if path:
            self.set_video_path(path)

    def set_video_path(self, path):
        self.input_video_path = path
        filename = os.path.basename(path)
        self.label_video_path.setText(filename)
        self.label_video_path.setStyleSheet("color: #ffffff; font-weight: 500;")

        # Try to get video info
        try:
            clip = VideoFileClip(path)
            duration = clip.duration
            fps = clip.fps
            size = clip.size
            clip.close()

            self.label_video_info.setText(
                f"Duration: {duration:.1f}s | Size: {size[0]}x{size[1]} | FPS: {fps:.1f}"
            )
        except Exception as e:
            self.label_video_info.setText("Could not read video information")

    def select_output_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Output Folder")
        if folder:
            self.line_edit_output_folder.setText(folder)

    def save_script(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Save Script", "", "Text Files (*.txt);;All Files (*)"
        )
        if path:
            try:
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(self.textbox_script.toPlainText())
                self.status_bar.showMessage(f"Script saved to {os.path.basename(path)}", 3000)
            except Exception as e:
                self.show_error(f"Could not save script: {e}")

    def load_script(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Load Script", "", "Text Files (*.txt);;All Files (*)"
        )
        if path:
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    content = f.read()
                self.textbox_script.setPlainText(content)
                self.status_bar.showMessage(f"Script loaded from {os.path.basename(path)}", 3000)
            except Exception as e:
                self.show_error(f"Could not load script: {e}")

    def test_apis(self):
        """Test API connections."""
        deepgram_key = self.line_edit_deepgram_key.text().strip()
        openai_key = self.line_edit_openai_key.text().strip()

        results = []

        # Test OpenAI
        if openai_key:
            try:
                client = OpenAI(api_key=openai_key)
                response = client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[{"role": "user", "content": "Hello, this is a test."}],
                    max_tokens=5
                )
                results.append("✅ OpenAI API: Connected successfully")
            except Exception as e:
                results.append(f"❌ OpenAI API: {str(e)[:100]}...")
        else:
            results.append("⚠️ OpenAI API: No key provided")

        # Test Deepgram
        if deepgram_key:
            try:
                # Simple test - try to create client
                deepgram = DeepgramClient(api_key=deepgram_key)
                results.append("✅ Deepgram API: Client created successfully")
            except Exception as e:
                results.append(f"❌ Deepgram API: {str(e)[:100]}...")
        else:
            results.append("⚠️ Deepgram API: No key provided")

        QMessageBox.information(self, "API Test Results", "\n".join(results))

    def clear_settings(self):
        reply = QMessageBox.question(
            self, 'Confirm Clear',
            "Are you sure you want to clear all settings?\nThis will remove all saved API keys and preferences.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            # Clear all form fields
            for widget in [self.line_edit_deepgram_key, self.line_edit_openai_key,
                           self.line_edit_output_folder, self.line_edit_prompt]:
                widget.clear()

            # Reset to defaults
            self.combo_deepgram_model.setCurrentIndex(0)
            self.combo_openai_model.setCurrentIndex(0)
            self.combo_case.setCurrentIndex(0)
            self.combo_caption_style.setCurrentIndex(0)
            self.combo_script_length.setCurrentIndex(0)
            self.combo_script_style.setCurrentIndex(0)
            self.slider_position.setValue(80)
            self.spinbox_fontsize.setValue(110)
            self.textbox_script.setPlainText(DEFAULT_SCRIPT_TEXT)
            self.line_edit_preview_text.setText("Sample Text")
            self.checkbox_random_colors.setChecked(True)
            self.checkbox_gpu.setChecked(True)
            self.checkbox_fast_encode.setChecked(True)
            self.checkbox_auto_timestamp.setChecked(True)

            # Clear video selection
            self.input_video_path = ""
            self.label_video_path.setText("No video selected")
            self.label_video_path.setStyleSheet("color: #888888; font-style: italic;")
            self.label_video_info.setText("")

            # Reset color
            self.current_text_color = "#FFFFFF"
            self.button_text_color.setStyleSheet(
                "background-color: #FFFFFF; border: 2px solid #555555; border-radius: 4px;")

            # Remove config file
            if os.path.exists(CONFIG_FILE):
                try:
                    os.remove(CONFIG_FILE)
                except OSError as e:
                    self.show_error(f"Could not delete config file: {e}")

            self.update_preview()
            self.status_bar.showMessage("Settings cleared successfully", 3000)

    # Script and Video Processing
    def start_script_generation(self):
        api_key = self.line_edit_openai_key.text().strip()
        prompt = self.line_edit_prompt.text().strip()
        model = OPENAI_MODELS[self.combo_openai_model.currentText()]

        if not api_key:
            self.show_error("Please enter your OpenAI API key in the Settings tab.")
            return
        if not prompt:
            self.show_error("Please enter a prompt for the AI script generation.")
            return

        # Enhanced prompt with style and length
        style = self.combo_script_style.currentText().lower()
        length = self.combo_script_length.currentText()

        enhanced_prompt = f"{prompt}. Style: {style}. Target length: {length}."

        self.button_generate_script.setEnabled(False)
        self.button_generate_script.setText("🔄 Generating Script...")
        self.status_bar.showMessage("Generating AI script...")

        self.thread = QThread()
        self.worker = ScriptWorker(api_key, enhanced_prompt, model)
        self.worker.moveToThread(self.thread)

        self.thread.started.connect(self.worker.run)
        self.worker.finished.connect(self.thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.thread.deleteLater)
        self.worker.success.connect(self.on_script_generated)
        self.worker.error.connect(self.on_error)

        self.thread.start()

    def on_script_generated(self, script):
        self.textbox_script.setPlainText(script)
        self.status_bar.showMessage("✅ AI script generated successfully!", 5000)
        self.reset_ui_after_task()

    def start_video_processing(self):
        # Validation
        deepgram_api_key = self.line_edit_deepgram_key.text().strip()
        output_folder = self.line_edit_output_folder.text().strip()
        script_text = self.textbox_script.toPlainText().strip()
        deepgram_model = DEEPGRAM_VOICES[self.combo_deepgram_model.currentText()]

        if not all([deepgram_api_key, output_folder, self.input_video_path, script_text]):
            self.show_error(
                "Please ensure all required fields are filled:\n• Deepgram API key\n• Output folder\n• Video file selected\n• Script content")
            return

        # Generate output filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S") if self.checkbox_auto_timestamp.isChecked() else ""
        base_name = f"video_output_{timestamp}" if timestamp else f"video_output_{random.randint(1000, 9999)}"
        final_video_path = os.path.join(output_folder, f"{base_name}.mp4")

        # Prepare caption style settings
        caption_style = {
            'position': self.slider_position.value() / 100.0,
            'case': self.combo_case.currentText(),
            'font_size': int(self.spinbox_fontsize.value()),
            'style': self.combo_caption_style.currentText(),
            'color': get_random_bold_color() if self.checkbox_random_colors.isChecked() else self.current_text_color,
            'animation': self.combo_animation.currentText(),
            'random_colors': self.checkbox_random_colors.isChecked()
        }

        # Performance settings
        use_gpu = self.checkbox_gpu.isChecked()
        fast_encode = self.checkbox_fast_encode.isChecked()

        # UI updates
        self.button_generate_video.setEnabled(False)
        self.button_generate_video.setText("🎬 Processing Video...")
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)

        # Start processing
        self.thread = QThread()
        self.worker = VideoWorker(
            self.input_video_path, script_text, deepgram_api_key, deepgram_model,
            final_video_path, caption_style, use_gpu, fast_encode
        )
        self.worker.moveToThread(self.thread)

        self.thread.started.connect(self.worker.run)
        self.worker.finished.connect(self.thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.thread.deleteLater)

        self.worker.progress.connect(self.status_bar.showMessage)
        self.worker.progress_value.connect(self.progress_bar.setValue)
        self.worker.error.connect(self.on_error)
        self.worker.success.connect(self.on_success)

        self.thread.start()

    def on_error(self, message):
        self.show_error(message)
        self.reset_ui_after_task()

    def on_success(self, message):
        self.status_bar.showMessage(message, 10000)
        self.reset_ui_after_task()

        # Show success dialog with options
        msg_box = QMessageBox(self)
        msg_box.setIcon(QMessageBox.Icon.Information)
        msg_box.setWindowTitle("Video Generation Complete!")
        msg_box.setText(message)
        msg_box.addButton("Open Output Folder", QMessageBox.ButtonRole.ActionRole)
        msg_box.addButton("Generate Another", QMessageBox.ButtonRole.AcceptRole)
        msg_box.addButton("Close", QMessageBox.ButtonRole.RejectRole)

        reply = msg_box.exec()

        if reply == 0:  # Open folder
            output_folder = self.line_edit_output_folder.text()
            if output_folder and os.path.exists(output_folder):
                try:
                    if sys.platform == "win32":
                        os.startfile(output_folder)
                    elif sys.platform == "darwin":
                        subprocess.run(["open", output_folder])
                    else:
                        subprocess.run(["xdg-open", output_folder])
                except Exception:
                    pass

    def reset_ui_after_task(self):
        self.button_generate_video.setEnabled(True)
        self.button_generate_video.setText("🎬 Generate Video")
        self.button_generate_script.setEnabled(True)
        self.button_generate_script.setText("🚀 Generate Script with AI")
        self.progress_bar.setVisible(False)

    def show_error(self, message):
        self.status_bar.showMessage(f"❌ Error: {message}", 10000)

        # Enhanced error dialog
        msg_box = QMessageBox(self)
        msg_box.setIcon(QMessageBox.Icon.Critical)
        msg_box.setWindowTitle("Error")
        msg_box.setText("An error occurred during processing:")
        msg_box.setDetailedText(str(message))
        msg_box.setStandardButtons(QMessageBox.StandardButton.Ok)
        msg_box.exec()

    # Settings Management
    def load_settings(self):
        if not os.path.exists(CONFIG_FILE):
            self.update_preview()
            return

        try:
            with open(CONFIG_FILE, 'r') as f:
                settings = json.load(f)

            # Load API settings
            self.line_edit_deepgram_key.setText(settings.get("deepgram_api_key", ""))
            self.line_edit_openai_key.setText(settings.get("openai_api_key", ""))
            self.line_edit_output_folder.setText(settings.get("output_folder", ""))

            # Load script settings
            self.textbox_script.setPlainText(settings.get("script_text", DEFAULT_SCRIPT_TEXT))
            self.line_edit_prompt.setText(settings.get("last_prompt", ""))

            # Load video path
            video_path = settings.get("video_path", "")
            if video_path and os.path.exists(video_path):
                self.set_video_path(video_path)

            # Load model selections
            for k, v in DEEPGRAM_VOICES.items():
                if v == settings.get("deepgram_model"):
                    self.combo_deepgram_model.setCurrentText(k)
                    break

            for k, v in OPENAI_MODELS.items():
                if v == settings.get("openai_model"):
                    self.combo_openai_model.setCurrentText(k)
                    break

            # Load caption styling
            self.slider_position.setValue(settings.get("caption_position_percent", 80))
            self.spinbox_fontsize.setValue(settings.get("caption_font_size", 110))
            self.combo_case.setCurrentText(settings.get("caption_case", "Default"))
            self.combo_caption_style.setCurrentText(settings.get("caption_style", "Bold"))
            self.combo_animation.setCurrentText(settings.get("animation_style", "None"))

            # Load preferences
            self.checkbox_random_colors.setChecked(settings.get("random_colors", True))
            self.checkbox_gpu.setChecked(settings.get("use_gpu", True))
            self.checkbox_fast_encode.setChecked(settings.get("fast_encode", True))
            self.checkbox_auto_timestamp.setChecked(settings.get("auto_timestamp", True))

            # Load color
            self.current_text_color = settings.get("text_color", "#FFFFFF")
            self.button_text_color.setStyleSheet(
                f"background-color: {self.current_text_color}; border: 2px solid #555555; border-radius: 4px;")

            # Load preview text
            self.line_edit_preview_text.setText(settings.get("preview_text", "Sample Text"))

        except (json.JSONDecodeError, KeyError, Exception) as e:
            self.status_bar.showMessage(f"Warning: Could not load all settings ({e})", 5000)
        finally:
            self.update_preview()

    def save_settings(self):
        try:
            settings = {
                # API settings
                "deepgram_api_key": self.line_edit_deepgram_key.text(),
                "openai_api_key": self.line_edit_openai_key.text(),
                "output_folder": self.line_edit_output_folder.text(),

                # Model selections
                "deepgram_model": DEEPGRAM_VOICES.get(self.combo_deepgram_model.currentText()),
                "openai_model": OPENAI_MODELS.get(self.combo_openai_model.currentText()),

                # Content
                "video_path": self.input_video_path,
                "script_text": self.textbox_script.toPlainText(),
                "last_prompt": self.line_edit_prompt.text(),

                # Caption styling
                "caption_position_percent": self.slider_position.value(),
                "caption_font_size": int(self.spinbox_fontsize.value()),
                "caption_case": self.combo_case.currentText(),
                "caption_style": self.combo_caption_style.currentText(),
                "animation_style": self.combo_animation.currentText(),
                "text_color": self.current_text_color,

                # Preferences
                "random_colors": self.checkbox_random_colors.isChecked(),
                "use_gpu": self.checkbox_gpu.isChecked(),
                "fast_encode": self.checkbox_fast_encode.isChecked(),
                "auto_timestamp": self.checkbox_auto_timestamp.isChecked(),
                "preview_text": self.line_edit_preview_text.text(),

                # Advanced settings
                "output_resolution": self.combo_resolution.currentText() if hasattr(self,
                                                                                    'combo_resolution') else "1080x1920 (Full HD)",
                "fps": int(self.spinbox_fps.value()) if hasattr(self, 'spinbox_fps') else 30,
                "encoding_quality": self.combo_quality.currentText() if hasattr(self, 'combo_quality') else "Fast",
            }

            with open(CONFIG_FILE, 'w') as f:
                json.dump(settings, f, indent=4)

        except Exception as e:
            print(f"Error saving settings: {e}")

    def closeEvent(self, event):
        self.save_settings()

        # Clean up any running threads
        if self.thread and self.thread.isRunning():
            reply = QMessageBox.question(
                self, 'Processing in Progress',
                "Video processing is still running. Force quit?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.No:
                event.ignore()
                return
            else:
                if self.worker:
                    self.thread.terminate()
                    self.thread.wait(3000)  # Wait up to 3 seconds

        event.accept()


def main():
    """Main application entry point."""
    app = QApplication(sys.argv)

    # Set application properties
    app.setApplicationName("Video Editor Pro")
    app.setApplicationVersion("2.0")
    app.setOrganizationName("VideoEditorPro")

    # Set application icon (if available)
    try:
        app.setWindowIcon(QIcon("icon.png"))
    except:
        pass

    # Create and show main window
    editor = VideoEditorApp()

    # Connect cleanup on quit
    app.aboutToQuit.connect(editor.save_settings)

    # Show window and start event loop
    editor.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())