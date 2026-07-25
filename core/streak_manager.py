"""
Streak Manager for Daily Goal Tracking
Manages daily streak logic and celebrates achievements.
"""

from typing import Dict, Optional
from dataclasses import dataclass
from datetime import datetime, date, timedelta
from threading import Lock
import logging

from .event_bus import event_bus, ChantEvent, Event
from .storage import StorageManager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class StreakState:
    """Current streak state"""
    current_streak: int = 0
    best_streak: int = 0
    last_goal_completion_date: Optional[date] = None
    total_malas: int = 0
    lifetime_chants: int = 0


class StreakManager:
    """
    Manages daily streak logic for consistent chanting.
    Streak increases only when daily goal is completed on consecutive days.
    """
    
    def __init__(self, storage_manager: StorageManager):
        """
        Initialize streak manager.
        
        Args:
            storage_manager: StorageManager instance for persistence
        """
        self.storage = storage_manager
        self._lock = Lock()
        
        # Load initial state
        self.state = self._load_initial_state()
        
        # Subscribe to events
        event_bus.subscribe(ChantEvent.DAILY_GOAL_COMPLETED, self._on_daily_goal_completed)
        event_bus.subscribe(ChantEvent.SESSION_STARTED, self._on_session_started)
    
    def _load_initial_state(self) -> StreakState:
        """Load initial streak state from storage"""
        try:
            streak_data = self.storage.get_streak_data()
            return StreakState(
                current_streak=streak_data.get('current_streak', 0),
                best_streak=streak_data.get('best_streak', 0),
                last_goal_completion_date=self._parse_date(streak_data.get('last_goal_completion_date')),
                total_malas=streak_data.get('total_malas', 0),
                lifetime_chants=streak_data.get('lifetime_chants', 0)
            )
        except Exception as e:
            logger.error(f"Error loading initial streak state: {e}")
            return StreakState()
    
    def _parse_date(self, date_str: Optional[str]) -> Optional[date]:
        """Parse date string to date object"""
        if not date_str:
            return None
        try:
            return datetime.strptime(date_str, '%Y-%m-%d').date()
        except:
            return None
    
    def _on_session_started(self, event: Event):
        """Handle session started - check if streak needs reset"""
        with self._lock:
            today = datetime.now().date()
            last_completion = self.state.last_goal_completion_date
            
            # If last completion was more than 1 day ago, reset streak
            if last_completion and (today - last_completion).days > 1:
                logger.info(f"Streak reset due to gap. Last completion: {last_completion}, Today: {today}")
                self.state.current_streak = 0
                self._persist_streak()
    
    def _on_daily_goal_completed(self, event: Event):
        """Handle daily goal completion event"""
        with self._lock:
            today = datetime.now().date()
            last_completion = self.state.last_goal_completion_date
            
            # Check if this is consecutive day
            if last_completion:
                days_since = (today - last_completion).days
                
                if days_since == 0:
                    # Already completed today, don't increment
                    logger.info("Daily goal already completed today")
                    return
                elif days_since == 1:
                    # Consecutive day, increment streak
                    self.state.current_streak += 1
                    logger.info(f"Consecutive day! Streak increased to {self.state.current_streak}")
                else:
                    # Gap in days, reset streak
                    self.state.current_streak = 1
                    logger.info(f"Gap detected ({days_since} days). Streak reset to 1")
            else:
                # First completion
                self.state.current_streak = 1
                logger.info("First daily goal completion! Streak started at 1")
            
            # Update best streak
            if self.state.current_streak > self.state.best_streak:
                self.state.best_streak = self.state.current_streak
                logger.info(f"New best streak: {self.state.best_streak} days!")
            
            # Update last completion date
            self.state.last_goal_completion_date = today
            
            # Persist to storage
            self._persist_streak()
            
            # Publish streak updated event
            event_bus.publish(Event(
                event_type=ChantEvent.STREAK_UPDATED,
                timestamp=datetime.now(),
                data={
                    'current_streak': self.state.current_streak,
                    'best_streak': self.state.best_streak,
                    'is_new_best': self.state.current_streak == self.state.best_streak
                },
                source='streak_manager'
            ))
    
    def _persist_streak(self):
        """Persist streak state to storage"""
        try:
            self.storage.update_streak(
                current_streak=self.state.current_streak,
                best_streak=self.state.best_streak,
                total_malas=self.state.total_malas,
                lifetime_chants=self.state.lifetime_chants
            )
        except Exception as e:
            logger.error(f"Error persisting streak: {e}")
    
    def get_state(self) -> StreakState:
        """Get current streak state"""
        with self._lock:
            return StreakState(
                current_streak=self.state.current_streak,
                best_streak=self.state.best_streak,
                last_goal_completion_date=self.state.last_goal_completion_date,
                total_malas=self.state.total_malas,
                lifetime_chants=self.state.lifetime_chants
            )
    
    def get_current_streak(self) -> int:
        """Get current streak in days"""
        with self._lock:
            return self.state.current_streak
    
    def get_best_streak(self) -> int:
        """Get best streak in days"""
        with self._lock:
            return self.state.best_streak
    
    def get_days_until_streak_break(self) -> int:
        """Get days until streak would break (0 if already broken)"""
        with self._lock:
            if not self.state.last_goal_completion_date:
                return 0
            
            today = datetime.now().date()
            days_since = (today - self.state.last_goal_completion_date).days
            
            if days_since >= 2:
                return 0  # Already broken
            elif days_since == 1:
                return 1  # Need to complete today
            else:
                return 2  # Can miss tomorrow and still have 1 day buffer
    
    def is_streak_active(self) -> bool:
        """Check if streak is currently active"""
        with self._lock:
            if not self.state.last_goal_completion_date:
                return False
            
            today = datetime.now().date()
            days_since = (today - self.state.last_goal_completion_date).days
            return days_since <= 1
    
    def get_streak_message(self) -> str:
        """Get formatted streak message for display"""
        with self._lock:
            if self.state.current_streak == 0:
                return "Start your streak today!"
            elif self.state.current_streak == 1:
                return f"🔥 1-Day Streak! Keep going!"
            else:
                return f"🔥 {self.state.current_streak}-Day Streak!"
    
    def reset_streak(self):
        """Reset current streak (for testing or manual reset)"""
        with self._lock:
            self.state.current_streak = 0
            self.state.last_goal_completion_date = None
            self._persist_streak()
            logger.info("Streak manually reset")
    
    def update_malas_and_chants(self, malas: int, chants: int):
        """Update total malas and lifetime chants (called by counter manager)"""
        with self._lock:
            self.state.total_malas = malas
            self.state.lifetime_chants = chants
