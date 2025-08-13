# Automated Video Editor with PyQt6 GUI, MoviePy, Deepgram, and OpenAI
#
# Author: Gemini
# Date: August 12, 2025
#
# --- SETUP ---
# pip install moviepy deepgram-sdk-v3 PyQt6 openai Pillow numpy

import os
import sys
import json
import random
import numpy as np

from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QTextEdit,
    QFileDialog, QMessageBox, QLineEdit, QComboBox, QGroupBox, QStatusBar, QMainWindow, QTabWidget,
    QSlider
)
from PyQt6.QtCore import QObject, QThread, pyqtSignal, Qt
from PyQt6.QtGui import QPixmap, QImage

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

# --- CONFIGURATION ---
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

# Safe margins (in pixels) to keep captions inside the frame
SAFE_MARGIN_TOP = 60
SAFE_MARGIN_BOTTOM = 120  # larger bottom margin for typical app UI overlays

def clamp(v, lo, hi):
    return max(lo, min(hi, v))

# --- HELPERS ---

def get_random_bold_color():
    colors = ["#FF0000", "#00FF00", "#FFFF00", "#FF00FF", "#00FFFF", "#FFA500", "#FFFFFF"]
    return random.choice(colors)

def load_safe_bold_font(size: int):
    """
    Try scalable fonts. If none found, return Pillow's bitmap default (we'll upscale).
    Returns (font, is_scalable).
    """
    candidates = [
        # Linux
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        # Windows
        "C:/Windows/Fonts/arialbd.ttf",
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
    # Fallbacks
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size=size), True
    except Exception:
        return ImageFont.load_default(), False  # bitmap default, not scalable

def render_text_image_with_metrics(
    text: str,
    font_size: int = 110,
    fill: str = "#FFFFFF",
    stroke_color: str = "black",
    stroke_width: int = 4,
    padding_lr: int = 10,
    padding_top: int = 10,
) -> tuple[Image.Image, int, int]:
    """
    Returns (img_rgba, visual_h, top_pad).
    visual_h is the text 'ink' height incl. stroke (no extra bottom pad).
    top_pad is how many pixels from the image top to the top of the ink box.
    """
    font, is_scalable = load_safe_bold_font(font_size)
    if not is_scalable:
        # fallback: render small then upscale, still apply descent padding
        base_size = 12
        font = ImageFont.load_default()

    # Measure ink bbox at current font
    dummy = Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    d = ImageDraw.Draw(dummy)
    bbox = d.textbbox((0, 0), text, font=font, stroke_width=stroke_width)  # ink box
    ink_w = bbox[2] - bbox[0]
    ink_h = bbox[3] - bbox[1]

    # Font descent can stick out at the bottom; add safe bottom padding
    try:
        ascent, descent = font.getmetrics()
    except Exception:
        ascent, descent = (ink_h, int(font_size * 0.25))

    extra_bottom = descent + stroke_width + 2  # safety for outline + overshoot

    W = ink_w + padding_lr * 2
    H = ink_h + padding_top + extra_bottom

    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.text(
        (padding_lr - bbox[0], padding_top - bbox[1]),
        text,
        font=font,
        fill=fill,
        stroke_width=stroke_width,
        stroke_fill=stroke_color,
    )

    # If we used bitmap fallback, upscale to approximate requested size
    if not is_scalable:
        scale = max(1, int(font_size / 12))
        img = img.resize((max(1, img.width * scale), max(1, img.height * scale)), Image.ANTIALIAS)
        # Scale visual height as well
        ink_h *= scale
        padding_top *= scale

    visual_h = ink_h  # actual ink height (no extra bottom pad)
    top_pad = padding_top
    return img, visual_h, top_pad

def image_to_clip(img: Image.Image) -> ImageClip:
    arr = np.array(img)  # H x W x 4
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

def estimate_seconds_from_text(txt: str, words_per_sec: float = 1.85) -> float:
    """
    Rough duration estimate for TTS narration.
    Lower words_per_sec means slower assumed speech speed → longer scripts.
    """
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

# --- SRT HELPERS (time-saver feature) ---

def seconds_to_srt_ts(t):
    # Clamp and format to SRT timestamp "HH:MM:SS,mmm"
    if t < 0:
        t = 0
    ms = int(round((t - int(t)) * 1000))
    s = int(t) % 60
    m = (int(t) // 60) % 60
    h = int(t) // 3600
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

def save_srt(words, path):
    # Group words into readable phrases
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
            cur = [wtxt]; cur_start = ws; last_end = we
            continue
        if (ws - last_end) <= 0.2 and (we - cur_start) <= 2.2:
            cur.append(wtxt); last_end = we
        else:
            groups.append((cur_start, last_end, " ".join(cur)))
            cur = [wtxt]; cur_start = ws; last_end = we
    if cur:
        groups.append((cur_start, last_end, " ".join(cur)))

    with open(path, "w", encoding="utf-8") as f:
        for i, (s, e, text) in enumerate(groups, 1):
            f.write(f"{i}\n")
            f.write(f"{seconds_to_srt_ts(s)} --> {seconds_to_srt_ts(e)}\n")
            f.write(text + "\n\n")

class ScriptWorker(QObject):
    finished = pyqtSignal()
    error = pyqtSignal(str)
    success = pyqtSignal(str)

    # Calibrate this if you change voices; higher = faster speech -> needs more words
    WPS_CAL = 4.4       # words per second (fast TTS pace)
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
        min_words = math.ceil(self.MIN_SEC * self.WPS_CAL)   # e.g., 55 * 2.8 = 154
        max_words = math.floor(self.MAX_SEC * self.WPS_CAL)  # e.g., 60 * 2.8 = 168
        mid_words = round((min_words + max_words) / 2)       # aim ~161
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
            {"role": "user",   "content": usr},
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
            {"role": "user",   "content": draft},
        ]

    def run(self):
        try:
            client = OpenAI(api_key=self.api_key)
            min_w, max_w, mid_w = self._targets()

            # Pass 1
            resp = client.chat.completions.create(
                model=self.model,
                messages=self._build_first_messages(self.prompt),
            )
            script = (resp.choices[0].message.content or "").strip()
            wc = self._count_words(script)

            # Up to 3 retunes to hit the word range
            attempts = 0
            while (wc < min_w or wc > max_w) and attempts < 3:
                msgs = self._build_adjust_messages(script, too_short=(wc < min_w))
                resp = client.chat.completions.create(model=self.model, messages=msgs)
                new_script = (resp.choices[0].message.content or "").strip()
                if new_script:
                    script = new_script
                    wc = self._count_words(script)
                attempts += 1

            # Final safety trim if still slightly over max (remove last sentence(s))
            if wc > max_w:
                parts = [p.strip() for p in script.split(".") if p.strip()]
                while parts and self._count_words(". ".join(parts) + ".") > max_w:
                    parts.pop()  # drop last sentence
                if parts:
                    script = ". ".join(parts).rstrip() + "."

            # Tidy spaces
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

    def __init__(self, video_path, script_text, deepgram_api_key, deepgram_model, final_video_path, caption_style):
        super().__init__()
        self.video_path = video_path
        self.script_text = script_text
        self.deepgram_api_key = deepgram_api_key
        self.deepgram_model = deepgram_model
        self.final_video_path = final_video_path
        self.caption_style = caption_style  # {'position': float0-1, 'case': str, 'font_size': int}

    def run(self):
        import shutil, tempfile

        MAX_VOICEOVER_SECS = 60.0  # hard cap

        original_clip = None
        cropped_clip = None
        final_clip = None
        voiceover_clip = None
        final_video = None
        text_clips = []
        try:
            self.progress.emit("🎙️ Generating voiceover...")
            audio_duration, captions_data = generate_voiceover_and_captions(
                self.script_text, self.deepgram_api_key, self.deepgram_model
            )
            if audio_duration <= 0:
                raise ValueError("Synthesized audio duration is 0s.")

            # Enforce max 60s: trim audio & captions window
            final_dur = min(audio_duration, MAX_VOICEOVER_SECS)
            if audio_duration > MAX_VOICEOVER_SECS:
                self.progress.emit(f"⚠️ Audio is {audio_duration:.1f}s — trimming to {MAX_VOICEOVER_SECS:.1f}s.")

            # Trim captions to final_dur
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

            self.progress.emit("✂️ Cropping video to 9:16 and trimming...")
            original_clip = VideoFileClip(self.video_path)  # keep open until after export
            (w, h) = original_clip.size
            target_ratio = 9.0 / 16.0
            crop_width = h * target_ratio
            if crop_width > w:
                crop_width = w
            x_center = w / 2
            x1 = x_center - (crop_width / 2)
            cropped_clip = crop(original_clip, x1=x1, width=crop_width)
            final_clip = resize(cropped_clip, newsize=FINAL_SIZE).subclip(0, final_dur)

            # Trim voiceover to final_dur as well
            voiceover_clip = AudioFileClip(VOICEOVER_AUDIO_PATH).subclip(0, final_dur)

            self.progress.emit("✍️ Rendering caption word images...")
            vid_w, vid_h = FINAL_SIZE
            y_center = int(vid_h * self.caption_style['position'])  # desired centerline
            case_opt = self.caption_style['case']
            font_size = int(self.caption_style.get('font_size', 110))

            _render_cache = {}  # key: (word, font_size, stroke_w) -> (img, visual_h, top_pad)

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

                key = (word, font_size, 4)
                triple = _render_cache.get(key)
                if triple is None:
                    triple = render_text_image_with_metrics(
                        text=word,
                        font_size=font_size,
                        fill=get_random_bold_color(),
                        stroke_color="black",
                        stroke_width=4,
                        padding_lr=10,
                        padding_top=10,
                    )
                    _render_cache[key] = triple
                img, visual_h, top_pad = triple

                # Visual centering with safe margins
                y_top_visual = y_center - visual_h // 2
                y_top = y_top_visual - top_pad
                y_top = clamp(y_top, SAFE_MARGIN_TOP, vid_h - SAFE_MARGIN_BOTTOM - img.height)

                clip = image_to_clip(img).set_start(start).set_duration(dur)
                clip = clip.set_position(("center", y_top))
                text_clips.append(clip)

            self.progress.emit("⚙️ Compositing and exporting final video...")

            # Ensure output dir exists & is writable; write to temp then move
            out_dir = os.path.dirname(self.final_video_path) or "."
            os.makedirs(out_dir, exist_ok=True)
            tmp_path = self.final_video_path + ".tmp.mp4"

            # Pre-delete stale files
            for p in (tmp_path, self.final_video_path):
                if os.path.exists(p):
                    try:
                        os.remove(p)
                    except:
                        pass

            layers = [final_clip] + text_clips if text_clips else [final_clip]
            final_video = CompositeVideoClip(layers)
            final_video.audio = voiceover_clip

            final_video.write_videofile(
                tmp_path,
                fps=30,
                codec="libx264",
                audio_codec="aac",
                preset="medium",
                threads=0,
                temp_audiofile="temp-audio.m4a",
                remove_temp=True,
                ffmpeg_params=["-movflags", "+faststart", "-pix_fmt", "yuv420p"],
                logger=None
            )

            # Close asap to flush handles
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
            except:
                pass
            try:
                final_clip.close()
            except:
                pass
            try:
                cropped_clip.close()
            except:
                pass
            try:
                original_clip.close()
            except:
                pass

            # Validate and move into place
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

            # Optional: write SRT for the (trimmed) captions
            try:
                srt_path = os.path.splitext(self.final_video_path)[0] + ".srt"
                save_srt(captions_data, srt_path)
            except Exception:
                pass

            self.success.emit(f"✨ Done! Video saved to {self.final_video_path}")

        except Exception as e:
            self.error.emit(f"Error: {e}")
        finally:
            try:
                if final_video: final_video.close()
            except:
                pass
            for c in text_clips:
                try:
                    c.close()
                except:
                    pass
            try:
                if voiceover_clip: voiceover_clip.close()
            except:
                pass
            try:
                if final_clip: final_clip.close()
            except:
                pass
            try:
                if cropped_clip: cropped_clip.close()
            except:
                pass
            try:
                if original_clip: original_clip.close()
            except:
                pass
            try:
                if os.path.exists(VOICEOVER_AUDIO_PATH):
                    os.remove(VOICEOVER_AUDIO_PATH)
            except:
                pass
            self.finished.emit()


# --- GUI APPLICATION ---
class VideoEditorApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.input_video_path = ""
        self.thread = None
        self.worker = None
        self.initUI()
        self.load_settings()

    def initUI(self):
        self.setWindowTitle("Automated Video Editor Pro")
        self.setGeometry(100, 100, 800, 900)
        self.setStyleSheet("""
            QMainWindow, QWidget { background-color: #2b2b2b; color: #ffffff; font-size: 14px; }
            QTabWidget::pane { border-top: 2px solid #555; }
            QTabBar::tab { background: #3c3c3c; color: #aaa; padding: 10px; border-top-left-radius: 4px; border-top-right-radius: 4px; }
            QTabBar::tab:selected { background: #2b2b2b; color: #fff; }
            QGroupBox { font-size: 16px; font-weight: bold; border: 1px solid #555; border-radius: 5px; margin-top: 1ex; }
            QGroupBox::title { subcontrol-origin: margin; subcontrol-position: top center; padding: 0 3px; }
            QPushButton { background-color: #0078d7; border: none; padding: 10px; border-radius: 5px; }
            QPushButton:hover { background-color: #005a9e; }
            QPushButton:disabled { background-color: #555555; }
            #ClearButton { background-color: #c42b1c; }
            #ClearButton:hover { background-color: #a32317; }
            QLabel { font-size: 14px; font-weight: normal; }
            QLineEdit, QComboBox, QTextEdit { background-color: #3c3c3c; border: 1px solid #555; border-radius: 5px; padding: 5px; }
            QSlider::groove:horizontal { border: 1px solid #555; height: 8px; background: #3c3c3c; margin: 2px 0; border-radius: 4px;}
            QSlider::handle:horizontal { background: #0078d7; border: 1px solid #005a9e; width: 18px; margin: -5px 0; border-radius: 9px; }
            #PreviewLabel { border: 2px solid #555; background-color: black; }
        """)

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        # --- Editor Tab ---
        self.editor_tab = QWidget()
        self.tabs.addTab(self.editor_tab, "Editor")
        editor_layout = QVBoxLayout(self.editor_tab)

        # AI Script Group
        ai_group = QGroupBox("AI Script Generation")
        ai_layout = QVBoxLayout(ai_group)
        ai_layout.addWidget(QLabel("Enter a prompt to generate a script:"))
        self.line_edit_prompt = QLineEdit(placeholderText="e.g., a 30-second script about the planet Mars")
        ai_layout.addWidget(self.line_edit_prompt)
        self.button_generate_script = QPushButton("Generate Script with AI")
        self.button_generate_script.clicked.connect(self.start_script_generation)
        ai_layout.addWidget(self.button_generate_script)
        editor_layout.addWidget(ai_group)

        # Caption Styling & Preview
        style_group = QGroupBox("Caption Styling & Preview")
        style_layout = QHBoxLayout(style_group)

        # Controls
        controls = QVBoxLayout()

        controls.addWidget(QLabel("Vertical Position:"))
        self.slider_position = QSlider(Qt.Orientation.Horizontal)
        self.slider_position.setRange(0, 100)
        self.slider_position.setValue(80)
        self.slider_position.valueChanged.connect(self.update_preview)
        controls.addWidget(self.slider_position)

        controls.addWidget(QLabel("Font Size:"))
        self.slider_fontsize = QSlider(Qt.Orientation.Horizontal)
        self.slider_fontsize.setRange(24, 160)
        self.slider_fontsize.setValue(110)
        self.slider_fontsize.valueChanged.connect(self.update_preview)
        controls.addWidget(self.slider_fontsize)

        controls.addWidget(QLabel("Text Case:"))
        self.combo_case = QComboBox()
        self.combo_case.addItems(TEXT_CASE_OPTIONS)
        self.combo_case.currentTextChanged.connect(self.update_preview)
        controls.addWidget(self.combo_case)

        controls.addStretch()
        style_layout.addLayout(controls)

        # Preview
        self.preview_label = QLabel()
        self.preview_label.setObjectName("PreviewLabel")
        self.preview_label.setFixedSize(270, 480)  # exact 9:16 miniature
        style_layout.addWidget(self.preview_label)
        editor_layout.addWidget(style_group)

        # Video Creation Group
        video_group = QGroupBox("Video Creation")
        video_layout = QVBoxLayout(video_group)
        self.button_select_video = QPushButton("1. Select Video File")
        self.button_select_video.clicked.connect(self.select_video_file)
        video_layout.addWidget(self.button_select_video)
        self.label_video_path = QLabel("No video selected", styleSheet="color: #999;")
        video_layout.addWidget(self.label_video_path)
        video_layout.addWidget(QLabel("2. Voiceover Script:"))
        self.textbox_script = QTextEdit()
        video_layout.addWidget(self.textbox_script)
        self.button_generate_video = QPushButton("3. Generate Video")
        self.button_generate_video.clicked.connect(self.start_video_processing)
        self.button_generate_video.setFixedHeight(40)
        video_layout.addWidget(self.button_generate_video)
        editor_layout.addWidget(video_group)

        # --- Settings Tab ---
        self.settings_tab = QWidget()
        self.tabs.addTab(self.settings_tab, "Settings")
        settings_layout = QVBoxLayout(self.settings_tab)
        settings_group = QGroupBox("API & Model Configuration")
        api_settings_layout = QVBoxLayout(settings_group)
        api_settings_layout.addWidget(QLabel("Deepgram API Key:"))
        self.line_edit_deepgram_key = QLineEdit(echoMode=QLineEdit.EchoMode.Password)
        api_settings_layout.addWidget(self.line_edit_deepgram_key)
        api_settings_layout.addWidget(QLabel("Deepgram Voice Model:"))
        self.combo_deepgram_model = QComboBox()
        self.combo_deepgram_model.addItems(DEEPGRAM_VOICES.keys())
        api_settings_layout.addWidget(self.combo_deepgram_model)
        api_settings_layout.addWidget(QLabel("OpenAI API Key:"))
        self.line_edit_openai_key = QLineEdit(echoMode=QLineEdit.EchoMode.Password)
        api_settings_layout.addWidget(self.line_edit_openai_key)
        api_settings_layout.addWidget(QLabel("OpenAI Script Model:"))
        self.combo_openai_model = QComboBox()
        self.combo_openai_model.addItems(OPENAI_MODELS.keys())
        api_settings_layout.addWidget(self.combo_openai_model)
        output_folder_layout = QHBoxLayout()
        output_folder_layout.addWidget(QLabel("Output Folder:"))
        self.line_edit_output_folder = QLineEdit(readOnly=True)
        self.button_select_folder = QPushButton("Browse...")
        self.button_select_folder.clicked.connect(self.select_output_folder)
        output_folder_layout.addWidget(self.line_edit_output_folder)
        output_folder_layout.addWidget(self.button_select_folder)
        api_settings_layout.addLayout(output_folder_layout)
        self.button_clear_settings = QPushButton("Clear Saved Settings", objectName="ClearButton")
        self.button_clear_settings.clicked.connect(self.clear_settings)
        api_settings_layout.addWidget(self.button_clear_settings)
        settings_layout.addWidget(settings_group)
        settings_layout.addStretch()

        self.setStatusBar(QStatusBar(self))
        self.statusBar().showMessage("Ready")
        self.update_preview()

    def _render_preview_pixmap(self, sample_text: str) -> QPixmap:
        """
        Render preview by composing at FINAL_SIZE with the same Pillow pipeline,
        then downscaling to the preview label size (true WYSIWYG).
        """
        # Background
        base = Image.new("RGB", FINAL_SIZE, (0, 0, 0))

        # Text image using the same renderer as the final export
        img, visual_h, top_pad = render_text_image_with_metrics(
            text=sample_text,
            font_size=int(self.slider_fontsize.value()),
            fill="#FFFFFF",
            stroke_color="black",
            stroke_width=4,
            padding_lr=10,
            padding_top=10,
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
        sample_text = "Sample Text"
        case = self.combo_case.currentText()
        if case == 'UPPERCASE':
            sample_text = sample_text.upper()
        elif case == 'lowercase':
            sample_text = sample_text.lower()
        elif case == 'Title Case':
            sample_text = sample_text.title()

        pixmap = self._render_preview_pixmap(sample_text)
        self.preview_label.setPixmap(pixmap)

    def select_video_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select a Video File", "", "Video Files (*.mp4 *.mov)")
        if path:
            self.set_video_path(path)

    def set_video_path(self, path):
        self.input_video_path = path
        self.label_video_path.setText(os.path.basename(path))
        self.label_video_path.setStyleSheet("color: #fff;")

    def select_output_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Output Folder")
        if folder:
            self.line_edit_output_folder.setText(folder)

    def clear_settings(self):
        if QMessageBox.question(self, 'Confirm Clear', "Are you sure?") == QMessageBox.StandardButton.Yes:
            for w in [self.line_edit_deepgram_key, self.line_edit_openai_key, self.line_edit_output_folder]:
                w.clear()
            self.combo_deepgram_model.setCurrentIndex(0)
            self.combo_openai_model.setCurrentIndex(0)
            self.combo_case.setCurrentIndex(0)
            self.slider_position.setValue(80)
            self.slider_fontsize.setValue(110)
            self.textbox_script.setText(DEFAULT_SCRIPT_TEXT)
            self.input_video_path = ""
            self.label_video_path.setText("No video selected")
            self.label_video_path.setStyleSheet("color: #999;")
            if os.path.exists(CONFIG_FILE):
                try:
                    os.remove(CONFIG_FILE)
                    self.statusBar().showMessage("Settings cleared.", 3000)
                except OSError as e:
                    self.show_error(f"Could not delete config file: {e}")
            self.update_preview()

    def start_script_generation(self):
        api_key = self.line_edit_openai_key.text()
        prompt = self.line_edit_prompt.text().strip()
        model = OPENAI_MODELS[self.combo_openai_model.currentText()]
        if not api_key:
            self.show_error("Please enter your OpenAI API key."); return
        if not prompt:
            self.show_error("Please enter a prompt for the AI."); return

        self.button_generate_script.setEnabled(False); self.button_generate_script.setText("Generating...")
        self.statusBar().showMessage("Generating AI script...")
        self.thread = QThread()
        self.worker = ScriptWorker(api_key, prompt, model)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.finished.connect(self.thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.thread.deleteLater)
        self.worker.success.connect(self.on_script_generated)
        self.worker.error.connect(self.on_error)
        self.thread.start()

    def on_script_generated(self, script):
        self.textbox_script.setText(script)
        self.statusBar().showMessage("AI script generated successfully.", 3000)
        self.reset_ui_after_task()

    def start_video_processing(self):
        deepgram_api_key = self.line_edit_deepgram_key.text()
        output_folder = self.line_edit_output_folder.text()
        script_text = self.textbox_script.toPlainText().strip()
        deepgram_model = DEEPGRAM_VOICES[self.combo_deepgram_model.currentText()]
        if not all([deepgram_api_key, output_folder, self.input_video_path, script_text]):
            self.show_error("Please ensure all fields are filled: API keys, folders, video, and script.")
            return

        caption_style = {
            'position': self.slider_position.value() / 100.0,
            'case': self.combo_case.currentText(),
            'font_size': int(self.slider_fontsize.value())
        }

        final_video_path = os.path.join(output_folder, f"output_video_{random.randint(1000,9999)}.mp4")
        self.button_generate_video.setEnabled(False); self.button_generate_video.setText("Processing...")
        self.thread = QThread()
        self.worker = VideoWorker(self.input_video_path, script_text, deepgram_api_key, deepgram_model,
                                  final_video_path, caption_style)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.finished.connect(self.thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.thread.deleteLater)
        self.worker.progress.connect(self.statusBar().showMessage)
        self.worker.error.connect(self.on_error)
        self.worker.success.connect(self.on_success)
        self.thread.start()

    def on_error(self, message):
        self.show_error(message)
        self.reset_ui_after_task()

    def on_success(self, message):
        self.statusBar().showMessage(message, 5000)
        self.reset_ui_after_task()
        QMessageBox.information(self, "Success", message)

    def reset_ui_after_task(self):
        self.button_generate_video.setEnabled(True); self.button_generate_video.setText("3. Generate Video")
        self.button_generate_script.setEnabled(True); self.button_generate_script.setText("Generate Script with AI")

    def show_error(self, message):
        self.statusBar().showMessage(f"Error: {message}", 5000)
        QMessageBox.critical(self, "Error", message)

    def load_settings(self):
        if not os.path.exists(CONFIG_FILE):
            self.update_preview()
            return
        try:
            with open(CONFIG_FILE, 'r') as f:
                settings = json.load(f)
            self.line_edit_deepgram_key.setText(settings.get("deepgram_api_key", ""))
            self.line_edit_openai_key.setText(settings.get("openai_api_key", ""))
            self.line_edit_output_folder.setText(settings.get("output_folder", ""))
            self.textbox_script.setText(settings.get("script_text", DEFAULT_SCRIPT_TEXT))
            video_path = settings.get("video_path", "")
            if video_path and os.path.exists(video_path):
                self.set_video_path(video_path)

            # Load models
            for k, v in DEEPGRAM_VOICES.items():
                if v == settings.get("deepgram_model"):
                    self.combo_deepgram_model.setCurrentText(k); break
            for k, v in OPENAI_MODELS.items():
                if v == settings.get("openai_model"):
                    self.combo_openai_model.setCurrentText(k); break

            # Load style
            self.slider_position.setValue(settings.get("caption_position_percent", 80))
            self.slider_fontsize.setValue(settings.get("caption_font_size", 110))
            self.combo_case.setCurrentText(settings.get("caption_case", "Default"))

        except (json.JSONDecodeError, KeyError):
            self.statusBar().showMessage("Warning: Could not read config.json file.", 3000)
        finally:
            self.update_preview()

    def save_settings(self):
        settings = {
            "deepgram_api_key": self.line_edit_deepgram_key.text(),
            "openai_api_key": self.line_edit_openai_key.text(),
            "output_folder": self.line_edit_output_folder.text(),
            "deepgram_model": DEEPGRAM_VOICES.get(self.combo_deepgram_model.currentText()),
            "openai_model": OPENAI_MODELS.get(self.combo_openai_model.currentText()),
            "video_path": self.input_video_path,
            "script_text": self.textbox_script.toPlainText(),
            "caption_position_percent": self.slider_position.value(),
            "caption_font_size": int(self.slider_fontsize.value()),
            "caption_case": self.combo_case.currentText()
        }
        with open(CONFIG_FILE, 'w') as f:
            json.dump(settings, f, indent=4)

    def closeEvent(self, event):
        self.save_settings()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    ex = VideoEditorApp()
    app.aboutToQuit.connect(ex.save_settings)
    ex.show()
    sys.exit(app.exec())
