"""
Speech Recognition Engine with English and Hindi Support
Handles microphone input and speech-to-text conversion.
"""

import speech_recognition as sr
import threading
import queue
import time
from typing import Optional, Callable, Dict
from dataclasses import dataclass
from enum import Enum
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RecognitionState(Enum):
    """States of the speech recognition engine"""
    IDLE = "idle"
    LISTENING = "listening"
    PROCESSING = "processing"
    ERROR = "error"


@dataclass
class RecognitionResult:
    """Result of speech recognition"""
    text: str
    confidence: float
    is_final: bool
    language: str
    timestamp: float


class SpeechRecognitionEngine:
    """
    Speech recognition engine supporting English and Hindi.
    Uses Web Speech API concepts adapted for Python with SpeechRecognition library.
    """
    
    def __init__(self, 
                 confidence_threshold: float = 0.7,
                 debounce_period: float = 1.0,
                 preferred_language: str = 'en-IN'):
        """
        Initialize speech recognition engine.
        
        Args:
            confidence_threshold: Minimum confidence to accept recognition (0.0-1.0)
            debounce_period: Minimum time between recognitions in seconds
            preferred_language: Language code'en-IN' for English, 'hi-IN' for Hindi
        """
        self.recognizer = sr.Recognizer()
        self.confidence_threshold = confidence_threshold
        self.debounce_period = debounce_period
        self.preferred_language = preferred_language
        
        self.state = RecognitionState.IDLE
        self._listening_thread = None
        self._stop_event = threading.Event()
        self._result_queue = queue.Queue()
        self._last_recognition_time = 0
        self._last_recognized_text = ""
        
        # Configure recognizer
        self.recognizer.energy_threshold = 300
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.pause_threshold = 0.8
        self.recognizer.phrase_threshold = 0.3
        self.recognizer.non_speaking_duration = 0.5
        
        # Callback for results
        self.on_result: Optional[Callable[[RecognitionResult], None]] = None
        self.on_error: Optional[Callable[[str], None]] = None
    
    def set_language(self, language: str):
        """Set preferred language for recognition"""
        self.preferred_language = language
        logger.info(f"Language set to: {language}")
    
    def set_confidence_threshold(self, threshold: float):
        """Set confidence threshold for recognition"""
        self.confidence_threshold = max(0.0, min(1.0, threshold))
        logger.info(f"Confidence threshold set to: {self.confidence_threshold}")
    
    def start_listening(self):
        """Start continuous speech recognition in background thread"""
        if self.state == RecognitionState.LISTENING:
            logger.warning("Already listening")
            return
        
        self._stop_event.clear()
        self.state = RecognitionState.LISTENING
        self._listening_thread = threading.Thread(target=self._listen_loop, daemon=True)
        self._listening_thread.start()
        logger.info("Started listening")
    
    def stop_listening(self):
        """Stop speech recognition"""
        if self.state != RecognitionState.LISTENING:
            return
        
        self._stop_event.set()
        self.state = RecognitionState.IDLE
        
        if self._listening_thread:
            self._listening_thread.join(timeout=2.0)
        
        logger.info("Stopped listening")
    
    def _listen_loop(self):
        """Main listening loop running in background thread"""
        microphone = None
        
        try:
            microphone = sr.Microphone()
            
            with microphone as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=1)
                logger.info("Calibrated microphone for ambient noise")
            
            while not self._stop_event.is_set():
                try:
                    with microphone as source:
                        audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=3)
                    
                    self.state = RecognitionState.PROCESSING
                    self._process_audio(audio)
                    
                except sr.WaitTimeoutError:
                    # No speech detected, continue listening
                    continue
                except sr.UnknownValueError:
                    # Speech not understood, continue listening
                    continue
                except Exception as e:
                    logger.error(f"Error in listen loop: {e}")
                    if self.on_error:
                        self.on_error(str(e))
                    time.sleep(0.5)
                
                self.state = RecognitionState.LISTENING
                
        except Exception as e:
            logger.error(f"Fatal error in listen loop: {e}")
            self.state = RecognitionState.ERROR
            if self.on_error:
                self.on_error(str(e))
        finally:
            if microphone:
                microphone.close()
    
    def _process_audio(self, audio):
        """Process audio and perform speech recognition"""
        current_time = time.time()
        logger.info(f"[AUDIO_RECEIVED] Audio length: {len(audio.frame_data)} bytes")
        
        # Debounce check
        if current_time - self._last_recognition_time < self.debounce_period:
            return
        
        logger.info("[TRANSCRIPTION_STARTED] Starting speech recognition")
        transcription_start = time.time()
        
        try:
            # Try Google Speech Recognition (supports multiple languages)
            text = self.recognizer.recognize_google(
                audio, 
                language=self.preferred_language,
                show_all=False
            )
            
            # Google doesn't provide confidence in basic API, use heuristic
            confidence = self._estimate_confidence(text, audio)
            
            transcription_time = time.time() - transcription_start
            logger.info(f"[TRANSCRIPTION_COMPLETE] Text: '{text}', Confidence: {confidence:.2f}, Time: {transcription_time:.3f}s")
            
            result = RecognitionResult(
                text=text.lower().strip(),
                confidence=confidence,
                is_final=True,
                language=self.preferred_language,
                timestamp=current_time
            )
            
            # Duplicate detection
            if text.lower().strip() != self._last_recognized_text:
                self._last_recognized_text = text.lower().strip()
                self._last_recognition_time = current_time
                
                if confidence >= self.confidence_threshold:
                    self._result_queue.put(result)
                    
                    if self.on_result:
                        self.on_result(result)
            
        except sr.RequestError as e:
            logger.error(f"Speech recognition service unavailable: {e}")
            if self.on_error:
                self.on_error("Speech recognition service unavailable")
        except sr.UnknownValueError:
            # Could not understand audio
            pass
        except Exception as e:
            logger.error(f"Error processing audio: {e}")
    
    def _estimate_confidence(self, text: str, audio) -> float:
        """
        Estimate confidence of recognition (heuristic).
        Google Speech Recognition API doesn't provide confidence scores in free tier.
        """
        # Heuristic based on text characteristics
        if not text or len(text) < 2:
            return 0.3
        
        # Check for common filler words
        filler_words = ['um', 'uh', 'ah', 'like', 'you know']
        if any(filler in text.lower() for filler in filler_words):
            return 0.4
        
        # Check text length (very short or very long might be less reliable)
        if len(text) > 50:
            return 0.5
        
        # Base confidence for recognized text
        base_confidence = 0.7
        
        # Adjust based on audio duration (longer audio = more data)
        try:
            audio_duration = len(audio.frame_data) / audio.sample_rate / audio.sample_width
            if audio_duration < 0.5:
                base_confidence -= 0.1
            elif audio_duration > 2.0:
                base_confidence += 0.1
        except:
            pass
        
        return min(0.95, max(0.3, base_confidence))
    
    def get_result(self, timeout: float = None) -> Optional[RecognitionResult]:
        """Get recognition result from queue (blocking or non-blocking)"""
        try:
            return self._result_queue.get(timeout=timeout)
        except queue.Empty:
            return None
    
    def get_state(self) -> RecognitionState:
        """Get current recognition state"""
        return self.state
    
    def is_listening(self) -> bool:
        """Check if currently listening"""
        return self.state == RecognitionState.LISTENING


class MockSpeechRecognitionEngine(SpeechRecognitionEngine):
    """
    Mock speech recognition engine for testing without microphone.
    Simulates recognition based on keyboard input or predefined phrases.
    """
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._mock_input_queue = queue.Queue()
        self._mock_thread = None
    
    def add_mock_input(self, text: str, confidence: float = 0.9):
        """Add mock input for testing"""
        self._mock_input_queue.put((text, confidence))
    
    def start_listening(self):
        """Start mock listening (processes mock input queue)"""
        if self.state == RecognitionState.LISTENING:
            return
        
        self._stop_event.clear()
        self.state = RecognitionState.LISTENING
        self._mock_thread = threading.Thread(target=self._mock_listen_loop, daemon=True)
        self._mock_thread.start()
        logger.info("Started mock listening")
    
    def _mock_listen_loop(self):
        """Mock listening loop that processes predefined inputs"""
        while not self._stop_event.is_set():
            try:
                text, confidence = self._mock_input_queue.get(timeout=0.5)
                
                current_time = time.time()
                if current_time - self._last_recognition_time < self.debounce_period:
                    continue
                
                result = RecognitionResult(
                    text=text.lower().strip(),
                    confidence=confidence,
                    is_final=True,
                    language=self.preferred_language,
                    timestamp=current_time
                )
                
                if text.lower().strip() != self._last_recognized_text:
                    self._last_recognized_text = text.lower().strip()
                    self._last_recognition_time = current_time
                    
                    if confidence >= self.confidence_threshold:
                        if self.on_result:
                            self.on_result(result)
                
            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"Error in mock listen loop: {e}")
