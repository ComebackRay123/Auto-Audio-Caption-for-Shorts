"""
Settings tab for API configuration and preferences.
"""

from typing import Dict, Any
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QGridLayout, QHBoxLayout, QPushButton, QLabel,
    QLineEdit, QComboBox, QGroupBox, QCheckBox, QFileDialog
)
from PyQt6.QtCore import pyqtSignal

from config.constants import DEEPGRAM_VOICES, OPENAI_MODELS


class SettingsTab(QWidget):
    """Settings tab for API keys and application preferences."""

    settings_changed = pyqtSignal()
    clear_settings_requested = pyqtSignal()
    api_test_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_window = parent
        self.init_ui()
        self.connect_signals()

    def init_ui(self):
        """Initialize the user interface."""
        layout = QVBoxLayout(self)

        # API Configuration Group
        api_group = self.create_api_configuration_group()
        layout.addWidget(api_group)

        # Output Configuration Group
        output_group = self.create_output_configuration_group()
        layout.addWidget(output_group)

        # Application Preferences Group
        prefs_group = self.create_preferences_group()
        layout.addWidget(prefs_group)

        # Action buttons
        actions_layout = self.create_action_buttons()
        layout.addLayout(actions_layout)

        layout.addStretch()

    def create_api_configuration_group(self) -> QGroupBox:
        """Create API configuration controls."""
        group = QGroupBox("🔑 API Configuration")
        layout = QGridLayout(group)

        # Deepgram settings
        layout.addWidget(QLabel("Deepgram API Key:"), 0, 0)
        self.line_edit_deepgram_key = QLineEdit()
        self.line_edit_deepgram_key.setEchoMode(QLineEdit.EchoMode.Password)
        self.line_edit_deepgram_key.setPlaceholderText("Enter your Deepgram API key for voice synthesis")
        layout.addWidget(self.line_edit_deepgram_key, 0, 1)

        # Show/hide Deepgram key button
        self.button_toggle_deepgram = QPushButton("👁")
        self.button_toggle_deepgram.setFixedSize(30, 30)
        self.button_toggle_deepgram.setToolTip("Show/hide API key")
        layout.addWidget(self.button_toggle_deepgram, 0, 2)

        layout.addWidget(QLabel("Voice Model:"), 1, 0)
        self.combo_deepgram_model = QComboBox()
        self.combo_deepgram_model.addItems(DEEPGRAM_VOICES.keys())
        self.combo_deepgram_model.setToolTip("Select the voice model for speech synthesis")
        layout.addWidget(self.combo_deepgram_model, 1, 1, 1, 2)

        # OpenAI settings
        layout.addWidget(QLabel("OpenAI API Key:"), 2, 0)
        self.line_edit_openai_key = QLineEdit()
        self.line_edit_openai_key.setEchoMode(QLineEdit.EchoMode.Password)
        self.line_edit_openai_key.setPlaceholderText("Enter your OpenAI API key for script generation")
        layout.addWidget(self.line_edit_openai_key, 2, 1)

        # Show/hide OpenAI key button
        self.button_toggle_openai = QPushButton("👁")
        self.button_toggle_openai.setFixedSize(30, 30)
        self.button_toggle_openai.setToolTip("Show/hide API key")
        layout.addWidget(self.button_toggle_openai, 2, 2)

        layout.addWidget(QLabel("Script Model:"), 3, 0)
        self.combo_openai_model = QComboBox()
        self.combo_openai_model.addItems(OPENAI_MODELS.keys())
        self.combo_openai_model.setToolTip("Select the AI model for script generation")
        layout.addWidget(self.combo_openai_model, 3, 1, 1, 2)

        return group

    def create_output_configuration_group(self) -> QGroupBox:
        """Create output configuration controls."""
        group = QGroupBox("📁 Output Configuration")
        layout = QGridLayout(group)

        # Output folder
        layout.addWidget(QLabel("Default Output Folder:"), 0, 0)
        self.line_edit_output_folder = QLineEdit()
        self.line_edit_output_folder.setReadOnly(True)
        self.line_edit_output_folder.setPlaceholderText("Select default output folder...")
        layout.addWidget(self.line_edit_output_folder, 0, 1)

        self.button_select_folder = QPushButton("Browse...")
        layout.addWidget(self.button_select_folder, 0, 2)

        # File naming options
        layout.addWidget(QLabel("File Naming:"), 1, 0)
        naming_layout = QHBoxLayout()

        self.checkbox_auto_timestamp = QCheckBox("Include timestamp in filename")
        self.checkbox_auto_timestamp.setChecked(True)
        self.checkbox_auto_timestamp.setToolTip("Add timestamp to avoid filename conflicts")
        naming_layout.addWidget(self.checkbox_auto_timestamp)

        self.checkbox_auto_open_folder = QCheckBox("Open folder after generation")
        self.checkbox_auto_open_folder.setChecked(True)
        self.checkbox_auto_open_folder.setToolTip("Automatically open output folder when video is ready")
        naming_layout.addWidget(self.checkbox_auto_open_folder)

        naming_layout.addStretch()
        layout.addLayout(naming_layout, 1, 1, 1, 2)

        return group

    def create_preferences_group(self) -> QGroupBox:
        """Create application preferences controls."""
        group = QGroupBox("⚙️ Application Preferences")
        layout = QGridLayout(group)

        # Auto-save preferences
        layout.addWidget(QLabel("Auto-save:"), 0, 0)
        autosave_layout = QHBoxLayout()

        self.checkbox_auto_save_settings = QCheckBox("Auto-save settings")
        self.checkbox_auto_save_settings.setChecked(True)
        self.checkbox_auto_save_settings.setToolTip("Automatically save settings every 30 seconds")
        autosave_layout.addWidget(self.checkbox_auto_save_settings)

        self.checkbox_auto_save_scripts = QCheckBox("Auto-save scripts")
        self.checkbox_auto_save_scripts.setChecked(False)
        self.checkbox_auto_save_scripts.setToolTip("Automatically save script drafts")
        autosave_layout.addWidget(self.checkbox_auto_save_scripts)

        autosave_layout.addStretch()
        layout.addLayout(autosave_layout, 0, 1, 1, 2)

        # Notification preferences
        layout.addWidget(QLabel("Notifications:"), 1, 0)
        notification_layout = QHBoxLayout()

        self.checkbox_sound_notifications = QCheckBox("Sound notifications")
        self.checkbox_sound_notifications.setChecked(True)
        self.checkbox_sound_notifications.setToolTip("Play sound when processing completes")
        notification_layout.addWidget(self.checkbox_sound_notifications)

        self.checkbox_system_notifications = QCheckBox("System notifications")
        self.checkbox_system_notifications.setChecked(True)
        self.checkbox_system_notifications.setToolTip("Show system notifications")
        notification_layout.addWidget(self.checkbox_system_notifications)

        notification_layout.addStretch()
        layout.addLayout(notification_layout, 1, 1, 1, 2)

        # Performance preferences
        layout.addWidget(QLabel("Performance:"), 2, 0)
        performance_layout = QHBoxLayout()

        self.checkbox_remember_window_size = QCheckBox("Remember window size")
        self.checkbox_remember_window_size.setChecked(True)
        self.checkbox_remember_window_size.setToolTip("Remember window size and position")
        performance_layout.addWidget(self.checkbox_remember_window_size)

        self.checkbox_minimize_to_tray = QCheckBox("Minimize to system tray")
        self.checkbox_minimize_to_tray.setChecked(False)
        self.checkbox_minimize_to_tray.setToolTip("Minimize to system tray instead of taskbar")
        performance_layout.addWidget(self.checkbox_minimize_to_tray)

        performance_layout.addStretch()
        layout.addLayout(performance_layout, 2, 1, 1, 2)

        return group

    def create_action_buttons(self) -> QHBoxLayout:
        """Create action buttons layout."""
        layout = QHBoxLayout()

        # Test APIs button
        self.button_test_apis = QPushButton("🧪 Test API Connections")
        self.button_test_apis.setToolTip("Test connectivity to OpenAI and Deepgram APIs")
        layout.addWidget(self.button_test_apis)

        # Clear settings button
        self.button_clear_settings = QPushButton("🗑️ Clear All Settings")
        self.button_clear_settings.setObjectName("ClearButton")
        self.button_clear_settings.setToolTip("Clear all saved settings and API keys")
        layout.addWidget(self.button_clear_settings)

        # Import/Export settings
        self.button_export_settings = QPushButton("📤 Export Settings")
        self.button_export_settings.setToolTip("Export settings to file")
        layout.addWidget(self.button_export_settings)

        self.button_import_settings = QPushButton("📥 Import Settings")
        self.button_import_settings.setToolTip("Import settings from file")
        layout.addWidget(self.button_import_settings)

        layout.addStretch()

        return layout

    def connect_signals(self):
        """Connect widget signals."""
        # API key visibility toggles
        self.button_toggle_deepgram.clicked.connect(
            lambda: self.toggle_password_visibility(self.line_edit_deepgram_key)
        )
        self.button_toggle_openai.clicked.connect(
            lambda: self.toggle_password_visibility(self.line_edit_openai_key)
        )

        # Folder selection
        self.button_select_folder.clicked.connect(self.select_output_folder)

        # Action buttons
        self.button_test_apis.clicked.connect(self.api_test_requested.emit)
        self.button_clear_settings.clicked.connect(self.clear_settings_requested.emit)
        self.button_export_settings.clicked.connect(self.export_settings)
        self.button_import_settings.clicked.connect(self.import_settings)

        # Settings change notifications
        for widget in [
            self.line_edit_deepgram_key, self.line_edit_openai_key, self.line_edit_output_folder,
            self.combo_deepgram_model, self.combo_openai_model, self.checkbox_auto_timestamp,
            self.checkbox_auto_open_folder, self.checkbox_auto_save_settings, self.checkbox_auto_save_scripts,
            self.checkbox_sound_notifications, self.checkbox_system_notifications,
            self.checkbox_remember_window_size, self.checkbox_minimize_to_tray
        ]:
            if hasattr(widget, 'textChanged'):
                widget.textChanged.connect(self.settings_changed.emit)
            elif hasattr(widget, 'currentTextChanged'):
                widget.currentTextChanged.connect(self.settings_changed.emit)
            elif hasattr(widget, 'toggled'):
                widget.toggled.connect(self.settings_changed.emit)

    def toggle_password_visibility(self, line_edit: QLineEdit):
        """Toggle password visibility for API key fields."""
        if line_edit.echoMode() == QLineEdit.EchoMode.Password:
            line_edit.setEchoMode(QLineEdit.EchoMode.Normal)
        else:
            line_edit.setEchoMode(QLineEdit.EchoMode.Password)

    def select_output_folder(self):
        """Open dialog to select output folder."""
        folder = QFileDialog.getExistingDirectory(self, "Select Default Output Folder")
        if folder:
            self.line_edit_output_folder.setText(folder)
            self.settings_changed.emit()

    def export_settings(self):
        """Export current settings to a file."""
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Settings",
            "video_editor_settings.json",
            "JSON Files (*.json);;All Files (*)"
        )

        if file_path:
            try:
                import json
                settings = self.get_settings()

                # Remove sensitive information for export
                export_settings = settings.copy()
                export_settings.pop('deepgram_api_key', None)
                export_settings.pop('openai_api_key', None)

                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(export_settings, f, indent=4, ensure_ascii=False)

                if self.parent_window:
                    self.parent_window.status_bar.showMessage(
                        f"Settings exported to {os.path.basename(file_path)}", 3000
                    )
            except Exception as e:
                if self.parent_window:
                    self.parent_window.show_error(f"Could not export settings: {e}")

    def import_settings(self):
        """Import settings from a file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Import Settings",
            "",
            "JSON Files (*.json);;All Files (*)"
        )

        if file_path:
            try:
                import json
                with open(file_path, 'r', encoding='utf-8') as f:
                    imported_settings = json.load(f)

                # Apply imported settings
                self.apply_settings(imported_settings)

                if self.parent_window:
                    self.parent_window.status_bar.showMessage(
                        f"Settings imported from {os.path.basename(file_path)}", 3000
                    )

            except Exception as e:
                if self.parent_window:
                    self.parent_window.show_error(f"Could not import settings: {e}")

    def get_settings(self) -> Dict[str, Any]:
        """Get all settings from this tab."""
        return {
            # API settings
            "deepgram_api_key": self.line_edit_deepgram_key.text(),
            "openai_api_key": self.line_edit_openai_key.text(),
            "deepgram_model": DEEPGRAM_VOICES.get(self.combo_deepgram_model.currentText()),
            "openai_model": OPENAI_MODELS.get(self.combo_openai_model.currentText()),

            # Output settings
            "output_folder": self.line_edit_output_folder.text(),
            "auto_timestamp": self.checkbox_auto_timestamp.isChecked(),
            "auto_open_folder": self.checkbox_auto_open_folder.isChecked(),

            # Application preferences
            "auto_save_settings": self.checkbox_auto_save_settings.isChecked(),
            "auto_save_scripts": self.checkbox_auto_save_scripts.isChecked(),
            "sound_notifications": self.checkbox_sound_notifications.isChecked(),
            "system_notifications": self.checkbox_system_notifications.isChecked(),
            "remember_window_size": self.checkbox_remember_window_size.isChecked(),
            "minimize_to_tray": self.checkbox_minimize_to_tray.isChecked(),
        }

    def apply_settings(self, settings: Dict[str, Any]):
        """Apply settings to this tab."""
        # API settings
        self.line_edit_deepgram_key.setText(settings.get("deepgram_api_key", ""))
        self.line_edit_openai_key.setText(settings.get("openai_api_key", ""))

        # Set model selections
        deepgram_model = settings.get("deepgram_model")
        if deepgram_model:
            for display_name, model_id in DEEPGRAM_VOICES.items():
                if model_id == deepgram_model:
                    self.combo_deepgram_model.setCurrentText(display_name)
                    break

        openai_model = settings.get("openai_model")
        if openai_model:
            for display_name, model_id in OPENAI_MODELS.items():
                if model_id == openai_model:
                    self.combo_openai_model.setCurrentText(display_name)
                    break

        # Output settings
        self.line_edit_output_folder.setText(settings.get("output_folder", ""))
        self.checkbox_auto_timestamp.setChecked(settings.get("auto_timestamp", True))
        self.checkbox_auto_open_folder.setChecked(settings.get("auto_open_folder", True))

        # Application preferences
        self.checkbox_auto_save_settings.setChecked(settings.get("auto_save_settings", True))
        self.checkbox_auto_save_scripts.setChecked(settings.get("auto_save_scripts", False))
        self.checkbox_sound_notifications.setChecked(settings.get("sound_notifications", True))
        self.checkbox_system_notifications.setChecked(settings.get("system_notifications", True))
        self.checkbox_remember_window_size.setChecked(settings.get("remember_window_size", True))
        self.checkbox_minimize_to_tray.setChecked(settings.get("minimize_to_tray", False))