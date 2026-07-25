"""
Radha Chanting and Meditation Counter - Main Application Entry Point
Voice-guided chanting with handwritten mantra art and digital mala.
"""

import sys
import logging
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from core.event_bus import event_bus
from core.storage import StorageManager
from core.speech_recognition_engine import SpeechRecognitionEngine, MockSpeechRecognitionEngine
from core.chant_validator import ChantValidator
from core.counter_manager import CounterManager
from core.streak_manager import StreakManager
from core.session_manager import SessionManager
from animation.handwriting_engine import HandwritingEngine, VisualizationMode
from audio.meditation_audio_engine import MeditationAudioEngine
from ui.gradio_interface_v2 import ChantingAppUIV2

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class RadhaChantingApp:
    """
    Main application class that orchestrates all components.
    """
    
    def __init__(self, use_mock_speech: bool = False):
        """
        Initialize the application.
        
        Args:
            use_mock_speech: Use mock speech recognition for testing
        """
        logger.info("Initializing Radha Chanting App...")
        
        # Initialize core components
        self.storage = StorageManager()
        self.counter = CounterManager(self.storage)
        self.streak = StreakManager(self.storage)
        self.session = SessionManager(self.storage, self.counter)
        
        # Initialize speech recognition
        if use_mock_speech:
            logger.info("Using mock speech recognition engine")
            self.speech_engine = MockSpeechRecognitionEngine(
                confidence_threshold=0.7,
                preferred_language='en-IN'
            )
        else:
            logger.info("Using real speech recognition engine")
            self.speech_engine = SpeechRecognitionEngine(
                confidence_threshold=0.7,
                preferred_language='en-IN'
            )
        
        # Initialize chant validator
        self.validator = ChantValidator(
            similarity_threshold=0.7,
            confidence_threshold=0.6,
            enable_fuzzy_matching=True
        )
        
        # Initialize handwriting engine
        self.handwriting = HandwritingEngine(canvas_width=800, canvas_height=400)
        
        # Initialize audio engine
        self.audio = MeditationAudioEngine()
        
        # Start event bus
        event_bus.start()
        logger.info("Event bus started")
        
        # Setup speech callbacks
        self.speech_engine.on_result = self._on_speech_result
        self.speech_engine.on_error = self._on_speech_error
        
        # Subscribe to events
        self._setup_event_subscriptions()
        
        logger.info("Application initialized successfully")
    
    def _setup_event_subscriptions(self):
        """Setup event subscriptions for application logic"""
        from core.event_bus import ChantEvent, Event
        import time
        
        event_bus.subscribe(ChantEvent.CHANT_VALIDATED, self._on_chant_validated)
        event_bus.subscribe(ChantEvent.REP_COMPLETED, self._on_rep_completed)
        event_bus.subscribe(ChantEvent.MALA_COMPLETED, self._on_mala_completed)
        event_bus.subscribe(ChantEvent.STREAK_UPDATED, self._on_streak_updated)
        event_bus.subscribe(ChantEvent.DAILY_GOAL_COMPLETED, self._on_daily_goal_completed)
    
    def _on_speech_result(self, result):
        """Handle speech recognition result"""
        logger.info(f"Speech recognized: '{result.text}' (confidence: {result.confidence:.2f})")
        
        # Get current mantra from settings
        settings = self.storage.get_user_settings()
        current_mantra = settings.get('preferred_mantra', 'Radha')
        
        # Set expected mantra
        self.validator.set_expected_mantra(current_mantra)
        
        # Validate chant
        validation = self.validator.validate(result.text, result.confidence)
        
        if validation.is_valid:
            from core.event_bus import ChantEvent, Event
            import time
            
            event_bus.publish(Event(
                event_type=ChantEvent.CHANT_VALIDATED,
                timestamp=time.time(),
                data={
                    'recognized_text': result.text,
                    'matched_text': validation.matched_text,
                    'confidence': validation.confidence,
                    'mantra': current_mantra
                },
                source='speech_recognition'
            ))
        else:
            logger.info(f"Chant rejected: {validation.reason}")
    
    def _on_speech_error(self, error: str):
        """Handle speech recognition error"""
        logger.error(f"Speech recognition error: {error}")
    
    def _on_chant_validated(self, event):
        """Handle chant validated event"""
        logger.info(f"Chant validated: {event.data['matched_text']}")
    
    def _on_rep_completed(self, event):
        """Handle rep completed event"""
        logger.info(f"Rep completed: {event.data['session_reps']}")
    
    def _on_mala_completed(self, event):
        """Handle mala completed event"""
        logger.info(f"Mala completed: {event.data['mala_number']}")
        self.audio.play_bell()
    
    def _on_streak_updated(self, event):
        """Handle streak updated event"""
        logger.info(f"Streak updated: {event.data['current_streak']} days")
    
    def _on_daily_goal_completed(self, event):
        """Handle daily goal completed event"""
        logger.info(f"Daily goal completed: {event.data['daily_count']}")
    
    def start_session(self, mantra: str = "Radha", 
                     visualization_mode: VisualizationMode = VisualizationMode.SINGLE):
        """Start a chanting session"""
        logger.info(f"Starting session with mantra: {mantra}")
        
        # Start session manager
        self.session.start_session(mantra, visualization_mode.value)
        
        # Start speech recognition
        self.speech_engine.start_listening()
        
        # Start background audio
        self.audio.start_background_audio()
        
        logger.info("Session started")
    
    def stop_session(self):
        """Stop the current session"""
        logger.info("Stopping session...")
        
        # Stop speech recognition
        self.speech_engine.stop_listening()
        
        # Stop background audio
        self.audio.stop_background_audio()
        
        # Stop session manager
        summary = self.session.stop_session()
        
        logger.info(f"Session stopped. Summary: {summary}")
        return summary
    
    def shutdown(self):
        """Shutdown the application"""
        logger.info("Shutting down application...")
        
        # Stop any active session
        if self.session.is_active():
            self.stop_session()
        
        # Stop event bus
        event_bus.stop()
        
        logger.info("Application shutdown complete")


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Radha Chanting and Meditation Counter')
    parser.add_argument('--mock', action='store_true', help='Use mock speech recognition')
    parser.add_argument('--ui', choices=['gradio', 'none'], default='gradio', help='UI to launch')
    
    args = parser.parse_args()
    
    # Initialize application
    app = RadhaChantingApp(use_mock_speech=args.mock)
    
    try:
        if args.ui == 'gradio':
            # Launch Gradio UI
            ui = ChantingAppUIV2(use_mock_speech=args.mock)
            ui.launch(share=True)
        else:
            # Run in headless mode (for testing)
            logger.info("Running in headless mode")
            app.start_session()
            
            # Keep running
            import time
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                logger.info("Interrupted by user")
    
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
    finally:
        app.shutdown()


if __name__ == "__main__":
    main()
