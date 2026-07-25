"""
Test Mock Chant → Animation → Counter flow
"""

import sys
import time
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from core.event_bus import event_bus, ChantEvent, Event
from core.storage import StorageManager
from core.speech_recognition_engine import MockSpeechRecognitionEngine
from core.chant_validator import ChantValidator
from core.counter_manager import CounterManager
from core.streak_manager import StreakManager
from core.session_manager import SessionManager
from animation.handwriting_engine import HandwritingEngine, VisualizationMode

print("=" * 60)
print("TEST: Mock Chant → Animation → Counter Flow")
print("=" * 60)

# Initialize components
storage = StorageManager()
counter = CounterManager(storage)
streak = StreakManager(storage)
session = SessionManager(storage, counter)

speech_engine = MockSpeechRecognitionEngine(
    confidence_threshold=0.7,
    preferred_language='en-IN'
)

validator = ChantValidator(
    similarity_threshold=0.7,
    confidence_threshold=0.6,
    enable_fuzzy_matching=True
)

handwriting = HandwritingEngine(canvas_width=800, canvas_height=400)

# Start event bus
event_bus.start()

# Track events
events_received = []

def on_chant_validated(event):
    events_received.append(('CHANT_VALIDATED', event.data))
    print(f"[EVENT] CHANT_VALIDATED: {event.data}")

def on_rep_completed(event):
    events_received.append(('REP_COMPLETED', event.data))
    print(f"[EVENT] REP_COMPLETED: {event.data}")

# Subscribe to events
event_bus.subscribe(ChantEvent.CHANT_VALIDATED, on_chant_validated)
event_bus.subscribe(ChantEvent.REP_COMPLETED, on_rep_completed)

# Setup speech callback
def on_speech_result(result):
    print(f"[SPEECH] Recognized: '{result.text}' (confidence: {result.confidence:.2f})")
    validator.set_expected_mantra("Radha")
    validation = validator.validate(result.text, result.confidence)
    
    if validation.is_valid:
        print(f"[VALIDATION] ✓ Valid: '{validation.matched_text}'")
        event_bus.publish(Event(
            event_type=ChantEvent.CHANT_VALIDATED,
            timestamp=time.time(),
            data={
                'recognized_text': result.text,
                'matched_text': validation.matched_text,
                'confidence': validation.confidence,
                'mantra': 'Radha'
            },
            source='test'
        ))
    else:
        print(f"[VALIDATION] ✗ Rejected: {validation.reason}")

speech_engine.on_result = on_speech_result

# Start session
print("\n[1] Starting...")
session.start_session("Radha", "single")
speech_engine.start_listening()

# Test 1: Valid chant
print("\n[2] Adding valid mock chant: 'radha'")
speech_engine.add_mock_input("radha", confidence=0.9)
time.sleep(2)  # Wait for processing

# Test 2: Valid chant variant
print("\n[3] Adding valid mock chant: 'radhe'")
speech_engine.add_mock_input("radhe", confidence=0.85)
time.sleep(2)

# Test 3: Invalid chant
print("\n[4] Adding invalid mock chant: 'hello'")
speech_engine.add_mock_input("hello", confidence=0.9)
time.sleep(2)

# Test 4: Another valid chant
print("\n[5] Adding valid mock chant: 'radha'")
speech_engine.add_mock_input("radha", confidence=0.95)
time.sleep(2)

# Stop session
print("\n[6] Stopping session...")
speech_engine.stop_listening()
summary = session.stop_session()

# Check results
print("\n" + "=" * 60)
print("RESULTS")
print("=" * 60)

print(f"\nEvents received: {len(events_received)}")
for event_type, data in events_received:
    print(f"  - {event_type}: {data}")

counter_state = counter.get_state()
print(f"\nCounter state:")
print(f"  - Session reps: {counter_state.session_reps}")
print(f"  - Daily count: {counter_state.daily_count}")
print(f"  - Mala progress: {counter_state.mala_progress}")
print(f"  - Lifetime chants: {counter_state.lifetime_chants}")

print(f"\nSession summary:")
print(f"  - Chant count: {summary.chant_count}")
print(f"  - Duration: {summary.duration_minutes} minutes")

# Test animation generation
print("\n[7] Testing animation generation...")
svg = handwriting.generate_handwriting_svg("Radha", VisualizationMode.SINGLE, "english")
print(f"  - SVG length: {len(svg)} characters")
print(f"  - Contains background: {'fill' in svg}")
print(f"  - Contains stroke: {'stroke' in svg}")

# Stop event bus
event_bus.stop()

print("\n" + "=" * 60)
print("TEST COMPLETE")
print("=" * 60)

# Verify expectations
expected_valid_chants = 3  # radha, radhe, radha
actual_valid_chants = sum(1 for e in events_received if e[0] == 'CHANT_VALIDATED')

if actual_valid_chants == expected_valid_chants:
    print(f"✓ PASS: {actual_valid_chants}/{expected_valid_chants} chants validated")
else:
    print(f"✗ FAIL: Expected {expected_valid_chants} chants, got {actual_valid_chants}")

if counter_state.session_reps == expected_valid_chants:
    print(f"✓ PASS: Counter correctly incremented to {counter_state.session_reps}")
else:
    print(f"✗ FAIL: Expected counter {expected_valid_chants}, got {counter_state.session_reps}")

if len(svg) > 1000:
    print(f"✓ PASS: SVG generated successfully")
else:
    print(f"✗ FAIL: SVG too short or empty")
