"""
状态持久化和回溯模块
使用 LangGraph Checkpointer 实现状态保存和恢复
"""
import os
import json
import logging
import sqlite3
from pathlib import Path
from typing import Optional, Any, Dict, List
from datetime import datetime
from threading import Lock

logger = logging.getLogger(__name__)


class Checkpointer:
    """
    状态检查点管理器
    
    支持:
    - SQLite 本地存储
    - 状态保存和恢复
    - 历史记录查询
    """
    
    def __init__(self, db_path: str = "./checkpoints/checkpoints.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = Lock()
        
        self._init_database()
    
    def _init_database(self):
        """初始化数据库"""
        with self._lock:
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()
            
            # 创建会话表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    session_id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    task_description TEXT,
                    status TEXT DEFAULT 'active'
                )
            """)
            
            # 创建检查点表
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS checkpoints (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    step_name TEXT NOT NULL,
                    state_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (session_id) REFERENCES sessions(session_id)
                )
            """)
            
            # 创建索引
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_checkpoints_session 
                ON checkpoints(session_id)
            """)
            
            conn.commit()
            conn.close()
    
    def create_session(
        self,
        session_id: str,
        task_description: str
    ) -> Dict[str, Any]:
        """
        创建新会话
        
        Args:
            session_id: 会话 ID
            task_description: 任务描述
            
        Returns:
            dict: 会话信息
        """
        now = datetime.now().isoformat()
        
        with self._lock:
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()
            
            try:
                cursor.execute("""
                    INSERT INTO sessions (session_id, created_at, updated_at, task_description)
                    VALUES (?, ?, ?, ?)
                """, (session_id, now, now, task_description))
                
                conn.commit()
                
                result = {
                    "status": "created",
                    "session_id": session_id,
                    "created_at": now
                }
                
            except sqlite3.IntegrityError:
                result = {
                    "status": "exists",
                    "session_id": session_id,
                    "message": "会话已存在"
                }
            finally:
                conn.close()
        
        logger.info(f"创建会话: {session_id}")
        return result
    
    def save_checkpoint(
        self,
        session_id: str,
        step_name: str,
        state: Dict[str, Any]
    ) -> int:
        """
        保存检查点
        
        Args:
            session_id: 会话 ID
            step_name: 步骤名称
            state: 状态数据
            
        Returns:
            int: 检查点 ID
        """
        now = datetime.now().isoformat()
        state_json = json.dumps(state, ensure_ascii=False, default=str)
        
        with self._lock:
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()
            
            # 更新会话时间
            cursor.execute("""
                UPDATE sessions SET updated_at = ? WHERE session_id = ?
            """, (now, session_id))
            
            # 插入检查点
            cursor.execute("""
                INSERT INTO checkpoints (session_id, step_name, state_json, created_at)
                VALUES (?, ?, ?, ?)
            """, (session_id, step_name, state_json, now))
            
            checkpoint_id = cursor.lastrowid
            conn.commit()
            conn.close()
        
        logger.info(f"保存检查点: {session_id}/{step_name} (#{checkpoint_id})")
        return checkpoint_id
    
    def load_checkpoint(
        self,
        session_id: str,
        step_name: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        加载检查点
        
        Args:
            session_id: 会话 ID
            step_name: 步骤名称 (可选，不指定则加载最新)
            
        Returns:
            dict: 状态数据
        """
        with self._lock:
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()
            
            if step_name:
                cursor.execute("""
                    SELECT state_json FROM checkpoints
                    WHERE session_id = ? AND step_name = ?
                    ORDER BY id DESC LIMIT 1
                """, (session_id, step_name))
            else:
                cursor.execute("""
                    SELECT state_json FROM checkpoints
                    WHERE session_id = ?
                    ORDER BY id DESC LIMIT 1
                """, (session_id,))
            
            row = cursor.fetchone()
            conn.close()
        
        if row:
            logger.info(f"加载检查点: {session_id}/{step_name or 'latest'}")
            return json.loads(row[0])
        
        logger.warning(f"检查点不存在: {session_id}/{step_name}")
        return None
    
    def get_session_history(
        self,
        session_id: str
    ) -> List[Dict[str, Any]]:
        """
        获取会话历史
        
        Args:
            session_id: 会话 ID
            
        Returns:
            list: 历史记录列表
        """
        with self._lock:
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT id, step_name, created_at FROM checkpoints
                WHERE session_id = ?
                ORDER BY id ASC
            """, (session_id,))
            
            rows = cursor.fetchall()
            conn.close()
        
        history = [
            {
                "id": row[0],
                "step_name": row[1],
                "created_at": row[2]
            }
            for row in rows
        ]
        
        return history
    
    def rollback_to(
        self,
        session_id: str,
        checkpoint_id: Optional[int] = None
    ) -> bool:
        """
        回滚到指定检查点
        
        Args:
            session_id: 会话 ID
            checkpoint_id: 检查点 ID (可选，不指定则回滚到上一个)
            
        Returns:
            bool: 是否成功
        """
        if checkpoint_id:
            # 回滚到指定检查点
            state = self.load_checkpoint(session_id)
            if state:
                logger.info(f"回滚到检查点: {session_id}/#{checkpoint_id}")
                return True
        else:
            # 获取上一个检查点
            history = self.get_session_history(session_id)
            if len(history) >= 2:
                # 删除最后一个检查点
                last_id = history[-1]["id"]
                
                with self._lock:
                    conn = sqlite3.connect(str(self.db_path))
                    cursor = conn.cursor()
                    
                    cursor.execute("""
                        DELETE FROM checkpoints WHERE id = ?
                    """, (last_id,))
                    
                    conn.commit()
                    conn.close()
                
                logger.info(f"回滚一步: {session_id}, 删除 #{last_id}")
                return True
        
        return False
    
    def delete_session(self, session_id: str) -> bool:
        """
        删除会话和所有检查点
        
        Args:
            session_id: 会话 ID
            
        Returns:
            bool: 是否成功
        """
        with self._lock:
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()
            
            cursor.execute("""
                DELETE FROM checkpoints WHERE session_id = ?
            """, (session_id,))
            
            cursor.execute("""
                DELETE FROM sessions WHERE session_id = ?
            """, (session_id,))
            
            conn.commit()
            conn.close()
        
        logger.info(f"删除会话: {session_id}")
        return True
    
    def list_sessions(self) -> List[Dict[str, Any]]:
        """
        列出所有会话
        
        Returns:
            list: 会话列表
        """
        with self._lock:
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT session_id, created_at, updated_at, task_description, status
                FROM sessions
                ORDER BY updated_at DESC
            """)
            
            rows = cursor.fetchall()
            conn.close()
        
        return [
            {
                "session_id": row[0],
                "created_at": row[1],
                "updated_at": row[2],
                "task_description": row[3],
                "status": row[4]
            }
            for row in rows
        ]


# 全局实例
_checkpointer: Optional[Checkpointer] = None


def get_checkpointer() -> Checkpointer:
    """获取全局检查点管理器实例"""
    global _checkpointer
    if _checkpointer is None:
        _checkpointer = Checkpointer()
    return _checkpointer
