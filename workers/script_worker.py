"""
Worker thread for AI script generation.
"""

from PyQt6.QtCore import QObject, pyqtSignal
from core.ai_services import ScriptGenerator


class ScriptWorker(QObject):
    """Worker for handling script generation in a separate thread."""

    finished = pyqtSignal()
    error = pyqtSignal(str)
    success = pyqtSignal(str)

    def __init__(self, api_key: str, prompt: str, model: str,
                 style: str = "conversational", target_length: str = "60 seconds"):
        super().__init__()
        self.api_key = api_key
        self.prompt = prompt
        self.model = model
        self.style = style
        self.target_length = target_length

    def run(self):
        """Run the script generation process."""
        try:
            generator = ScriptGenerator(self.api_key, self.model)
            script = generator.generate_script(
                prompt=self.prompt,
                style=self.style,
                target_length=self.target_length
            )
            self.success.emit(script)

        except Exception as e:
            self.error.emit(f"Script generation failed: {e}")
        finally:
            self.finished.emit()