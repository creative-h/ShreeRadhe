"""
Event Bus System for Decoupled Architecture
Handles communication between speech recognition, animation, counters, and audio systems.
"""

from enum import Enum
from typing import Callable, Dict, List, Any
from dataclasses import dataclass
from datetime import datetime
import threading
import queue
import logging
import time

logger = logging.getLogger(__name__)


class ChantEvent(Enum):
    """Event types for the chanting system"""
    CHANT_DETECTED = "chant_detected"
    CHANT_VALIDATED = "chant_validated"
    CHANT_REJECTED = "chant_rejected"
    REP_COMPLETED = "rep_completed"
    MALA_COMPLETED = "mala_completed"
    DAILY_GOAL_COMPLETED = "daily_goal_completed"
    STREAK_UPDATED = "streak_updated"
    SESSION_STARTED = "session_started"
    SESSION_PAUSED = "session_paused"
    SESSION_STOPPED = "session_stopped"
    HANDWRITING_ANIMATION_STARTED = "handwriting_animation_started"
    HANDWRITING_ANIMATION_COMPLETED = "handwriting_animation_completed"
    AUDIO_STATE_CHANGED = "audio_state_changed"


@dataclass
class Event:
    """Event data structure"""
    event_type: ChantEvent
    timestamp: datetime
    data: Dict[str, Any]
    source: str = "system"


class EventBus:
    """
    Central event bus for decoupled communication between modules.
    Uses thread-safe queue for cross-thread communication.
    """
    
    def __init__(self):
        self._subscribers: Dict[ChantEvent, List[Callable]] = {}
        self._event_queue = queue.Queue()
        self._running = False
        self._worker_thread = None
        self._lock = threading.Lock()
    
    def subscribe(self, event_type: ChantEvent, callback: Callable[[Event], None]):
        """Subscribe to an event type"""
        with self._lock:
            if event_type not in self._subscribers:
                self._subscribers[event_type] = []
            self._subscribers[event_type].append(callback)
    
    def unsubscribe(self, event_type: ChantEvent, callback: Callable[[Event], None]):
        """Unsubscribe from an event type"""
        with self._lock:
            if event_type in self._subscribers:
                if callback in self._subscribers[event_type]:
                    self._subscribers[event_type].remove(callback)
    
    def publish(self, event: Event):
        """Publish an event to the bus"""
        logger.info(f"[EVENT_PUBLISHED] {event.event_type.value} from {event.source}")
        self._event_queue.put(event)
    
    def start(self):
        """Start the event processing worker thread"""
        if not self._running:
            self._running = True
            self._worker_thread = threading.Thread(target=self._process_events, daemon=True)
            self._worker_thread.start()
    
    def stop(self):
        """Stop the event processing worker thread"""
        self._running = False
        if self._worker_thread:
            self._worker_thread.join(timeout=2.0)
    
    def _process_events(self):
        """Process events from the queue in the worker thread"""
        while self._running:
            try:
                event = self._event_queue.get(timeout=0.1)
                self._dispatch_event(event)
                self._event_queue.task_done()
            except queue.Empty:
                continue
            except Exception as e:
                print(f"Error processing event: {e}")
    
    def _dispatch_event(self, event: Event):
        """Dispatch event to all subscribers"""
        with self._lock:
            subscribers = self._subscribers.get(event.event_type, [])
            for callback in subscribers:
                try:
                    callback(event)
                except Exception as e:
                    print(f"Error in event callback: {e}")


# Global event bus instance
event_bus = EventBus()
