"""
Test script to verify all imports work correctly
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

print("Testing imports...")

try:
    from core.event_bus import event_bus, ChantEvent, Event
    print("[OK] core.event_bus")
except Exception as e:
    print(f"[FAIL] core.event_bus: {e}")

try:
    from core.storage import StorageManager
    print("[OK] core.storage")
except Exception as e:
    print(f"[FAIL] core.storage: {e}")

try:
    from core.speech_recognition_engine import SpeechRecognitionEngine, MockSpeechRecognitionEngine
    print("[OK] core.speech_recognition_engine")
except Exception as e:
    print(f"[FAIL] core.speech_recognition_engine: {e}")

try:
    from core.chant_validator import ChantValidator
    print("[OK] core.chant_validator")
except Exception as e:
    print(f"[FAIL] core.chant_validator: {e}")

try:
    from core.counter_manager import CounterManager
    print("[OK] core.counter_manager")
except Exception as e:
    print(f"[FAIL] core.counter_manager: {e}")

try:
    from core.streak_manager import StreakManager
    print("[OK] core.streak_manager")
except Exception as e:
    print(f"[FAIL] core.streak_manager: {e}")

try:
    from core.session_manager import SessionManager
    print("[OK] core.session_manager")
except Exception as e:
    print(f"[FAIL] core.session_manager: {e}")

try:
    from animation.handwriting_engine import HandwritingEngine, VisualizationMode
    print("[OK] animation.handwriting_engine")
except Exception as e:
    print(f"[FAIL] animation.handwriting_engine: {e}")

try:
    from audio.meditation_audio_engine import MeditationAudioEngine
    print("[OK] audio.meditation_audio_engine")
except Exception as e:
    print(f"[FAIL] audio.meditation_audio_engine: {e}")

try:
    from ui.gradio_interface import ChantingAppUI
    print("[OK] ui.gradio_interface")
except Exception as e:
    print(f"[FAIL] ui.gradio_interface: {e}")

print("\nAll imports tested!")
