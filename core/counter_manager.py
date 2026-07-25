"""
Counter Manager for Session, Daily, Mala, and Lifetime Counts
Manages all counting logic and integrates with event bus.
"""

from typing import Dict, Optional
from dataclasses import dataclass
from datetime import datetime, date
from threading import Lock
import logging

from .event_bus import event_bus, ChantEvent, Event
from .storage import StorageManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class CounterState:
    """Current state of all counters"""
    session_reps: int = 0
    daily_count: int = 0
    mala_progress: int = 0
    lifetime_chants: int = 0
    total_malas: int = 0
    daily_goal: int = 108


class CounterManager:
    """
    Manages all counting logic for the chanting application.
    Handles session reps, daily counts, mala progress, and lifetime totals.
    """
    
    MALA_COUNT = 108  # Traditional mala bead count
    
    def __init__(self, storage_manager: StorageManager):
        """
        Initialize counter manager.
        
        Args:
            storage_manager: StorageManager instance for persistence
        """
        self.storage = storage_manager
        self._lock = Lock()
        
        # Load initial state
        self.state = self._load_initial_state()
        
        # Subscribe to events
        event_bus.subscribe(ChantEvent.CHANT_VALIDATED, self._on_chant_validated)
        event_bus.subscribe(ChantEvent.SESSION_STARTED, self._on_session_started)
        event_bus.subscribe(ChantEvent.SESSION_STOPPED, self._on_session_stopped)
    
    def _load_initial_state(self) -> CounterState:
        """Load initial counter state from storage"""
        try:
            settings = self.storage.get_user_settings()
            daily_goal = settings.get('daily_goal', 108)
            
            daily_record = self.storage.get_daily_record()
            daily_count = daily_record['chant_count'] if daily_record else 0
            
            streak_data = self.storage.get_streak_data()
            lifetime_chants = streak_data.get('lifetime_chants', 0)
            total_malas = streak_data.get('total_malas', 0)
            
            return CounterState(
                session_reps=0,
                daily_count=daily_count,
                mala_progress=daily_count % self.MALA_COUNT,
                lifetime_chants=lifetime_chants,
                total_malas=total_malas,
                daily_goal=daily_goal
            )
        except Exception as e:
            logger.error(f"Error loading initial state: {e}")
            return CounterState()
    
    def _on_chant_validated(self, event: Event):
        """Handle validated chant event"""
        with self._lock:
            self._increment_counters()
            self._persist_state()
            
            # Publish rep completed event
            event_bus.publish(Event(
                event_type=ChantEvent.REP_COMPLETED,
                timestamp=datetime.now(),
                data={
                    'session_reps': self.state.session_reps,
                    'daily_count': self.state.daily_count,
                    'mala_progress': self.state.mala_progress,
                    'lifetime_chants': self.state.lifetime_chants
                },
                source='counter_manager'
            ))
            
            # Check for mala completion
            if self.state.mala_progress == self.MALA_COUNT:
                self._on_mala_completed()
            
            # Check for daily goal completion
            if self.state.daily_count == self.state.daily_goal:
                self._on_daily_goal_completed()
    
    def _on_session_started(self, event: Event):
        """Handle session started event"""
        with self._lock:
            self.state.session_reps = 0
            logger.info("Session started, reset session reps")
    
    def _on_session_stopped(self, event: Event):
        """Handle session stopped event"""
        with self._lock:
            # Persist final state
            self._persist_state()
            logger.info(f"Session stopped. Session reps: {self.state.session_reps}")
    
    def _increment_counters(self):
        """Increment all counters"""
        self.state.session_reps += 1
        self.state.daily_count += 1
        self.state.mala_progress = self.state.daily_count % self.MALA_COUNT
        self.state.lifetime_chants += 1
        
        logger.info(f"Counters incremented: Session={self.state.session_reps}, "
                   f"Daily={self.state.daily_count}, Mala={self.state.mala_progress}")
    
    def _on_mala_completed(self):
        """Handle mala completion"""
        with self._lock:
            self.state.total_malas += 1
            self.storage.increment_total_malas(1)
            
            event_bus.publish(Event(
                event_type=ChantEvent.MALA_COMPLETED,
                timestamp=datetime.now(),
                data={
                    'mala_number': self.state.total_malas,
                    'total_malas': self.state.total_malas
                },
                source='counter_manager'
            ))
            
            logger.info(f"Mala completed! Total malas: {self.state.total_malas}")
    
    def _on_daily_goal_completed(self):
        """Handle daily goal completion"""
        event_bus.publish(Event(
            event_type=ChantEvent.DAILY_GOAL_COMPLETED,
            timestamp=datetime.now(),
            data={
                'daily_count': self.state.daily_count,
                'daily_goal': self.state.daily_goal
            },
            source='counter_manager'
        ))
        
        logger.info(f"Daily goal completed! {self.state.daily_count}/{self.state.daily_goal}")
    
    def _persist_state(self):
        """Persist current state to storage"""
        try:
            # Update daily record
            self.storage.update_daily_record(
                chant_count=0,  # Only increment on actual chants
                malas_completed=0,
                session_duration=0
            )
            
            # Update lifetime chants
            self.storage.increment_lifetime_chants(0)  # Already incremented in _increment_counters
            
        except Exception as e:
            logger.error(f"Error persisting state: {e}")
    
    def get_state(self) -> CounterState:
        """Get current counter state"""
        with self._lock:
            return CounterState(
                session_reps=self.state.session_reps,
                daily_count=self.state.daily_count,
                mala_progress=self.state.mala_progress,
                lifetime_chants=self.state.lifetime_chants,
                total_malas=self.state.total_malas,
                daily_goal=self.state.daily_goal
            )
    
    def get_session_reps(self) -> int:
        """Get current session repetition count"""
        with self._lock:
            return self.state.session_reps
    
    def get_daily_count(self) -> int:
        """Get today's chant count"""
        with self._lock:
            return self.state.daily_count
    
    def get_mala_progress(self) -> int:
        """Get current mala progress (0-108)"""
        with self._lock:
            return self.state.mala_progress
    
    def get_lifetime_chants(self) -> int:
        """Get total lifetime chants"""
        with self._lock:
            return self.state.lifetime_chants
    
    def get_total_malas(self) -> int:
        """Get total completed malas"""
        with self._lock:
            return self.state.total_malas
    
    def get_daily_goal(self) -> int:
        """Get daily goal"""
        with self._lock:
            return self.state.daily_goal
    
    def set_daily_goal(self, goal: int):
        """Set daily goal"""
        with self._lock:
            self.state.daily_goal = max(1, goal)
            settings = self.storage.get_user_settings()
            settings['daily_goal'] = self.state.daily_goal
            self.storage.update_user_settings(settings)
            logger.info(f"Daily goal set to: {self.state.daily_goal}")
    
    def reset_session(self):
        """Reset session counters (not daily or lifetime)"""
        with self._lock:
            self.state.session_reps = 0
            logger.info("Session counters reset")
    
    def get_progress_percentage(self) -> float:
        """Get daily goal progress as percentage"""
        with self._lock:
            if self.state.daily_goal == 0:
                return 0.0
            return (self.state.daily_count / self.state.daily_goal) * 100
    
    def get_mala_percentage(self) -> float:
        """Get mala progress as percentage"""
        with self._lock:
            return (self.state.mala_progress / self.MALA_COUNT) * 100
