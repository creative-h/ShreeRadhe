"""
Session Manager for Meditation Sessions
Handles session lifecycle, timing, and summary generation.
"""

from typing import Dict, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta
from threading import Lock, Thread
import time
import logging

from .event_bus import event_bus, ChantEvent, Event
from .storage import StorageManager
from .counter_manager import CounterManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class SessionState:
    """Current session state"""
    is_active: bool = False
    is_paused: bool = False
    start_time: Optional[datetime] = None
    pause_time: Optional[datetime] = None
    total_duration: float = 0.0  # in seconds
    chant_count: int = 0
    mantra: str = "Radha"
    visualization_mode: str = "single"


@dataclass
class SessionSummary:
    """Summary of a completed session"""
    chant_count: int
    malas_completed: int
    mala_progress: int
    duration_seconds: int
    duration_minutes: float
    mantra: str
    visualization_mode: str
    timestamp: datetime
    artwork_path: Optional[str] = None


class SessionManager:
    """
    Manages meditation session lifecycle.
    Handles timing, state management, and session summaries.
    """
    
    def __init__(self, storage_manager: StorageManager, counter_manager: CounterManager):
        """
        Initialize session manager.
        
        Args:
            storage_manager: StorageManager instance
            counter_manager: CounterManager instance
        """
        self.storage = storage_manager
        self.counter = counter_manager
        
        self._lock = Lock()
        self.state = SessionState()
        
        # Timer thread
        self._timer_thread = None
        self._stop_timer = False
        
        # Subscribe to events
        event_bus.subscribe(ChantEvent.REP_COMPLETED, self._on_rep_completed)
        event_bus.subscribe(ChantEvent.MALA_COMPLETED, self._on_mala_completed)
    
    def start_session(self, mantra: str = "Radha", visualization_mode: str = "single"):
        """
        Start a new meditation session.
        
        Args:
            mantra: Mantra to chant
            visualization_mode: Visualization mode for handwriting
        """
        with self._lock:
            if self.state.is_active:
                logger.warning("Session already active")
                return
            
            self.state.is_active = True
            self.state.is_paused = False
            self.state.start_time = datetime.now()
            self.state.chant_count = 0
            self.state.mantra = mantra
            self.state.visualization_mode = visualization_mode
            self.state.total_duration = 0.0
            
            # Start timer thread
            self._stop_timer = False
            self._timer_thread = Thread(target=self._timer_loop, daemon=True)
            self._timer_thread.start()
            
            # Publish session started event
            event_bus.publish(Event(
                event_type=ChantEvent.SESSION_STARTED,
                timestamp=datetime.now(),
                data={
                    'mantra': mantra,
                    'visualization_mode': visualization_mode
                },
                source='session_manager'
            ))
            
            logger.info(f"Session started with mantra: {mantra}")
    
    def pause_session(self):
        """Pause the current session"""
        with self._lock:
            if not self.state.is_active or self.state.is_paused:
                logger.warning("Cannot pause - session not active or already paused")
                return
            
            self.state.is_paused = True
            self.state.pause_time = datetime.now()
            
            event_bus.publish(Event(
                event_type=ChantEvent.SESSION_PAUSED,
                timestamp=datetime.now(),
                data={},
                source='session_manager'
            ))
            
            logger.info("Session paused")
    
    def resume_session(self):
        """Resume a paused session"""
        with self._lock:
            if not self.state.is_active or not self.state.is_paused:
                logger.warning("Cannot resume - session not active or not paused")
                return
            
            # Add paused duration to total
            if self.state.pause_time:
                pause_duration = (datetime.now() - self.state.pause_time).total_seconds()
                self.state.total_duration += pause_duration
            
            self.state.is_paused = False
            self.state.pause_time = None
            
            logger.info("Session resumed")
    
    def stop_session(self, artwork_path: Optional[str] = None) -> SessionSummary:
        """
        Stop the current session and generate summary.
        
        Args:
            artwork_path: Path to saved artwork (optional)
        
        Returns:
            SessionSummary with session details
        """
        with self._lock:
            if not self.state.is_active:
                logger.warning("No active session to stop")
                return SessionSummary(
                    chant_count=0,
                    malas_completed=0,
                    mala_progress=0,
                    duration_seconds=0,
                    duration_minutes=0.0,
                    mantra="",
                    visualization_mode="",
                    timestamp=datetime.now()
                )
            
            # Stop timer
            self._stop_timer = True
            if self._timer_thread:
                self._timer_thread.join(timeout=1.0)
            
            # Calculate final duration
            if self.state.is_paused and self.state.pause_time:
                pause_duration = (datetime.now() - self.state.pause_time).total_seconds()
                self.state.total_duration += pause_duration
            else:
                session_duration = (datetime.now() - self.state.start_time).total_seconds()
                self.state.total_duration += session_duration
            
            # Get final counter state
            counter_state = self.counter.get_state()
            
            # Create summary
            summary = SessionSummary(
                chant_count=self.state.chant_count,
                malas_completed=counter_state.total_malas,
                mala_progress=counter_state.mala_progress,
                duration_seconds=int(self.state.total_duration),
                duration_minutes=round(self.state.total_duration / 60, 2),
                mantra=self.state.mantra,
                visualization_mode=self.state.visualization_mode,
                timestamp=datetime.now(),
                artwork_path=artwork_path
            )
            
            # Save to storage
            self._save_session_to_storage(summary)
            
            # Reset state
            self.state = SessionState()
            
            # Publish session stopped event
            event_bus.publish(Event(
                event_type=ChantEvent.SESSION_STOPPED,
                timestamp=datetime.now(),
                data={
                    'summary': summary
                },
                source='session_manager'
            ))
            
            logger.info(f"Session stopped. Duration: {summary.duration_minutes} minutes, Chants: {summary.chant_count}")
            
            return summary
    
    def _timer_loop(self):
        """Timer loop that tracks session duration"""
        while not self._stop_timer:
            time.sleep(1)
            if not self.state.is_paused and self.state.is_active:
                self.state.total_duration += 1
    
    def _on_rep_completed(self, event: Event):
        """Handle rep completed event"""
        with self._lock:
            if self.state.is_active and not self.state.is_paused:
                self.state.chant_count += 1
    
    def _on_mala_completed(self, event: Event):
        """Handle mala completed event"""
        logger.info(f"Mala completed during session: {event.data.get('mala_number')}")
    
    def _save_session_to_storage(self, summary: SessionSummary):
        """Save session summary to storage"""
        try:
            session_data = {
                'chant_count': summary.chant_count,
                'malas_completed': summary.malas_completed,
                'duration_seconds': summary.duration_seconds,
                'mantra': summary.mantra,
                'visualization_mode': summary.visualization_mode,
                'artwork_path': summary.artwork_path
            }
            self.storage.save_session(session_data)
        except Exception as e:
            logger.error(f"Error saving session to storage: {e}")
    
    def get_state(self) -> SessionState:
        """Get current session state"""
        with self._lock:
            return SessionState(
                is_active=self.state.is_active,
                is_paused=self.state.is_paused,
                start_time=self.state.start_time,
                pause_time=self.state.pause_time,
                total_duration=self.state.total_duration,
                chant_count=self.state.chant_count,
                mantra=self.state.mantra,
                visualization_mode=self.state.visualization_mode
            )
    
    def get_duration(self) -> float:
        """Get current session duration in seconds"""
        with self._lock:
            if not self.state.is_active:
                return 0.0
            
            if self.state.is_paused:
                return self.state.total_duration
            
            # Add current session duration
            current_duration = (datetime.now() - self.state.start_time).total_seconds()
            return self.state.total_duration + current_duration
    
    def get_duration_formatted(self) -> str:
        """Get duration formatted as MM:SS"""
        duration = self.get_duration()
        minutes = int(duration // 60)
        seconds = int(duration % 60)
        return f"{minutes:02d}:{seconds:02d}"
    
    def is_active(self) -> bool:
        """Check if session is active"""
        with self._lock:
            return self.state.is_active
    
    def is_paused(self) -> bool:
        """Check if session is paused"""
        with self._lock:
            return self.state.is_paused
    
    def get_session_stats(self) -> Dict:
        """Get current session statistics"""
        with self._lock:
            counter_state = self.counter.get_state()
            return {
                'is_active': self.state.is_active,
                'is_paused': self.state.is_paused,
                'duration': self.get_duration_formatted(),
                'duration_seconds': self.get_duration(),
                'chant_count': self.state.chant_count,
                'mantra': self.state.mantra,
                'visualization_mode': self.state.visualization_mode,
                'daily_count': counter_state.daily_count,
                'mala_progress': counter_state.mala_progress,
                'total_malas': counter_state.total_malas
            }
