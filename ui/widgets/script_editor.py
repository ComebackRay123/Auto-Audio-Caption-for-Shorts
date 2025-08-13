"""
Script editor widget with word count and file operations.
"""

import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QTextEdit, QFileDialog, QMessageBox
)
from PyQt6.QtCore import pyqtSignal

from core.utils import count_words, estimate_seconds_from_text


class ScriptEditorWidget(QWidget):
    """Widget for editing video scripts with additional features."""

    script_changed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
        self.connect_signals()

    def init_ui(self):
        """Initialize the user interface."""
        layout = QVBoxLayout(self)

        # Header with title and tools
        header_layout = QHBoxLayout()

        # Title
        title_label = QLabel("📝 Script Editor")
        title_label.setStyleSheet("font-size: 14px; font-weight: 600; color: #ffffff;")
        header_layout.addWidget(title_label)

        header_layout.addStretch()

        # Word count display
        self.label_word_count = QLabel("Words: 0")
        self.label_word_count.setStyleSheet("color: #007ACC; font-weight: 500;")
        header_layout.addWidget(self.label_word_count)

        layout.addLayout(header_layout)

        # Script tools
        tools_layout = QHBoxLayout()

        self.button_clear_script = QPushButton("🗑️ Clear")
        self.button_clear_script.setToolTip("Clear all script content")
        tools_layout.addWidget(self.button_clear_script)

        self.button_save_script = QPushButton("💾 Save")
        self.button_save_script.setToolTip("Save script to file")
        tools_layout.addWidget(self.button_save_script)

        self.button_load_script = QPushButton("📂 Load")
        self.button_load_script.setToolTip("Load script from file")
        tools_layout.addWidget(self.button_load_script)

        tools_layout.addStretch()

        # Estimated duration display
        self.label_duration = QLabel("Duration: 0s")
        self.label_duration.setStyleSheet("color: #cccccc; font-size: 11px;")
        tools_layout.addWidget(self.label_duration)

        layout.addLayout(tools_layout)

        # Script text editor
        self.textbox_script = QTextEdit()
        self.textbox_script.setPlaceholderText("Your video script will appear here...")
        self.textbox_script.setMinimumHeight(200)
        layout.addWidget(self.textbox_script)

        # Character and line count
        stats_layout = QHBoxLayout()
        self.label_char_count = QLabel("Characters: 0")
        self.label_char_count.setStyleSheet("color: #888888; font-size: 10px;")
        stats_layout.addWidget(self.label_char_count)

        stats_layout.addStretch()

        self.label_line_count = QLabel("Lines: 0")
        self.label_line_count.setStyleSheet("color: #888888; font-size: 10px;")
        stats_layout.addWidget(self.label_line_count)

        layout.addLayout(stats_layout)

    def connect_signals(self):
        """Connect widget signals."""
        self.textbox_script.textChanged.connect(self.on_text_changed)
        self.button_clear_script.clicked.connect(self.clear_script)
        self.button_save_script.clicked.connect(self.save_script)
        self.button_load_script.clicked.connect(self.load_script)

    def on_text_changed(self):
        """Handle text changes and update statistics."""
        text = self.textbox_script.toPlainText()

        # Update word count
        word_count = count_words(text)
        self.label_word_count.setText(f"Words: {word_count}")

        # Update estimated duration
        estimated_duration = estimate_seconds_from_text(text)
        if estimated_duration > 0:
            if estimated_duration >= 60:
                minutes = int(estimated_duration // 60)
                seconds = int(estimated_duration % 60)
                duration_text = f"Duration: ~{minutes}m {seconds}s"
            else:
                duration_text = f"Duration: ~{estimated_duration:.1f}s"
            self.label_duration.setText(duration_text)
        else:
            self.label_duration.setText("Duration: 0s")

        # Update character count
        char_count = len(text)
        self.label_char_count.setText(f"Characters: {char_count}")

        # Update line count
        line_count = len(text.splitlines()) if text.strip() else 0
        self.label_line_count.setText(f"Lines: {line_count}")

        # Emit signal for external listeners
        self.script_changed.emit(text)

    def clear_script(self):
        """Clear the script content with confirmation."""
        if self.textbox_script.toPlainText().strip():
            reply = QMessageBox.question(
                self,
                'Clear Script',
                "Are you sure you want to clear the script content?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                self.textbox_script.clear()
        else:
            self.textbox_script.clear()

    def save_script(self):
        """Save script to a text file."""
        text = self.textbox_script.toPlainText()
        if not text.strip():
            QMessageBox.information(self, "Save Script", "No script content to save.")
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Script",
            "script.txt",
            "Text Files (*.txt);;All Files (*)"
        )

        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(text)

                filename = os.path.basename(file_path)
                QMessageBox.information(
                    self,
                    "Save Script",
                    f"Script saved successfully to {filename}"
                )

            except Exception as e:
                QMessageBox.critical(
                    self,
                    "Save Error",
                    f"Could not save script:\n{str(e)}"
                )

    def load_script(self):
        """Load script from a text file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Load Script",
            "",
            "Text Files (*.txt);;All Files (*)"
        )

        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()

                # Confirm if current script will be replaced
                current_text = self.textbox_script.toPlainText().strip()
                if current_text:
                    reply = QMessageBox.question(
                        self,
                        'Load Script',
                        "Loading a new script will replace the current content. Continue?",
                        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                    )
                    if reply == QMessageBox.StandardButton.No:
                        return

                self.textbox_script.setPlainText(content)

                filename = os.path.basename(file_path)
                QMessageBox.information(
                    self,
                    "Load Script",
                    f"Script loaded successfully from {filename}"
                )

            except Exception as e:
                QMessageBox.critical(
                    self,
                    "Load Error",
                    f"Could not load script:\n{str(e)}"
                )

    def get_script_text(self) -> str:
        """Get the current script text."""
        return self.textbox_script.toPlainText()

    def set_script_text(self, text: str):
        """Set the script text."""
        self.textbox_script.setPlainText(text)

    def append_script_text(self, text: str):
        """Append text to the current script."""
        current_text = self.textbox_script.toPlainText()
        if current_text and not current_text.endswith('\n'):
            text = '\n' + text
        self.textbox_script.append(text)

    def get_word_count(self) -> int:
        """Get the current word count."""
        return count_words(self.textbox_script.toPlainText())

    def get_estimated_duration(self) -> float:
        """Get the estimated duration in seconds."""
        return estimate_seconds_from_text(self.textbox_script.toPlainText())

    def is_empty(self) -> bool:
        """Check if the script is empty."""
        return not self.textbox_script.toPlainText().strip()

    def set_read_only(self, read_only: bool):
        """Set the editor to read-only mode."""
        self.textbox_script.setReadOnly(read_only)

        # Update button states
        self.button_clear_script.setEnabled(not read_only)
        self.button_load_script.setEnabled(not read_only)

    def focus_editor(self):
        """Set focus to the text editor."""
        self.textbox_script.setFocus()

    def select_all_text(self):
        """Select all text in the editor."""
        self.textbox_script.selectAll()

    def get_selection(self) -> str:
        """Get the currently selected text."""
        cursor = self.textbox_script.textCursor()
        return cursor.selectedText()

    def replace_selection(self, text: str):
        """Replace the currently selected text."""
        cursor = self.textbox_script.textCursor()
        cursor.insertText(text)

    def insert_at_cursor(self, text: str):
        """Insert text at the current cursor position."""
        cursor = self.textbox_script.textCursor()
        cursor.insertText(text)