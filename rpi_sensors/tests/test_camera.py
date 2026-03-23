#!/usr/bin/env python3
"""
Pi Camera Module Test — Raspberry Pi 5
---------------------------------------
Captures frames from the Pi Camera and displays live info.
Saves a test image to verify the camera is working.

Run:
  python3 test_camera.py

Dependencies:
  sudo apt install -y python3-picamera2
"""

from picamera2 import Picamera2
import time
import os

def main():
    print("=" * 50)
    print("  Pi Camera Module Test")
    print("=" * 50)
    print()

    # Initialize camera
    print("[1/4] Initializing camera...")
    cam = Picamera2()

    config = cam.create_preview_configuration(
        main={"size": (640, 480), "format": "RGB888"}
    )
    cam.configure(config)
    cam.start()
    time.sleep(2)  # let auto-exposure settle
    print("       Camera started: 640x480")

    # Capture a test frame
    print("[2/4] Capturing test frame...")
    frame = cam.capture_array()
    print(f"       Frame shape: {frame.shape}")
    print(f"       Frame dtype: {frame.dtype}")
    print(f"       Frame size: {frame.nbytes / 1024:.1f} KB")

    # Save to file
    output_path = os.path.expanduser("~/test_capture.jpg")
    print(f"[3/4] Saving image to {output_path}...")
    try:
        import cv2
        bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
        cv2.imwrite(output_path, bgr)
        print(f"       Saved successfully ({os.path.getsize(output_path) / 1024:.1f} KB)")
    except ImportError:
        # Fallback without opencv
        from PIL import Image
        img = Image.fromarray(frame)
        output_path = os.path.expanduser("~/test_capture.png")
        img.save(output_path)
        print(f"       Saved as PNG ({os.path.getsize(output_path) / 1024:.1f} KB)")

    # Measure framerate
    print("[4/4] Measuring framerate (capturing 30 frames)...")
    start = time.time()
    for i in range(30):
        cam.capture_array()
    elapsed = time.time() - start
    fps = 30 / elapsed
    print(f"       Framerate: {fps:.1f} FPS")

    cam.stop()
    print()
    print("=" * 50)
    print(f"  RESULT: Camera is working. Image saved to:")
    print(f"  {output_path}")
    print("=" * 50)

if __name__ == "__main__":
    main()
