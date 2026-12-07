"""Tests whether your key can generate images. Run: IMAGE_MODEL=gemini-2.5-flash-image python probe_images.py"""
import os
os.environ.setdefault("IMAGE_MODEL", "gemini-2.5-flash-image")
import illustrate
try:
    data = illustrate.png_from_gemini("a friendly robot examining a green leaf with a magnifying glass")
    if data:
        open("test.png", "wb").write(data); print("OK: image saved to test.png", len(data), "bytes")
    else:
        print("The model answered but returned no image")
except Exception as e:
    body = getattr(getattr(e, "response", None), "text", "") or str(e)
    print("FAIL:", body.replace("\n", " ")[:300])