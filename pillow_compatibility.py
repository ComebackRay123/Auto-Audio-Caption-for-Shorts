"""
Pillow compatibility patch for newer versions.
Import this module before any other imports that use PIL/Pillow.
"""

def apply_pillow_compatibility():
    """Apply compatibility patch for Pillow 10+ versions."""
    try:
        from PIL import Image

        # Check if ANTIALIAS attribute exists
        if not hasattr(Image, 'ANTIALIAS'):
            # Add the missing attribute for backward compatibility
            Image.ANTIALIAS = Image.Resampling.LANCZOS
            print("✅ Applied Pillow ANTIALIAS compatibility patch")

        # Also ensure other old attributes exist if needed
        if not hasattr(Image, 'NEAREST'):
            Image.NEAREST = Image.Resampling.NEAREST

        if not hasattr(Image, 'BILINEAR'):
            Image.BILINEAR = Image.Resampling.BILINEAR

        if not hasattr(Image, 'BICUBIC'):
            Image.BICUBIC = Image.Resampling.BICUBIC

        return True

    except ImportError:
        print("⚠️ PIL/Pillow not found, skipping compatibility patch")
        return False
    except Exception as e:
        print(f"⚠️ Could not apply Pillow compatibility patch: {e}")
        return False

# Apply the patch immediately when this module is imported
apply_pillow_compatibility()