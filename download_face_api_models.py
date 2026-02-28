#!/usr/bin/env python3
"""
Download face-api.js model files to /static/models/.
This enables facial expression and landmark detection for nonverbal monitoring.
"""

import os
import urllib.request
import json

MODEL_DIR = os.path.join(os.path.dirname(__file__), 'static', 'models')

# Create directory if it doesn't exist
os.makedirs(MODEL_DIR, exist_ok=True)

# Face-api models to download
MODELS = [
    # Tiny Face Detector
    'https://unpkg.com/face-api.js@0.22.2/weights/tiny_face_detector_model-weights_manifest.json',
    'https://unpkg.com/face-api.js@0.22.2/weights/tiny_face_detector_model.bin',
    
    # Face Landmark 68 Tiny Net (lightweight)
    'https://unpkg.com/face-api.js@0.22.2/weights/face_landmark_68_tiny_model-weights_manifest.json',
    'https://unpkg.com/face-api.js@0.22.2/weights/face_landmark_68_tiny_model.bin',
    
    # Face Expression Net
    'https://unpkg.com/face-api.js@0.22.2/weights/face_expression_model-weights_manifest.json',
    'https://unpkg.com/face-api.js@0.22.2/weights/face_expression_model.bin',
]

print(f"Downloading face-api models to {MODEL_DIR}...")

for url in MODELS:
    filename = os.path.basename(url)
    filepath = os.path.join(MODEL_DIR, filename)
    
    if os.path.exists(filepath):
        print(f"✓ {filename} already exists")
    else:
        try:
            print(f"⬇ Downloading {filename}...")
            urllib.request.urlretrieve(url, filepath)
            size_mb = os.path.getsize(filepath) / (1024 * 1024)
            print(f"✓ {filename} ({size_mb:.2f} MB)")
        except Exception as e:
            print(f"✗ Failed to download {filename}: {e}")

print("\nDone! face-api models are ready. Restart your Flask app and run an interview.")
