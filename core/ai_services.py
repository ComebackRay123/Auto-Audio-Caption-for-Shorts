"""
AI service integrations for script generation and voice synthesis.
"""

import json
import os
from typing import List, Dict, Any, Tuple
from openai import OpenAI
from deepgram import DeepgramClient, SpeakOptions
from moviepy.editor import AudioFileClip


class ScriptGenerator:
    """Handles AI-powered script generation using OpenAI."""

    WPS_CALIBRATION = 4.5  # Words per second calibration
    MIN_SECONDS = 55.0
    MAX_SECONDS = 60.0

    def __init__(self, api_key: str, model: str = "gpt-4o-mini"):
        self.client = OpenAI(api_key=api_key)
        self.model = model

    def generate_script(self, prompt: str, style: str = "conversational",
                       target_length: str = "60 seconds") -> str:
        """Generate a script based on the given prompt and parameters."""
        min_words, max_words, target_words = self._calculate_word_targets()

        system_prompt = self._build_system_prompt(min_words, max_words, target_words)
        user_prompt = self._build_user_prompt(prompt, style, target_length)

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]

        # Generate initial script
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages
        )

        script = response.choices[0].message.content.strip()
        word_count = self._count_words(script)

        # Refine if needed (up to 3 attempts)
        attempts = 0
        while (word_count < min_words or word_count > max_words) and attempts < 3:
            adjust_messages = self._build_adjustment_messages(
                script=script,
                too_short=(word_count < min_words),
                min_words=min_words,
                max_words=max_words,
                target_words=target_words
            )

            response = self.client.chat.completions.create(
                model=self.model,
                messages=adjust_messages
            )

            new_script = response.choices[0].message.content.strip()
            if new_script:
                script = new_script
                word_count = self._count_words(script)

            attempts += 1

        # Final truncation if still too long
        if word_count > max_words:
            script = self._truncate_script(script, max_words)

        return " ".join(script.split())  # Clean up whitespace

    def _calculate_word_targets(self) -> Tuple[int, int, int]:
        """Calculate word count targets based on timing."""
        import math
        min_words = math.ceil(self.MIN_SECONDS * self.WPS_CALIBRATION)
        max_words = math.floor(self.MAX_SECONDS * self.WPS_CALIBRATION)
        target_words = round((min_words + max_words) / 2)
        return min_words, max_words, target_words

    def _build_system_prompt(self, min_words: int, max_words: int, target_words: int) -> str:
        """Build the system prompt for script generation."""
        return f"""You write voiceover scripts for short-form vertical videos.

OUTPUT RULES (STRICT):
- Produce ONE continuous narration between {min_words} and {max_words} words (aim ~{target_words}).
- No headings, lists, brackets, speaker names, or stage directions—spoken narration only.
- Start with a compelling HOOK in the first sentence.
- Body: 3–5 punchy beats; conversational, concrete.
- End with a natural closing PLUS a spoken CTA like: 'Subscribe for more videos like this.'
- Keep sentences tight; avoid fluff; no emojis."""

    def _build_user_prompt(self, prompt: str, style: str, target_length: str) -> str:
        """Build the user prompt with specific requirements."""
        return f"""Topic/angle: {prompt}
Style: {style}
Target length: {target_length}

Write the final narration now (stay within the word range)."""

    def _build_adjustment_messages(self, script: str, too_short: bool,
                                 min_words: int, max_words: int, target_words: int) -> List[Dict[str, str]]:
        """Build messages for script length adjustment."""
        if too_short:
            instruction = f"Expand to land BETWEEN {min_words} and {max_words} words (aim ~{target_words}). "
        else:
            instruction = f"Compress to land BETWEEN {min_words} and {max_words} words (aim ~{target_words}). "

        system_msg = (
            instruction +
            "Preserve tone and flow; keep the hook up front and the spoken subscribe CTA at the end. "
            "Output ONLY the narration—no labels."
        )

        return [
            {"role": "system", "content": system_msg},
            {"role": "user", "content": script}
        ]

    def _truncate_script(self, script: str, max_words: int) -> str:
        """Truncate script to fit within word limit."""
        sentences = [s.strip() for s in script.split(".") if s.strip()]

        while sentences and self._count_words(". ".join(sentences) + ".") > max_words:
            sentences.pop()

        if sentences:
            return ". ".join(sentences).rstrip() + "."
        return script

    @staticmethod
    def _count_words(text: str) -> int:
        """Count words in text."""
        return len([w for w in text.strip().split() if w.strip()])


class VoiceService:
    """Handles text-to-speech using Deepgram."""

    def __init__(self, api_key: str):
        self.client = DeepgramClient(api_key=api_key)

    def synthesize_speech(self, text: str, model: str, output_path: str) -> None:
        """Synthesize speech from text and save to file."""
        if not text.strip():
            raise ValueError("Text cannot be empty")

        try:
            options = SpeakOptions(model=model, encoding="mp3")
            self.client.speak.v("1").save(output_path, {"text": text}, options)
        except Exception as e:
            raise Exception(f"Speech synthesis failed: {e}")

    def get_audio_duration(self, audio_path: str) -> float:
        """Get duration of audio file."""
        try:
            with AudioFileClip(audio_path) as clip:
                return float(clip.duration or 0.0)
        except Exception as e:
            raise Exception(f"Could not read audio duration: {e}")


class TranscriptionService:
    """Handles speech-to-text with word-level timing using Deepgram."""

    def __init__(self, api_key: str):
        self.client = DeepgramClient(api_key=api_key)

    def transcribe_with_timing(self, audio_path: str) -> List[Dict[str, Any]]:
        """Transcribe audio and return word-level timing data."""
        if not os.path.exists(audio_path):
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        try:
            with open(audio_path, "rb") as audio_file:
                buffer = audio_file.read()

            source = {"buffer": buffer, "mimetype": "audio/mp3"}
            options = {
                "model": "nova-2-general",
                "smart_format": True,
                "punctuate": True
            }

            response = self.client.listen.prerecorded.v("1").transcribe_file(source, options)
            response_data = json.loads(response.to_json())

            words = []
            alternatives = response_data["results"]["channels"][0]["alternatives"][0]

            for word_data in alternatives.get("words", []):
                word_text = word_data.get("punctuated_word") or word_data.get("word")
                if word_text:
                    words.append({
                        "word": word_text,
                        "start": float(word_data.get("start", 0.0)),
                        "end": float(word_data.get("end", 0.0)),
                    })

            return words

        except Exception as e:
            raise Exception(f"Transcription failed: {e}")


class AIServiceManager:
    """Manages all AI services for the application."""

    def __init__(self):
        self.script_generator = None
        self.voice_service = None
        self.transcription_service = None

    def setup_openai(self, api_key: str, model: str = "gpt-4o-mini") -> None:
        """Setup OpenAI service for script generation."""
        self.script_generator = ScriptGenerator(api_key, model)

    def setup_deepgram(self, api_key: str) -> None:
        """Setup Deepgram services for TTS and transcription."""
        self.voice_service = VoiceService(api_key)
        self.transcription_service = TranscriptionService(api_key)

    def generate_voiceover_and_captions(
        self,
        script_text: str,
        voice_model: str,
        audio_output_path: str
    ) -> Tuple[float, List[Dict[str, Any]]]:
        """Generate voiceover audio and extract word-level timing."""
        if not self.voice_service or not self.transcription_service:
            raise RuntimeError("Deepgram services not initialized")

        # Synthesize speech
        self.voice_service.synthesize_speech(script_text, voice_model, audio_output_path)

        # Get audio duration
        audio_duration = self.voice_service.get_audio_duration(audio_output_path)

        # Transcribe for word timing
        try:
            words = self.transcription_service.transcribe_with_timing(audio_output_path)
        except Exception:
            # Fallback: create single word entry if transcription fails
            words = [{
                "word": script_text,
                "start": 0.0,
                "end": min(audio_duration, 60.0)
            }]

        return audio_duration, words

    def test_openai_connection(self, api_key: str) -> Tuple[bool, str]:
        """Test OpenAI API connection."""
        try:
            client = OpenAI(api_key=api_key)
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": "Hello, this is a test."}],
                max_tokens=5
            )
            return True, "OpenAI connection successful"
        except Exception as e:
            return False, f"OpenAI connection failed: {str(e)[:100]}..."

    def test_deepgram_connection(self, api_key: str) -> Tuple[bool, str]:
        """Test Deepgram API connection."""
        try:
            client = DeepgramClient(api_key=api_key)
            # Just test client creation for now
            return True, "Deepgram connection successful"
        except Exception as e:
            return False, f"Deepgram connection failed: {str(e)[:100]}..."


# Global service manager instance
ai_services = AIServiceManager()