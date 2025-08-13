"""
Enhanced Video Editor Pro - Main Application Entry Point

A modular video editor application with AI-powered script generation,
advanced caption styling, and automated video processing.

Author: Enhanced Version
Date: August 12, 2025
"""

import sys
import os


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
        return False
    except Exception:
        return False


# Apply patch immediately
apply_pillow_patch()

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon

# Add project root to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ui.main_window import VideoEditorMainWindow
from ui.styles import apply_theme
from core.utils import check_ffmpeg


def setup_application():
    """Setup the QApplication with proper configuration."""
    # Enable high DPI scaling
    if hasattr(Qt, 'AA_EnableHighDpiScaling'):
        QApplication.setAttribute(Qt.ApplicationAttribute.AA_EnableHighDpiScaling, True)
    if hasattr(Qt, 'AA_UseHighDpiPixmaps'):
        QApplication.setAttribute(Qt.ApplicationAttribute.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)

    # Set application properties
    app.setApplicationName("Video Editor Pro")
    app.setApplicationVersion("2.0")
    app.setApplicationDisplayName("Video Editor Pro - Enhanced Edition")
    app.setOrganizationName("VideoEditorPro")
    app.setOrganizationDomain("videoeditorpro.com")

    # Set application icon if available
    icon_path = os.path.join(os.path.dirname(__file__), "assets", "icons", "app_icon.png")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    # Apply dark theme
    apply_theme(app)

    return app


def check_system_requirements():
    """Check and warn about system requirements."""
    issues = []

    # Check FFmpeg
    if not check_ffmpeg():
        issues.append("FFmpeg is not installed or not in PATH")

    # Check Python version
    if sys.version_info < (3, 8):
        issues.append(f"Python 3.8+ required (current: {sys.version_info.major}.{sys.version_info.minor})")

    # Check required packages
    required_packages = [
        'moviepy', 'deepgram-sdk', 'PyQt6', 'openai',
        'Pillow', 'numpy'
    ]

    missing_packages = []
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            missing_packages.append(package)

    if missing_packages:
        issues.append(f"Missing packages: {', '.join(missing_packages)}")

    return issues


def main():
    """Main application entry point."""
    try:
        # Check system requirements
        issues = check_system_requirements()
        if issues:
            print("⚠️  System Requirements Issues:")
            for issue in issues:
                print(f"   • {issue}")
            print("\nSome features may not work properly.")
            print()

        # Setup application
        app = setup_application()

        # Create and show main window
        main_window = VideoEditorMainWindow()

        # Connect cleanup handlers
        app.aboutToQuit.connect(main_window.cleanup_on_exit)

        # Show the main window
        main_window.show()

        # Center the window on screen
        main_window.center_on_screen()

        print("🚀 Video Editor Pro started successfully!")
        print("📋 Ready to create amazing videos with AI-powered captions")

        # Start the event loop
        return app.exec()

    except KeyboardInterrupt:
        print("\n👋 Application interrupted by user")
        return 0
    except Exception as e:
        print(f"❌ Fatal error starting application: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())