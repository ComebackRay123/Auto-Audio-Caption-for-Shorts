"""
Main window for the Video Editor Pro application.
"""

import os
import sys
import platform
import subprocess
from PyQt6.QtWidgets import (
    QMainWindow, QTabWidget, QStatusBar, QProgressBar, QMessageBox, QWidget
)
from PyQt6.QtCore import QThread, QTimer
from PyQt6.QtGui import QScreen

from config.settings import SettingsManager
from config.constants import DEEPGRAM_VOICES, OPENAI_MODELS
from ui.tabs.editor_tab import EditorTab
from ui.tabs.settings_tab import SettingsTab
from ui.tabs.advanced_tab import AdvancedTab
from workers.script_worker import ScriptWorker
from workers.video_worker import VideoWorker
from core.ai_services import ai_services
from core.utils import check_ffmpeg


class VideoEditorMainWindow(QMainWindow):
    """Main application window containing all tabs and functionality."""

    def __init__(self):
        super().__init__()

        # Initialize components
        self.settings_manager = SettingsManager()
        self.current_settings = {}
        self.thread = None
        self.worker = None

        # Setup UI
        self.init_ui()
        self.load_settings()
        self.check_system_requirements()

        # Setup auto-save timer
        self.auto_save_timer = QTimer()
        self.auto_save_timer.timeout.connect(self.auto_save_settings)
        self.auto_save_timer.start(30000)  # Save every 30 seconds

    def init_ui(self):
        """Initialize the user interface."""
        self.setWindowTitle("Video Editor Pro - Enhanced Edition")
        self.setGeometry(100, 100, 1200, 900)
        self.setMinimumSize(1000, 700)

        # Create central widget with tabs
        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        # Create tab instances
        self.editor_tab = EditorTab(self)
        self.settings_tab = SettingsTab(self)
        self.advanced_tab = AdvancedTab(self)

        # Add tabs to tab widget
        self.tabs.addTab(self.editor_tab, "📹 Editor")
        self.tabs.addTab(self.settings_tab, "⚙️ Settings")
        self.tabs.addTab(self.advanced_tab, "🔧 Advanced")

        # Setup status bar
        self.setup_status_bar()

        # Connect signals
        self.connect_signals()

    def setup_status_bar(self):
        """Setup the status bar with progress indicator."""
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)

        # Progress bar (hidden by default)
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setFixedWidth(200)
        self.status_bar.addPermanentWidget(self.progress_bar)

        # Initial status message
        self.status_bar.showMessage("Ready - Select video and generate script to begin")

    def connect_signals(self):
        """Connect signals between components."""
        # Editor tab signals
        self.editor_tab.script_generation_requested.connect(self.start_script_generation)
        self.editor_tab.video_generation_requested.connect(self.start_video_generation)
        self.editor_tab.api_test_requested.connect(self.test_api_connections)

        # Settings tab signals
        self.settings_tab.settings_changed.connect(self.on_settings_changed)
        self.settings_tab.clear_settings_requested.connect(self.clear_all_settings)

        # Tab change signal
        self.tabs.currentChanged.connect(self.on_tab_changed)

    def check_system_requirements(self):
        """Check system requirements and show warnings if needed."""
        issues = []

        if not check_ffmpeg():
            issues.append("FFmpeg is not installed or not in PATH")

        if issues:
            QMessageBox.warning(
                self,
                "System Requirements",
                "Some system requirements are not met:\n\n" +
                "\n".join(f"• {issue}" for issue in issues) +
                "\n\nSome features may not work properly."
            )

    def center_on_screen(self):
        """Center the window on the primary screen."""
        screen = QScreen.availableGeometry(self.screen())
        size = self.geometry()
        self.move(
            (screen.width() - size.width()) // 2,
            (screen.height() - size.height()) // 2
        )

    # Settings Management
    def load_settings(self):
        """Load application settings."""
        self.current_settings = self.settings_manager.load_settings()

        # Apply settings to tabs
        self.editor_tab.apply_settings(self.current_settings)
        self.settings_tab.apply_settings(self.current_settings)
        self.advanced_tab.apply_settings(self.current_settings)

        self.status_bar.showMessage("Settings loaded", 2000)

    def save_settings(self):
        """Save current application settings."""
        # Collect settings from all tabs
        settings = {}
        settings.update(self.editor_tab.get_settings())
        settings.update(self.settings_tab.get_settings())
        settings.update(self.advanced_tab.get_settings())

        # Save to file
        if self.settings_manager.save_settings(settings):
            self.current_settings = settings
            return True
        return False

    def auto_save_settings(self):
        """Auto-save settings periodically."""
        self.save_settings()

    def on_settings_changed(self):
        """Handle settings changes."""
        # Update current settings without saving yet
        pass

    def clear_all_settings(self):
        """Clear all application settings."""
        reply = QMessageBox.question(
            self,
            'Confirm Clear Settings',
            "Are you sure you want to clear all settings?\n"
            "This will remove all saved API keys and preferences.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            if self.settings_manager.clear_settings():
                # Reset all tabs to defaults
                default_settings = self.settings_manager.default_settings
                self.editor_tab.apply_settings(default_settings)
                self.settings_tab.apply_settings(default_settings)
                self.advanced_tab.apply_settings(default_settings)

                self.current_settings = default_settings
                self.status_bar.showMessage("Settings cleared successfully", 3000)

    # AI Operations
    def start_script_generation(self, prompt, style, target_length):
        """Start AI script generation process."""
        api_settings = self.settings_manager.get_api_settings(self.current_settings)

        if not api_settings.get("openai_api_key"):
            self.show_error("Please enter your OpenAI API key in the Settings tab.")
            return

        if not prompt.strip():
            self.show_error("Please enter a prompt for script generation.")
            return

        # Get OpenAI model
        openai_model = OPENAI_MODELS.get(
            self.settings_tab.combo_openai_model.currentText(),
            "gpt-4o-mini"
        )

        # Setup UI for processing
        self.editor_tab.set_script_generation_state(True)
        self.status_bar.showMessage("Generating AI script...")

        # Create worker thread
        self.thread = QThread()
        self.worker = ScriptWorker(
            api_settings["openai_api_key"],
            prompt,
            openai_model,
            style,
            target_length
        )
        self.worker.moveToThread(self.thread)

        # Connect signals
        self.thread.started.connect(self.worker.run)
        self.worker.finished.connect(self.thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.thread.deleteLater)
        self.worker.success.connect(self.on_script_generated)
        self.worker.error.connect(self.on_error)

        # Start processing
        self.thread.start()

    def start_video_generation(self, video_path, script_text, output_path, caption_style, video_settings):
        """Start video generation process."""
        api_settings = self.settings_manager.get_api_settings(self.current_settings)

        if not api_settings.get("deepgram_api_key"):
            self.show_error("Please enter your Deepgram API key in the Settings tab.")
            return

        # Validation
        if not all([video_path, script_text.strip(), output_path]):
            self.show_error(
                "Please ensure all required fields are filled:\n"
                "• Video file selected\n"
                "• Script content\n"
                "• Output path specified"
            )
            return

        # Get Deepgram model
        deepgram_model = DEEPGRAM_VOICES.get(
            self.settings_tab.combo_deepgram_model.currentText(),
            "aura-2-asteria-en"
        )

        # Setup UI for processing
        self.editor_tab.set_video_generation_state(True)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)

        # Create worker thread
        self.thread = QThread()
        self.worker = VideoWorker(
            video_path,
            script_text,
            api_settings["deepgram_api_key"],
            deepgram_model,
            output_path,
            caption_style,
            video_settings.get("use_gpu", True),
            video_settings.get("fast_encode", True)
        )
        self.worker.moveToThread(self.thread)

        # Connect signals
        self.thread.started.connect(self.worker.run)
        self.worker.finished.connect(self.thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.thread.deleteLater)

        self.worker.progress.connect(self.status_bar.showMessage)
        self.worker.progress_value.connect(self.progress_bar.setValue)
        self.worker.error.connect(self.on_error)
        self.worker.success.connect(self.on_video_generated)

        # Start processing
        self.thread.start()

    def test_api_connections(self):
        """Test API connections."""
        api_settings = self.settings_manager.get_api_settings(self.current_settings)
        results = []

        # Test OpenAI
        if api_settings.get("openai_api_key"):
            success, message = ai_services.test_openai_connection(api_settings["openai_api_key"])
            results.append(f"{'✅' if success else '❌'} OpenAI: {message}")
        else:
            results.append("⚠️ OpenAI: No API key provided")

        # Test Deepgram
        if api_settings.get("deepgram_api_key"):
            success, message = ai_services.test_deepgram_connection(api_settings["deepgram_api_key"])
            results.append(f"{'✅' if success else '❌'} Deepgram: {message}")
        else:
            results.append("⚠️ Deepgram: No API key provided")

        QMessageBox.information(self, "API Test Results", "\n".join(results))

    # Event Handlers
    def on_script_generated(self, script):
        """Handle successful script generation."""
        self.editor_tab.set_generated_script(script)
        self.status_bar.showMessage("✅ AI script generated successfully!", 5000)
        self.reset_ui_after_task()

    def on_video_generated(self, message):
        """Handle successful video generation."""
        self.status_bar.showMessage(message, 10000)
        self.reset_ui_after_task()

        # Show completion dialog
        msg_box = QMessageBox(self)
        msg_box.setIcon(QMessageBox.Icon.Information)
        msg_box.setWindowTitle("Video Generation Complete!")
        msg_box.setText(message)
        msg_box.addButton("Open Output Folder", QMessageBox.ButtonRole.ActionRole)
        msg_box.addButton("Generate Another", QMessageBox.ButtonRole.AcceptRole)
        msg_box.addButton("Close", QMessageBox.ButtonRole.RejectRole)

        reply = msg_box.exec()

        if reply == 0:  # Open folder
            self.open_output_folder()

    def on_error(self, message):
        """Handle processing errors."""
        self.show_error(message)
        self.reset_ui_after_task()

    def on_tab_changed(self, index):
        """Handle tab change events."""
        # Auto-save when switching tabs
        self.save_settings()

    def reset_ui_after_task(self):
        """Reset UI state after completing a task."""
        self.editor_tab.set_script_generation_state(False)
        self.editor_tab.set_video_generation_state(False)
        self.progress_bar.setVisible(False)

    def show_error(self, message):
        """Show an error message to the user."""
        self.status_bar.showMessage(f"❌ Error: {message}", 10000)

        # Enhanced error dialog
        msg_box = QMessageBox(self)
        msg_box.setIcon(QMessageBox.Icon.Critical)
        msg_box.setWindowTitle("Error")
        msg_box.setText("An error occurred:")
        msg_box.setDetailedText(str(message))
        msg_box.setStandardButtons(QMessageBox.StandardButton.Ok)
        msg_box.exec()

    def open_output_folder(self):
        """Open the output folder in the file manager."""
        output_folder = self.current_settings.get("output_folder", "")
        if output_folder and os.path.exists(output_folder):
            try:
                if sys.platform == "win32":
                    os.startfile(output_folder)
                elif sys.platform == "darwin":
                    subprocess.run(["open", output_folder])
                else:
                    subprocess.run(["xdg-open", output_folder])
            except Exception as e:
                self.show_error(f"Could not open folder: {e}")

    # Cleanup and Exit
    def cleanup_on_exit(self):
        """Cleanup when application is about to exit."""
        # Save settings
        self.save_settings()

        # Stop auto-save timer
        if self.auto_save_timer.isActive():
            self.auto_save_timer.stop()

        # Clean up any running threads
        if self.thread and self.thread.isRunning():
            self.thread.terminate()
            self.thread.wait(3000)

    def closeEvent(self, event):
        """Handle window close event."""
        # Check if processing is running
        if self.thread and self.thread.isRunning():
            reply = QMessageBox.question(
                self,
                'Processing in Progress',
                "Video processing is still running. Force quit?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.No:
                event.ignore()
                return

        # Cleanup and accept close
        self.cleanup_on_exit()
        event.accept()