"""
SQLite Storage Module for Persistent Data
Handles session data, streaks, counters, and user preferences.
"""

import sqlite3
from datetime import datetime, date
from typing import Optional, Dict, List
from contextlib import contextmanager
import json
import os


class StorageManager:
    """Manages SQLite database operations for the chanting app"""
    
    def __init__(self, db_path: str = None):
        if db_path is None:
            db_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'chanting_app.db')
        
        self.db_path = db_path
        self._ensure_database_exists()
    
    @contextmanager
    def _get_connection(self):
        """Context manager for database connections"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def _ensure_database_exists(self):
        """Create database and tables if they don't exist"""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # User settings table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_settings (
                    id INTEGER PRIMARY KEY,
                    daily_goal INTEGER DEFAULT 108,
                    preferred_mantra TEXT DEFAULT 'Radha',
                    preferred_language TEXT DEFAULT 'english',
                    visualization_mode TEXT DEFAULT 'single',
                    raag TEXT DEFAULT 'Yaman',
                    taal TEXT DEFAULT 'Teen Taal',
                    laya TEXT DEFAULT 'Vilambit',
                    bpm INTEGER DEFAULT 50,
                    sur TEXT DEFAULT 'C#',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Daily records table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS daily_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date DATE UNIQUE NOT NULL,
                    chant_count INTEGER DEFAULT 0,
                    malas_completed INTEGER DEFAULT 0,
                    session_duration_seconds INTEGER DEFAULT 0,
                    goal_completed BOOLEAN DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Streak tracking table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS streak_data (
                    id INTEGER PRIMARY KEY,
                    current_streak INTEGER DEFAULT 0,
                    best_streak INTEGER DEFAULT 0,
                    last_goal_completion_date DATE,
                    total_malas INTEGER DEFAULT 0,
                    lifetime_chants INTEGER DEFAULT 0,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Session history table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS session_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    chant_count INTEGER DEFAULT 0,
                    malas_completed INTEGER DEFAULT 0,
                    duration_seconds INTEGER DEFAULT 0,
                    mantra TEXT,
                    visualization_mode TEXT,
                    artwork_path TEXT
                )
            """)
            
            # Initialize streak data if not exists
            cursor.execute("SELECT COUNT(*) as count FROM streak_data")
            if cursor.fetchone()['count'] == 0:
                cursor.execute("""
                    INSERT INTO streak_data (current_streak, best_streak, total_malas, lifetime_chants)
                    VALUES (0, 0, 0, 0)
                """)
            
            # Initialize user settings if not exists
            cursor.execute("SELECT COUNT(*) as count FROM user_settings")
            if cursor.fetchone()['count'] == 0:
                cursor.execute("""
                    INSERT INTO user_settings (daily_goal, preferred_mantra, preferred_language)
                    VALUES (108, 'Radha', 'english')
                """)
    
    def get_user_settings(self) -> Dict:
        """Retrieve user settings"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM user_settings WHERE id = 1")
            row = cursor.fetchone()
            if row:
                return dict(row)
            return self._get_default_settings()
    
    def update_user_settings(self, settings: Dict):
        """Update user settings"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE user_settings 
                SET daily_goal = ?, preferred_mantra = ?, preferred_language = ?,
                    visualization_mode = ?, raag = ?, taal = ?, laya = ?, bpm = ?, sur = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = 1
            """, (
                settings.get('daily_goal', 108),
                settings.get('preferred_mantra', 'Radha'),
                settings.get('preferred_language', 'english'),
                settings.get('visualization_mode', 'single'),
                settings.get('raag', 'Yaman'),
                settings.get('taal', 'Teen Taal'),
                settings.get('laya', 'Vilambit'),
                settings.get('bpm', 50),
                settings.get('sur', 'C#')
            ))
    
    def get_daily_record(self, date: date = None) -> Optional[Dict]:
        """Get daily record for a specific date"""
        if date is None:
            date = datetime.now().date()
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM daily_records WHERE date = ?", (date,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def update_daily_record(self, chant_count: int, malas_completed: int, 
                           session_duration: int, date: date = None):
        """Update or create daily record"""
        if date is None:
            date = datetime.now().date()
        
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            existing = self.get_daily_record(date)
            if existing:
                cursor.execute("""
                    UPDATE daily_records 
                    SET chant_count = chant_count + ?,
                        malas_completed = malas_completed + ?,
                        session_duration_seconds = session_duration_seconds + ?,
                        goal_completed = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE date = ?
                """, (chant_count, malas_completed, session_duration, 
                      chant_count >= self.getUserDailyGoal(), date))
            else:
                cursor.execute("""
                    INSERT INTO daily_records 
                    (date, chant_count, malas_completed, session_duration_seconds, goal_completed)
                    VALUES (?, ?, ?, ?, ?)
                """, (date, chant_count, malas_completed, session_duration,
                      chant_count >= self.getUserDailyGoal()))
    
    def get_streak_data(self) -> Dict:
        """Get current streak data"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM streak_data WHERE id = 1")
            row = cursor.fetchone()
            return dict(row) if row else self._get_default_streak()
    
    def update_streak(self, current_streak: int, best_streak: int, 
                     total_malas: int, lifetime_chants: int):
        """Update streak data"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE streak_data 
                SET current_streak = ?, best_streak = ?, total_malas = ?,
                    lifetime_chants = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = 1
            """, (current_streak, best_streak, total_malas, lifetime_chants))
    
    def increment_lifetime_chants(self, count: int = 1):
        """Increment lifetime chant count"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE streak_data 
                SET lifetime_chants = lifetime_chants + ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = 1
            """, (count,))
    
    def increment_total_malas(self, count: int = 1):
        """Increment total mala count"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE streak_data 
                SET total_malas = total_malas + ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = 1
            """, (count,))
    
    def save_session(self, session_data: Dict) -> int:
        """Save session history"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO session_history 
                (session_date, chant_count, malas_completed, duration_seconds, 
                 mantra, visualization_mode, artwork_path)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                datetime.now(),
                session_data.get('chant_count', 0),
                session_data.get('malas_completed', 0),
                session_data.get('duration_seconds', 0),
                session_data.get('mantra', ''),
                session_data.get('visualization_mode', 'single'),
                session_data.get('artwork_path', None)
            ))
            return cursor.lastrowid
    
    def get_session_history(self, limit: int = 10) -> List[Dict]:
        """Get recent session history"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM session_history 
                ORDER BY session_date DESC 
                LIMIT ?
            """, (limit,))
            return [dict(row) for row in cursor.fetchall()]
    
    def getUserDailyGoal(self) -> int:
        """Get user's daily goal"""
        settings = self.get_user_settings()
        return settings.get('daily_goal', 108)
    
    def _get_default_settings(self) -> Dict:
        """Get default user settings"""
        return {
            'daily_goal': 108,
            'preferred_mantra': 'Radha',
            'preferred_language': 'english',
            'visualization_mode': 'single',
            'raag': 'Yaman',
            'taal': 'Teen Taal',
            'laya': 'Vilambit',
            'bpm': 50,
            'sur': 'C#'
        }
    
    def _get_default_streak(self) -> Dict:
        """Get default streak data"""
        return {
            'current_streak': 0,
            'best_streak': 0,
            'last_goal_completion_date': None,
            'total_malas': 0,
            'lifetime_chants': 0
        }
