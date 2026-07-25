"""
Gradio Interface for Colab Compatibility
Provides web UI for the voice chanting application.
"""

import gradio as gr
import threading
from typing import Optional, Dict
import time
import logging

from core.event_bus import event_bus, ChantEvent, Event
from core.storage import StorageManager
from core.speech_recognition_engine import SpeechRecognitionEngine, MockSpeechRecognitionEngine
from core.chant_validator import ChantValidator
from core.counter_manager import CounterManager
from core.streak_manager import StreakManager
from core.session_manager import SessionManager
from animation.handwriting_engine import HandwritingEngine, VisualizationMode
from audio.meditation_audio_engine import MeditationAudioEngine, Raag, Taal, Laya

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ChantingAppUI:
    """
    Gradio-based UI for the voice chanting application.
    Designed for Colab compatibility with microphone support.
    """
    
    def __init__(self, use_mock_speech: bool = False):
        """
        Initialize the UI.
        
        Args:
            use_mock_speech: Use mock speech recognition (for testing without microphone)
        """
        # Initialize core components
        self.storage = StorageManager()
        self.counter = CounterManager(self.storage)
        self.streak = StreakManager(self.storage)
        self.session = SessionManager(self.storage, self.counter)
        
        # Initialize speech recognition
        if use_mock_speech:
            self.speech_engine = MockSpeechRecognitionEngine(
                confidence_threshold=0.7,
                preferred_language='en-IN'
            )
        else:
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
        
        # Subscribe to events for UI updates
        event_bus.subscribe(ChantEvent.CHANT_VALIDATED, self._on_chant_validated)
        event_bus.subscribe(ChantEvent.REP_COMPLETED, self._on_rep_completed)
        event_bus.subscribe(ChantEvent.MALA_COMPLETED, self._on_mala_completed)
        event_bus.subscribe(ChantEvent.STREAK_UPDATED, self._on_streak_updated)
        event_bus.subscribe(ChantEvent.DAILY_GOAL_COMPLETED, self._on_daily_goal_completed)
        
        # UI state
        self.is_listening = False
        self.current_mantra = "Radha"
        self.visualization_mode = VisualizationMode.SINGLE
        self.language = "english"
        self.last_status = "Ready to chant"
        self.last_chant = ""
        
        # Setup speech callbacks
        self.speech_engine.on_result = self._on_speech_result
        self.speech_engine.on_error = self._on_speech_error
    
    def _on_speech_result(self, result):
        """Handle speech recognition result"""
        logger.info(f"[CHANT_DETECTED] Text: '{result.text}', Confidence: {result.confidence:.2f}")
        
        # Set expected mantra
        self.validator.set_expected_mantra(self.current_mantra)
        
        # Validate chant
        validation = self.validator.validate(result.text, result.confidence)
        
        if validation.is_valid:
            logger.info(f"[CHANT_VALIDATED] Matched: '{validation.matched_text}', Reason: {validation.reason}")
            # Publish chant validated event
            event_bus.publish(Event(
                event_type=ChantEvent.CHANT_VALIDATED,
                timestamp=time.time(),
                data={
                    'recognized_text': result.text,
                    'matched_text': validation.matched_text,
                    'confidence': validation.confidence,
                    'mantra': self.current_mantra
                },
                source='speech_recognition'
            ))
        else:
            logger.info(f"[CHANT_REJECTED] Reason: {validation.reason}")
            event_bus.publish(Event(
                event_type=ChantEvent.CHANT_REJECTED,
                timestamp=time.time(),
                data={
                    'reason': validation.reason
                },
                source='speech_recognition'
            ))
    
    def _on_speech_error(self, error: str):
        """Handle speech recognition error"""
        logger.error(f"Speech recognition error: {error}")
        self.last_status = f"Error: {error}"
    
    def _on_chant_validated(self, event: Event):
        """Handle chant validated event"""
        import time
        start_time = time.time()
        
        self.last_chant = event.data['matched_text']
        self.last_status = f"✓ '{self.last_chant}' detected"
        
        logger.info(f"[ANIMATION_STARTED] Text: '{self.last_chant}', Mode: {self.visualization_mode.value}")
        
        # Trigger handwriting animation
        svg = self.handwriting.generate_handwriting_svg(
            self.last_chant,
            self.visualization_mode,
            self.language
        )
        
        elapsed = time.time() - start_time
        logger.info(f"[ANIMATION_COMPLETE] Time: {elapsed:.3f}s")
        
        event_bus.publish(Event(
            event_type=ChantEvent.HANDWRITING_ANIMATION_STARTED,
            timestamp=time.time(),
            data={'svg': svg},
            source='ui'
        ))
    
    def _on_rep_completed(self, event: Event):
        """Handle rep completed event"""
        logger.info(f"[COUNTER_UPDATED] Session reps: {event.data['session_reps']}, Daily: {event.data['daily_count']}")
        self.last_status = f"✍️ Rep: {event.data['session_reps']}"
    
    def _on_mala_completed(self, event: Event):
        """Handle mala completed event"""
        self.last_status = f"📿 Mala {event.data['mala_number']} Complete!"
        self.audio.play_bell()
    
    def _on_streak_updated(self, event: Event):
        """Handle streak updated event"""
        if event.data['is_new_best']:
            self.last_status = f"🔥 New best streak: {event.data['best_streak']} days!"
    
    def _on_daily_goal_completed(self, event: Event):
        """Handle daily goal completed event"""
        self.last_status = f"🔥 Daily goal completed: {event.data['daily_count']}/{event.data['daily_goal']}"
    
    def start_chanting(self, mantra: str, language: str, visualization: str):
        """Start chanting session"""
        self.current_mantra = mantra
        self.language = language
        self.visualization_mode = VisualizationMode(visualization)
        
        # Start session
        self.session.start_session(mantra, visualization)
        
        # Start speech recognition
        self.speech_engine.set_language('en-IN' if language == 'english' else 'hi-IN')
        self.speech_engine.start_listening()
        
        # Start background audio
        self.audio.start_background_audio()
        
        self.is_listening = True
        self.last_status = "🎙 Listening..."
        
        return self._get_ui_state()
    
    def stop_chanting(self):
        """Stop chanting session"""
        if self.is_listening:
            self.speech_engine.stop_listening()
            self.audio.stop_background_audio()
            self.session.stop_session()
            self.is_listening = False
            self.last_status = "Session stopped"
        
        return self._get_ui_state()
    
    def add_mock_chant(self, text: str):
        """Add mock chant for testing"""
        if isinstance(self.speech_engine, MockSpeechRecognitionEngine):
            self.speech_engine.add_mock_input(text, confidence=0.9)
        return "Mock chant added"
    
    def _get_ui_state(self) -> Dict:
        """Get current UI state"""
        counter_state = self.counter.get_state()
        streak_state = self.streak.get_state()
        session_stats = self.session.get_session_stats()
        
        return {
            "status": self.last_status,
            "last_chant": self.last_chant,
            "session_reps": session_stats['chant_count'],
            "daily_count": counter_state.daily_count,
            "daily_goal": counter_state.daily_goal,
            "mala_progress": counter_state.mala_progress,
            "total_malas": counter_state.total_malas,
            "lifetime_chants": counter_state.lifetime_chants,
            "current_streak": streak_state.current_streak,
            "best_streak": streak_state.best_streak,
            "duration": session_stats['duration'],
            "is_listening": self.is_listening
        }
    
    def update_ui(self):
        """Update UI state (called periodically) - made non-blocking"""
        try:
            return self._get_ui_state()
        except Exception as e:
            logger.error(f"[ERROR] update_ui failed: {e}")
            # Return last known state on error
            return {
                "status": self.last_status,
                "last_chant": self.last_chant,
                "session_reps": 0,
                "daily_count": 0,
                "daily_goal": 108,
                "mala_progress": 0,
                "total_malas": 0,
                "lifetime_chants": 0,
                "current_streak": 0,
                "best_streak": 0,
                "duration": "00:00",
                "is_listening": self.is_listening
            }
    
    def generate_handwriting(self, text: str, mode: str, language: str):
        """Generate handwriting SVG for display as HTML"""
        import time
        start_time = time.time()
        
        visualization_mode = VisualizationMode(mode)
        svg = self.handwriting.generate_handwriting_svg(text, visualization_mode, language)
        
        elapsed = time.time() - start_time
        logger.info(f"[ANIMATION_COMPLETE] Text: '{text}', Mode: {mode}, Time: {elapsed:.3f}s")
        
        # Return as HTML for inline rendering
        return f'<div style="display: flex; justify-content: center; align-items: center; min-height: 400px;">{svg}</div>'
    
    def create_interface(self):
        """Create Gradio interface"""
        with gr.Blocks(title="Radha Chanting and Meditation Counter") as interface:
            gr.Markdown("# 🔥 Radha Chanting and Meditation Counter")
            
            with gr.Row():
                with gr.Column():
                    gr.Markdown("## Settings")
                    
                    mantra_input = gr.Dropdown(
                        choices=["Radha", "Krishna", "Ram", "Shiv", "Om", "Hare Krishna", "Hare Rama"],
                        value="Radha",
                        label="Mantra"
                    )
                    
                    language_input = gr.Radio(
                        choices=["english", "hindi"],
                        value="english",
                        label="Language"
                    )
                    
                    visualization_input = gr.Radio(
                        choices=["single", "flow", "mandala"],
                        value="single",
                        label="Visualization Mode"
                    )
                    
                    start_btn = gr.Button("Start Chanting", variant="primary")
                    stop_btn = gr.Button("Stop Chanting", variant="stop")
                    
                    # Mock input for testing
                    mock_input = gr.Textbox(label="Mock Chant (for testing)")
                    mock_btn = gr.Button("Add Mock Chant")
                
                with gr.Column():
                    gr.Markdown("## Live Status")
                    
                    status_output = gr.Textbox(label="Status", interactive=False)
                    last_chant_output = gr.Textbox(label="Last Chant", interactive=False)
                    
                    with gr.Row():
                        session_reps = gr.Number(label="Session", interactive=False)
                        daily_count = gr.Number(label="Daily", interactive=False)
                        daily_goal = gr.Number(label="Daily Goal", interactive=False)
                    
                    with gr.Row():
                        mala_progress = gr.Number(label="Mala Progress", interactive=False)
                        total_malas = gr.Number(label="Total Malas", interactive=False)
                        lifetime_chants = gr.Number(label="Lifetime", interactive=False)
                    
                    with gr.Row():
                        current_streak = gr.Number(label="Current Streak 🔥", interactive=False)
                        best_streak = gr.Number(label="Best Streak", interactive=False)
                        duration = gr.Textbox(label="Duration", interactive=False)
                
                with gr.Column():
                    gr.Markdown("## Handwriting Animation")
                    
                    handwriting_text = gr.Textbox(label="Text to Animate", value="Radha")
                    handwriting_mode = gr.Radio(
                        choices=["single", "flow", "mandala"],
                        value="single",
                        label="Mode"
                    )
                    handwriting_lang = gr.Radio(
                        choices=["english", "hindi"],
                        value="english",
                        label="Language"
                    )
                    generate_btn = gr.Button("Generate Animation")
                    handwriting_output = gr.HTML(label="Handwriting Animation")
            
            # Event handlers
            start_btn.click(
                fn=self.start_chanting,
                inputs=[mantra_input, language_input, visualization_input],
                outputs=[status_output, last_chant_output, session_reps, daily_count, 
                        daily_goal, mala_progress, total_malas, lifetime_chants,
                        current_streak, best_streak, duration]
            )
            
            stop_btn.click(
                fn=self.stop_chanting,
                outputs=[status_output, last_chant_output, session_reps, daily_count,
                        daily_goal, mala_progress, total_malas, lifetime_chants,
                        current_streak, best_streak, duration]
            )
            
            mock_btn.click(
                fn=self.add_mock_chant,
                inputs=[mock_input],
                outputs=[status_output]
            )
            
            generate_btn.click(
                fn=self.generate_handwriting,
                inputs=[handwriting_text, handwriting_mode, handwriting_lang],
                outputs=[handwriting_output]
            )
        
        return interface
    
    def launch(self, share: bool = False):
        """Launch the Gradio interface"""
        interface = self.create_interface()
        interface.launch(share=share)


def main():
    """Main entry point"""
    import sys
    
    # Check if mock mode is requested
    use_mock = '--mock' in sys.argv
    
    app = ChantingAppUI(use_mock_speech=use_mock)
    
    if use_mock:
        logger.info("Running in mock mode (no microphone required)")
    
    app.launch(share=True)


if __name__ == "__main__":
    main()
