"""
Meditation Audio Engine with Raag/Taal/Lehra Support
Generates high-quality meditation sounds using synthesis and sample-based approaches.
"""

import numpy as np
import threading
import queue
from typing import Dict, Optional, List
from dataclasses import dataclass
from enum import Enum
import logging

try:
    import sounddevice as sd
    import soundfile as sf
    AUDIO_AVAILABLE = True
except ImportError:
    AUDIO_AVAILABLE = False
    logging.warning("sounddevice/soundfile not available. Audio features disabled.")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class Raag(Enum):
    """Indian classical music Raags"""
    YAMAN = "Yaman"
    BHARAVI = "Bharavi"
    BHAIRAV = "Bhairav"
    DARBARI = "Darbari"
    BIMPALASI = "Bimpalasi"
    KHAMAJ = "Khamaj"
    DESH = "Desh"
    PILU = "Pilu"


class Taal(Enum):
    """Indian classical Taals (rhythmic cycles)"""
    TEEN_TAAL = "Teen Taal"  # 16 beats
    EK_TAAL = "Ek Taal"  # 12 beats
    JHAP_TAAL = "Jhap Taal"  # 10 beats
    RUPAK = "Rupak"  # 7 beats
    DADRA = "Dadra"  # 6 beats
    KEHERWA = "Keherwa"  # 8 beats


class Laya(Enum):
    """Tempo/Laya classifications"""
    VILAMBIT = "Vilambit"  # Slow
    MADHYA = "Madhya"  # Medium
    DRUT = "Drut"  # Fast


@dataclass
class AudioConfig:
    """Audio configuration"""
    sample_rate: int = 44100
    channels: int = 1
    master_volume: float = 0.7
    tanpura_volume: float = 0.5
    lehra_volume: float = 0.4
    tabla_volume: float = 0.3
    bell_volume: float = 0.5


@dataclass
class RaagConfig:
    """Raag configuration"""
    raag: Raag = Raag.YAMAN
    taal: Taal = Taal.TEEN_TAAL
    laya: Laya = Laya.VILAMBIT
    bpm: int = 50
    sur: str = "C#"  # Base note/Sa


class MeditationAudioEngine:
    """
    Audio engine for meditation sounds.
    Generates tanpura drone, lehra patterns, tabla rhythms, and bell sounds.
    Uses synthesis for cross-platform compatibility without external samples.
    """
    
    # Raag scale patterns (simplified)
    RAAG_SCALES = {
        Raag.YAMAN: [0, 2, 4, 5, 7, 9, 11, 12],  # Major scale
        Raag.BHARAVI: [0, 1, 3, 6, 7, 8, 10, 12],  # Bhairavi
        Raag.BHAIRAV: [0, 1, 4, 5, 7, 8, 11, 12],  # Bhairav
        Raag.DARBARI: [0, 1, 3, 6, 7, 10, 11, 12],  # Darbari
        Raag.BIMPALASI: [0, 2, 4, 6, 7, 9, 11, 12],  # Bimpalasi
        Raag.KHAMAJ: [0, 2, 4, 5, 7, 9, 10, 12],  # Khamaj
        Raag.DESH: [0, 2, 4, 5, 7, 9, 11, 12],  # Desh
        Raag.PILU: [0, 2, 3, 5, 7, 8, 10, 12],  # Pilu
    }
    
    # Taal beat patterns (simplified)
    TAAL_PATTERNS = {
        Taal.TEEN_TAAL: [1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0],  # 16 beats
        Taal.EK_TAAL: [1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0],  # 12 beats
        Taal.JHAP_TAAL: [1, 0, 1, 0, 0, 1, 0, 0, 1, 0],  # 10 beats
        Taal.RUPAK: [1, 0, 0, 1, 0, 0, 1],  # 7 beats
        Taal.DADRA: [1, 0, 0, 1, 0, 0],  # 6 beats
        Taal.KEHERWA: [1, 0, 1, 0, 1, 0, 1, 0],  # 8 beats
    }
    
    def __init__(self, config: AudioConfig = None):
        """
        Initialize audio engine.
        
        Args:
            config: AudioConfig instance
        """
        if not AUDIO_AVAILABLE:
            logger.warning("Audio engine initialized without audio libraries")
        
        self.config = config or AudioConfig()
        self.raag_config = RaagConfig()
        
        self._is_playing = False
        self._is_paused = False
        self._audio_thread = None
        self._stop_event = threading.Event()
        self._audio_queue = queue.Queue()
        
        # Audio buffers
        self._tanpura_buffer = None
        self._lehra_buffer = None
        self._tabla_buffer = None
        
        # Base frequency (Sa)
        self._base_freq = self._note_to_frequency(self.raag_config.sur)
    
    def _note_to_frequency(self, note: str) -> float:
        """Convert note name to frequency in Hz"""
        # Simplified note to frequency conversion
        note_map = {
            'C': 261.63, 'C#': 277.18, 'D': 293.66, 'D#': 311.13,
            'E': 329.63, 'F': 349.23, 'F#': 369.99, 'G': 392.00,
            'G#': 415.30, 'A': 440.00, 'A#': 466.16, 'B': 493.88
        }
        
        # Parse note (e.g., "C#", "Kali 1")
        if 'Kali' in note:
            # Handle Indian notation
            return 277.18  # Default to C#
        
        return note_map.get(note, 261.63)
    
    def set_raag_config(self, config: RaagConfig):
        """Set Raag configuration"""
        self.raag_config = config
        self._base_freq = self._note_to_frequency(config.sur)
        logger.info(f"Raag config set: {config.raag.value}, {config.taal.value}, BPM: {config.bpm}")
    
    def set_audio_config(self, config: AudioConfig):
        """Set audio configuration"""
        self.config = config
    
    def generate_tanpura_drone(self, duration: float = 10.0) -> np.ndarray:
        """
        Generate tanpura drone sound.
        Tanpura provides the drone background with rich harmonics.
        """
        t = np.linspace(0, duration, int(self.config.sample_rate * duration))
        
        # Tanpura has 4 strings typically tuned to Pa, Sa, Sa, Sa (octave lower)
        frequencies = [
            self._base_freq * 1.5,  # Pa
            self._base_freq,  # Sa
            self._base_freq,  # Sa
            self._base_freq * 0.5  # Sa (octave lower)
        ]
        
        audio = np.zeros_like(t)
        
        for i, freq in enumerate(frequencies):
            # Generate rich harmonic content
            for harmonic in [1, 2, 3, 4, 5]:
                amplitude = 0.3 / harmonic
                phase = np.random.uniform(0, 2 * np.pi)
                audio += amplitude * np.sin(2 * np.pi * freq * harmonic * t + phase)
        
        # Add subtle amplitude modulation for natural sound
        modulation = 1 + 0.1 * np.sin(2 * np.pi * 0.5 * t)
        audio *= modulation
        
        # Apply envelope (ADSR-like)
        envelope = np.ones_like(t)
        attack = int(0.1 * self.config.sample_rate)
        envelope[:attack] = np.linspace(0, 1, attack)
        
        audio *= envelope
        
        # Normalize
        audio = audio / np.max(np.abs(audio)) * self.config.tanpura_volume
        
        return audio
    
    def generate_lehra_pattern(self, duration: float = 10.0) -> np.ndarray:
        """
        Generate lehra melodic pattern based on Raag.
        Lehra is a repeating melodic phrase that accompanies tabla.
        """
        t = np.linspace(0, duration, int(self.config.sample_rate * duration))
        
        # Get scale for current Raag
        scale = self.RAAG_SCALES.get(self.raag_config.raag, self.RAAG_SCALES[Raag.YAMAN])
        
        # Generate simple melodic pattern
        audio = np.zeros_like(t)
        
        # BPM to seconds per beat
        beat_duration = 60.0 / self.raag_config.bpm
        
        # Generate pattern based on Taal
        taal_pattern = self.TAAL_PATTERNS.get(self.raag_config.taal, self.TAAL_PATTERNS[Taal.TEEN_TAAL])
        
        current_time = 0
        pattern_index = 0
        
        while current_time < duration:
            if taal_pattern[pattern_index % len(taal_pattern)] == 1:
                # Play note on beat
                note_index = pattern_index % len(scale)
                semitones = scale[note_index]
                freq = self._base_freq * (2 ** (semitones / 12))
                
                # Generate note with envelope
                note_duration = beat_duration * 0.8
                note_samples = int(note_duration * self.config.sample_rate)
                note_t = np.linspace(0, note_duration, note_samples)
                
                # Simple sine wave with harmonics
                note_audio = 0.5 * np.sin(2 * np.pi * freq * note_t)
                note_audio += 0.2 * np.sin(2 * np.pi * freq * 2 * note_t)
                
                # Envelope
                envelope = np.exp(-3 * note_t / note_duration)
                note_audio *= envelope
                
                # Add to audio at correct position
                start_sample = int(current_time * self.config.sample_rate)
                end_sample = min(start_sample + note_samples, len(audio))
                
                if end_sample > start_sample:
                    audio[start_sample:end_sample] += note_audio[:end_sample-start_sample]
            
            current_time += beat_duration
            pattern_index += 1
        
        # Normalize
        audio = audio / np.max(np.abs(audio)) * self.config.lehra_volume
        
        return audio
    
    def generate_tabla_rhythm(self, duration: float = 10.0) -> np.ndarray:
        """
        Generate tabla rhythm pattern.
        Simplified synthesis of tabla sounds.
        """
        t = np.linspace(0, duration, int(self.config.sample_rate * duration))
        audio = np.zeros_like(t)
        
        # BPM to seconds per beat
        beat_duration = 60.0 / self.raag_config.bpm
        
        # Get Taal pattern
        taal_pattern = self.TAAL_PATTERNS.get(self.raag_config.taal, self.TAAL_PATTERNS[Taal.TEEN_TAAL])
        
        current_time = 0
        pattern_index = 0
        
        while current_time < duration:
            if taal_pattern[pattern_index % len(taal_pattern)] == 1:
                # Generate tabla sound on beat
                sample_start = int(current_time * self.config.sample_rate)
                
                # Baya (bass drum) on first beat of cycle
                if pattern_index % len(taal_pattern) == 0:
                    # Low frequency boom
                    freq = 80
                    duration_samples = int(0.3 * self.config.sample_rate)
                    note_t = np.linspace(0, 0.3, duration_samples)
                    
                    baya = 0.8 * np.sin(2 * np.pi * freq * note_t)
                    baya *= np.exp(-5 * note_t / 0.3)  # Quick decay
                    
                    end_sample = min(sample_start + duration_samples, len(audio))
                    if end_sample > sample_start:
                        audio[sample_start:end_sample] += baya[:end_sample-sample_start]
                else:
                    # Daya (treble drum) on other beats
                    freq = 200 + np.random.randint(-20, 20)
                    duration_samples = int(0.15 * self.config.sample_rate)
                    note_t = np.linspace(0, 0.15, duration_samples)
                    
                    daya = 0.5 * np.sin(2 * np.pi * freq * note_t)
                    daya += 0.3 * np.sin(2 * np.pi * freq * 2 * note_t)  # Harmonics
                    daya *= np.exp(-8 * note_t / 0.15)
                    
                    end_sample = min(sample_start + duration_samples, len(audio))
                    if end_sample > sample_start:
                        audio[sample_start:end_sample] += daya[:end_sample-sample_start]
            
            current_time += beat_duration
            pattern_index += 1
        
        # Normalize
        audio = audio / np.max(np.abs(audio)) * self.config.tabla_volume
        
        return audio
    
    def generate_bell_sound(self, duration: float = 2.0) -> np.ndarray:
        """Generate meditation bell sound"""
        t = np.linspace(0, duration, int(self.config.sample_rate * duration))
        
        # Bell has multiple inharmonic partials
        frequencies = [523.25, 659.25, 783.99, 1046.50]  # C5, E5, G5, C6
        amplitudes = [0.5, 0.3, 0.2, 0.1]
        
        audio = np.zeros_like(t)
        
        for freq, amp in zip(frequencies, amplitudes):
            audio += amp * np.sin(2 * np.pi * freq * t)
        
        # Long exponential decay
        audio *= np.exp(-2 * t / duration)
        
        # Normalize
        audio = audio / np.max(np.abs(audio)) * self.config.bell_volume
        
        return audio
    
    def play_bell(self):
        """Play a single bell sound (for mala completion)"""
        if not AUDIO_AVAILABLE:
            return
        
        bell_audio = self.generate_bell_sound(2.0)
        
        try:
            sd.play(bell_audio, self.config.sample_rate)
            sd.wait()
        except Exception as e:
            logger.error(f"Error playing bell: {e}")
    
    def start_background_audio(self):
        """Start continuous background audio (tanpura + lehra + tabla)"""
        if not AUDIO_AVAILABLE:
            logger.warning("Audio not available")
            return
        
        if self._is_playing:
            logger.warning("Audio already playing")
            return
        
        self._is_playing = True
        self._is_paused = False
        self._stop_event.clear()
        
        # Generate audio buffers
        self._tanpura_buffer = self.generate_tanpura_drone(30.0)
        self._lehra_buffer = self.generate_lehra_pattern(30.0)
        self._tabla_buffer = self.generate_tabla_rhythm(30.0)
        
        # Start audio thread
        self._audio_thread = threading.Thread(target=self._audio_loop, daemon=True)
        self._audio_thread.start()
        
        logger.info("Background audio started")
    
    def stop_background_audio(self):
        """Stop background audio"""
        self._is_playing = False
        self._stop_event.set()
        
        if self._audio_thread:
            self._audio_thread.join(timeout=2.0)
        
        try:
            sd.stop()
        except:
            pass
        
        logger.info("Background audio stopped")
    
    def pause_background_audio(self):
        """Pause background audio"""
        if self._is_playing:
            self._is_paused = True
            try:
                sd.stop()
            except:
                pass
            logger.info("Background audio paused")
    
    def resume_background_audio(self):
        """Resume background audio"""
        if self._is_playing and self._is_paused:
            self._is_paused = False
            logger.info("Background audio resumed")
    
    def _audio_loop(self):
        """Main audio playback loop"""
        buffer_size = len(self._tanpura_buffer)
        position = 0
        
        while self._is_playing and not self._stop_event.is_set():
            if self._is_paused:
                threading.Event().wait(0.1)
                continue
            
            # Mix audio streams
            mixed_audio = np.zeros(buffer_size)
            
            # Add tanpura (looping)
            tanpura_pos = position % buffer_size
            mixed_audio += self._tanpura_buffer
            
            # Add lehra (looping)
            lehra_pos = position % buffer_size
            mixed_audio += self._lehra_buffer
            
            # Add tabla (looping)
            tabla_pos = position % buffer_size
            mixed_audio += self._tabla_buffer
            
            # Apply master volume
            mixed_audio *= self.config.master_volume
            
            # Normalize to prevent clipping
            mixed_audio = mixed_audio / np.max(np.abs(mixed_audio)) * 0.9
            
            # Play audio
            try:
                sd.play(mixed_audio, self.config.sample_rate)
                sd.wait()
            except Exception as e:
                logger.error(f"Audio playback error: {e}")
                break
            
            position += buffer_size
            
            if self._stop_event.is_set():
                break
    
    def is_playing(self) -> bool:
        """Check if audio is playing"""
        return self._is_playing
    
    def is_paused(self) -> bool:
        """Check if audio is paused"""
        return self._is_paused
