"""SQLite frame logger for CAN messages."""

import sqlite3
from typing import List, Dict, Optional
from datetime import datetime
import os


class CANFrameLogger:
    """Logger for CAN frames to SQLite database."""
    
    def __init__(self, db_path: str = "can_messages.db"):
        """
        Initialize CAN frame logger.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.conn = None
        self._init_database()
    
    def _init_database(self):
        """Initialize database schema."""
        try:
            self.conn = sqlite3.connect(self.db_path)
            cursor = self.conn.cursor()
            
            # Create frames table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS can_frames (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL NOT NULL,
                    can_id INTEGER NOT NULL,
                    dlc INTEGER NOT NULL,
                    data TEXT NOT NULL,
                    sender_id INTEGER,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create index on can_id for faster queries
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_can_id ON can_frames(can_id)
            """)
            
            # Create index on timestamp
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_timestamp ON can_frames(timestamp)
            """)
            
            self.conn.commit()
            print(f"[Logger] Initialized database at {self.db_path}")
        
        except sqlite3.Error as e:
            print(f"[Logger] Database error: {e}")
    
    def log_frame(self, can_id: int, dlc: int, data: str, sender_id: Optional[int] = None, timestamp: Optional[float] = None):
        """
        Log a CAN frame.
        
        Args:
            can_id: CAN message ID
            dlc: Data length code
            data: Frame data as hex string
            sender_id: ID of sending node
            timestamp: Message timestamp
        """
        try:
            cursor = self.conn.cursor()
            
            if timestamp is None:
                timestamp = datetime.now().timestamp()
            
            cursor.execute("""
                INSERT INTO can_frames (timestamp, can_id, dlc, data, sender_id)
                VALUES (?, ?, ?, ?, ?)
            """, (timestamp, can_id, dlc, data, sender_id))
            
            self.conn.commit()
        
        except sqlite3.Error as e:
            print(f"[Logger] Error logging frame: {e}")
    
    def get_frames_by_id(self, can_id: int, limit: int = 100) -> List[Dict]:
        """
        Get frames by CAN ID.
        
        Args:
            can_id: CAN message ID to filter by
            limit: Maximum number of frames to return
            
        Returns:
            List of frame records
        """
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT id, timestamp, can_id, dlc, data, sender_id
                FROM can_frames
                WHERE can_id = ?
                ORDER BY timestamp DESC
                LIMIT ?
            """, (can_id, limit))
            
            columns = [description[0] for description in cursor.description]
            results = []
            for row in cursor.fetchall():
                results.append(dict(zip(columns, row)))
            
            return results
        
        except sqlite3.Error as e:
            print(f"[Logger] Error retrieving frames: {e}")
            return []
    
    def get_all_frames(self, limit: int = 1000) -> List[Dict]:
        """Get all logged frames."""
        try:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT id, timestamp, can_id, dlc, data, sender_id
                FROM can_frames
                ORDER BY timestamp DESC
                LIMIT ?
            """, (limit,))
            
            columns = [description[0] for description in cursor.description]
            results = []
            for row in cursor.fetchall():
                results.append(dict(zip(columns, row)))
            
            return results
        
        except sqlite3.Error as e:
            print(f"[Logger] Error retrieving all frames: {e}")
            return []
    
    def get_statistics(self) -> Dict:
        """Get logging statistics."""
        try:
            cursor = self.conn.cursor()
            
            cursor.execute("SELECT COUNT(*) FROM can_frames")
            total_frames = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(DISTINCT can_id) FROM can_frames")
            unique_ids = cursor.fetchone()[0]
            
            return {
                "total_frames": total_frames,
                "unique_message_ids": unique_ids,
                "database_path": self.db_path
            }
        
        except sqlite3.Error as e:
            print(f"[Logger] Error getting statistics: {e}")
            return {}
    
    def clear_logs(self):
        """Clear all logged frames."""
        try:
            cursor = self.conn.cursor()
            cursor.execute("DELETE FROM can_frames")
            self.conn.commit()
            print("[Logger] Logs cleared")
        
        except sqlite3.Error as e:
            print(f"[Logger] Error clearing logs: {e}")
    
    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()
            print("[Logger] Database connection closed")
    
    def __del__(self):
        """Cleanup on deletion."""
        self.close()
