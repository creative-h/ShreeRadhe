"""
Gradio Interface V2 - Simplified and Redesigned
Three logical areas: Canvas, Progress, Settings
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
from backend.mantra_path_library import mantra_path_library
from backend.devanagari_shaper import devanagari_shaper

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ChantingAppUIV2:
    """
    Redesigned Gradio UI with three logical areas.
    """
    
    def __init__(self, use_mock_speech: bool = False):
        """Initialize the UI"""
        self.storage = StorageManager()
        self.counter = CounterManager(self.storage)
        self.streak = StreakManager(self.storage)
        self.session = SessionManager(self.storage, self.counter)
        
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
        
        self.validator = ChantValidator(
            similarity_threshold=0.7,
            confidence_threshold=0.6,
            enable_fuzzy_matching=True
        )
        
        self.handwriting = HandwritingEngine(canvas_width=800, canvas_height=400)
        self.audio = MeditationAudioEngine()
        
        event_bus.start()
        
        # Subscribe to events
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
        self.last_status = "Idle"
        self.last_chant = ""
        self.current_svg = ""
        
        # Setup speech callbacks
        self.speech_engine.on_result = self._on_speech_result
        self.speech_engine.on_error = self._on_speech_error
    
    def _on_speech_result(self, result):
        """Handle speech recognition result"""
        logger.info(f"[CHANT_DETECTED] Text: '{result.text}', Confidence: {result.confidence:.2f}")
        
        self.validator.set_expected_mantra(self.current_mantra)
        validation = self.validator.validate(result.text, result.confidence)
        
        if validation.is_valid:
            logger.info(f"[CHANT_VALIDATED] Matched: '{validation.matched_text}'")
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
    
    def _on_speech_error(self, error: str):
        """Handle speech recognition error"""
        logger.error(f"[ERROR] Speech recognition: {error}")
    
    def _on_chant_validated(self, event: Event):
        """Handle chant validated event - trigger trail animation"""
        import time
        start_time = time.time()
        
        self.last_chant = event.data['matched_text']
        self.last_status = f"✓ '{self.last_chant}' detected"
        
        logger.info(f"[ANIMATION_STARTED] Text: '{self.last_chant}', Mode: {self.visualization_mode.value}")
        
        # Check if custom paths exist for trail animation
        if mantra_path_library.has_paths(self.last_chant, self.language):
            paths = mantra_path_library.get_paths(self.last_chant, self.language)
            path_json = mantra_path_library.to_json(self.last_chant, self.language)
            logger.info(f"[TRAIL_ANIMATION] Using custom paths for '{self.last_chant}'")
            # For now, use SVG as placeholder - trail animation will be integrated with JavaScript
            svg = self.handwriting.generate_handwriting_svg(
                self.last_chant,
                self.visualization_mode,
                self.language
            )
            self.current_svg = f'<div style="display: flex; justify-content: center; align-items: center; min-height: 400px;">{svg}</div>'
        else:
            # Use fallback SVG generation
            svg = self.handwriting.generate_handwriting_svg(
                self.last_chant,
                self.visualization_mode,
                self.language
            )
            self.current_svg = f'<div style="display: flex; justify-content: center; align-items: center; min-height: 400px;">{svg}</div>'
        
        elapsed = time.time() - start_time
        logger.info(f"[ANIMATION_COMPLETE] Time: {elapsed:.3f}s")
        
        # Return to listening state
        self.last_status = "🎙 Listening for next chant..."
    
    def _on_rep_completed(self, event: Event):
        """Handle rep completed event"""
        logger.info(f"[COUNTER_UPDATED] Session: {event.data['session_reps']}, Daily: {event.data['daily_count']}")
    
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
        
        self.session.start_session(mantra, visualization)
        self.speech_engine.set_language('en-IN' if language == 'english' else 'hi-IN')
        self.speech_engine.start_listening()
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
    
    def test_trail_animation_english(self):
        """Test trail animation with English text"""
        logger.info("[TEST] Starting English trail animation test: Radha")
        
        # Check if custom paths exist
        if mantra_path_library.has_paths('Radha', 'english'):
            paths = mantra_path_library.get_paths('Radha', 'english')
            path_json = mantra_path_library.to_json('Radha', 'english')
            return {
                "status": "Using custom stroke paths for 'Radha'",
                "svg_animation": f'<div style="padding: 20px; text-align: center;"><h3>Custom paths loaded</h3><pre>{path_json[:200]}...</pre></div>'
            }
        else:
            # Use fallback SVG generation
            svg = self.handwriting.generate_handwriting_svg('Radha', VisualizationMode.SINGLE, 'english')
            return {
                "status": "Using fallback SVG generation for 'Radha'",
                "svg_animation": f'<div style="display: flex; justify-content: center; align-items: center; min-height: 400px;">{svg}</div>'
            }
    
    def add_mock_chant(self, text: str):
        """Add mock chant for testing"""
        if isinstance(self.speech_engine, MockSpeechRecognitionEngine):
            self.speech_engine.add_mock_input(text, confidence=0.9)
            return f"Mock chant '{text}' added"
        return "Mock mode not enabled"
    
    def test_trail_animation_hindi(self):
        """Test trail animation with Hindi text"""
        logger.info("[TEST] Starting Hindi trail animation test: राधा")
        
        # Shape the Devanagari text
        shaped_glyphs = devanagari_shaper.shape_text('राधा', font_size=48)
        logger.info(f"[TEST] Shaped {len(shaped_glyphs)} glyphs")
        
        # Check if custom paths exist
        if mantra_path_library.has_paths('राधा', 'hindi'):
            paths = mantra_path_library.get_paths('राधा', 'hindi')
            path_json = mantra_path_library.to_json('राधा', 'hindi')
            return {
                "status": f"Using custom stroke paths for 'राधा' ({len(shaped_glyphs)} glyphs shaped)",
                "svg_animation": f'<div style="padding: 20px; text-align: center;"><h3>Custom paths loaded</h3><pre>{path_json[:200]}...</pre></div>'
            }
        else:
            # Use fallback SVG generation
            svg = self.handwriting.generate_handwriting_svg('राधा', VisualizationMode.SINGLE, 'hindi')
            return {
                "status": f"Using fallback SVG generation for 'राधा' ({len(shaped_glyphs)} glyphs shaped)",
                "svg_animation": f'<div style="display: flex; justify-content: center; align-items: center; min-height: 400px;">{svg}</div>'
            }
    
    def update_debug_info(self, show_debug: bool):
        """Update debug information display"""
        if not show_debug:
            return {
                "debug_canvas_info": "",
                "debug_path_info": "",
                "debug_performance": ""
            }
        
        canvas_info = f"Canvas: 800x400\nDPR: N/A (server-side)"
        path_info = f"Path points: {len(self.current_svg) if self.current_svg else 0}\nMode: {self.visualization_mode.value}"
        perf_info = f"Animation: {'Running' if self.is_listening else 'Idle'}\nStatus: {self.last_status}"
        
        return {
            "debug_canvas_info": canvas_info,
            "debug_path_info": path_info,
            "debug_performance": perf_info
        }
    
    def _get_ui_state(self) -> Dict:
        counter_state = self.counter.get_state()
        streak_state = self.streak.get_state()
        session_stats = self.session.get_session_stats()
        
        return {
            "status": self.last_status,
            "svg_animation": self.current_svg,
            "session_reps": session_stats['chant_count'],
            "daily_count": counter_state.daily_count,
            "daily_goal": counter_state.daily_goal,
            "mala_progress": counter_state.mala_progress,
            "total_malas": counter_state.total_malas,
            "lifetime_chants": counter_state.lifetime_chants,
            "current_streak": streak_state.current_streak,
            "best_streak": streak_state.best_streak,
            "duration": session_stats['duration']
        }
    
    def create_interface(self):
        """Create redesigned Gradio interface"""
        with gr.Blocks(title="Radha Chanting and Meditation Counter", theme=gr.themes.Soft()) as interface:
            gr.Markdown("# 🔥 Radha Chanting and Meditation Counter")
            
            # AREA 1: Meditation Canvas (largest, most important)
            with gr.Row():
                with gr.Column(scale=2):
                    gr.Markdown("## 🧘 Meditation Canvas")
                    
                    canvas_output = gr.HTML(
                        value='<div style="display: flex; justify-content: center; align-items: center; min-height: 400px; background: #F8F9FA; border-radius: 8px;"><p style="color: #6c757d;">Start chanting to see animation</p></div>',
                        label="Handwriting Animation"
                    )
                    
                    status_display = gr.Textbox(
                        value="Idle",
                        label="Status",
                        interactive=False,
                        scale=1
                    )
                
                # AREA 2: Meditation Progress
                with gr.Column(scale=1):
                    gr.Markdown("## 📊 Meditation Progress")
                    
                    with gr.Row():
                        session_reps = gr.Number(label="Session Reps", interactive=False)
                        daily_count = gr.Number(label="Today", interactive=False)
                    
                    with gr.Row():
                        mala_progress = gr.Number(label="Mala Progress", interactive=False)
                        total_malas = gr.Number(label="Total Malas", interactive=False)
                    
                    with gr.Row():
                        lifetime_chants = gr.Number(label="Lifetime Chants", interactive=False)
                        current_streak = gr.Number(label="Streak 🔥", interactive=False)
                    
                    daily_goal = gr.Number(label="Daily Goal", interactive=False)
                    best_streak = gr.Number(label="Best Streak", interactive=False)
                    duration = gr.Textbox(label="Duration", interactive=False)
            
            # Global Settings (single location)
            with gr.Row():
                with gr.Column():
                    gr.Markdown("## ⚙️ Settings")
                    
                    with gr.Row():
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
                    
                    with gr.Row():
                        start_btn = gr.Button("Start Chanting", variant="primary", scale=2)
                        stop_btn = gr.Button("Stop Chanting", variant="stop", scale=1)
            
            # Trail Effect Settings
            with gr.Accordion("✨ Trail Animation Settings", open=False):
                gr.Markdown("### Trail Effect")
                trail_effect = gr.Radio(
                    choices=["off", "ink", "glow", "sparkle", "meditation"],
                    value="meditation",
                    label="Trail Effect"
                )
                
                with gr.Row():
                    trail_length = gr.Slider(minimum=5, maximum=100, value=30, label="Trail Length")
                    trail_intensity = gr.Slider(minimum=0, maximum=100, value=70, label="Trail Intensity")
                
                with gr.Row():
                    glow_amount = gr.Slider(minimum=0, maximum=50, value=20, label="Glow Amount")
                    writing_speed = gr.Slider(minimum=0.5, maximum=3.0, value=1.0, label="Writing Speed")
                
                gr.Markdown("### Pen Tip Style")
                pen_tip_style = gr.Radio(
                    choices=["none", "inkDot", "softGlow", "lightParticle", "lotusSpark", "goldenSpark"],
                    value="softGlow",
                    label="Pen Tip Style"
                )
                
                gr.Markdown("### Test Animation")
                with gr.Row():
                    test_english_btn = gr.Button("Test English: Radha", variant="secondary")
                    test_hindi_btn = gr.Button("Test Hindi: राधा", variant="secondary")
                
                test_status = gr.Textbox(label="Test Status", interactive=False)
            with gr.Accordion("🎵 Musical Settings", open=False):
                with gr.Row():
                    raag_input = gr.Dropdown(
                        choices=["Yaman", "Bharavi", "Bhairav", "Darbari", "Bimpalasi", "Khamaj", "Desh", "Pilu"],
                        value="Yaman",
                        label="Raag"
                    )
                    
                    taal_input = gr.Dropdown(
                        choices=["Teen Taal", "Ek Taal", "Jhap Taal", "Rupak", "Dadra", "Keherwa"],
                        value="Teen Taal",
                        label="Taal"
                    )
                    
                    laya_input = gr.Radio(
                        choices=["Vilambit", "Madhya", "Drut"],
                        value="Vilambit",
                        label="Laya"
                    )
                
                with gr.Row():
                    bpm_input = gr.Number(value=50, label="BPM", minimum=30, maximum=180)
                    sur_input = gr.Textbox(value="C#", label="Sur / Sa")
                
                with gr.Row():
                    tanpura_volume = gr.Slider(minimum=0, maximum=1, value=0.5, label="Tanpura Volume")
                    lehra_volume = gr.Slider(minimum=0, maximum=1, value=0.4, label="Lehra Volume")
                    tabla_volume = gr.Slider(minimum=0, maximum=1, value=0.3, label="Tabla Volume")
                    master_volume = gr.Slider(minimum=0, maximum=1, value=0.7, label="Master Volume")
            
            # Developer Mode (collapsible)
            with gr.Accordion("🔧 Developer Mode", open=False):
                gr.Markdown("### Testing Controls")
                mock_input = gr.Textbox(label="Mock Chant (for testing)")
                mock_btn = gr.Button("Add Mock Chant")
                mock_status = gr.Textbox(label="Mock Status", interactive=False)
                
                gr.Markdown("### Debug Information")
                debug_info = gr.Textbox(
                    value="Structured logging enabled. Check console for detailed logs.",
                    label="Debug Log",
                    interactive=False,
                    lines=5
                )
                
                with gr.Row():
                    show_debug_checkbox = gr.Checkbox(label="Show Debug Panel", value=False)
                    debug_canvas_info = gr.Textbox(label="Canvas Info", interactive=False, lines=3)
                    debug_path_info = gr.Textbox(label="Path Info", interactive=False, lines=3)
                    debug_performance = gr.Textbox(label="Performance (FPS)", interactive=False)
            
            # Event handlers
            start_btn.click(
                fn=self.start_chanting,
                inputs=[mantra_input, language_input, visualization_input],
                outputs=[status_display, canvas_output, session_reps, daily_count,
                        mala_progress, total_malas, lifetime_chants, current_streak,
                        daily_goal, best_streak, duration]
            )
            
            stop_btn.click(
                fn=self.stop_chanting,
                outputs=[status_display, canvas_output, session_reps, daily_count,
                        mala_progress, total_malas, lifetime_chants, current_streak,
                        daily_goal, best_streak, duration]
            )
            
            test_english_btn.click(
                fn=self.test_trail_animation_english,
                outputs=[status_display, canvas_output]
            )
            
            test_hindi_btn.click(
                fn=self.test_trail_animation_hindi,
                outputs=[status_display, canvas_output]
            )
            
            mock_btn.click(
                fn=self.add_mock_chant,
                inputs=[mock_input],
                outputs=[mock_status]
            )
            
            show_debug_checkbox.change(
                fn=self.update_debug_info,
                inputs=[show_debug_checkbox],
                outputs=[debug_canvas_info, debug_path_info, debug_performance]
            )
        
        return interface
    
    def launch(self, share: bool = False):
        """Launch the Gradio interface"""
        interface = self.create_interface()
        interface.launch(share=share)


def main():
    """Main entry point"""
    import sys
    use_mock = '--mock' in sys.argv
    
    app = ChantingAppUIV2(use_mock_speech=use_mock)
    
    if use_mock:
        logger.info("Running in mock mode (no microphone required)")
    
    app.launch(share=True)


if __name__ == "__main__":
    main()
