"""
文件管理工具
用于读写本地 .py, .json, .yaml 等文件
"""
import os
import logging
from pathlib import Path
from typing import Optional, List, Dict, Any

logger = logging.getLogger(__name__)


class FileManager:
    """
    文件管理器
    
    提供安全的文件读写操作
    """
    
    # 允许访问的目录
    ALLOWED_DIRS = ["./workspace", "./src", "./tests", "./docs"]
    
    def __init__(self, workspace_dir: str = "./workspace"):
        self.workspace_dir = Path(workspace_dir).resolve()
        self.workspace_dir.mkdir(parents=True, exist_ok=True)
        
        # 确保工作目录在允许列表中
        if str(self.workspace_dir) not in self.ALLOWED_DIRS:
            self.ALLOWED_DIRS.append(str(self.workspace_dir))
    
    def _is_safe_path(self, file_path: str) -> bool:
        """
        检查文件路径是否安全
        
        Args:
            file_path: 文件路径
            
        Returns:
            bool: 是否安全
        """
        resolved = (self.workspace_dir / file_path).resolve()
        
        for allowed_dir in self.ALLOWED_DIRS:
            allowed_path = Path(allowed_dir).resolve()
            if str(resolved).startswith(str(allowed_path)):
                return True
        
        logger.warning(f"路径不安全: {file_path}")
        return False
    
    def read_file(self, file_path: str) -> str:
        """
        读取文件内容
        
        Args:
            file_path: 文件路径
            
        Returns:
            str: 文件内容
        """
        if not self._is_safe_path(file_path):
            raise ValueError(f"不允许访问路径: {file_path}")
        
        full_path = self.workspace_dir / file_path
        
        if not full_path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        logger.info(f"读取文件: {full_path}")
        
        with open(full_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        return content
    
    def write_file(self, file_path: str, content: str, overwrite: bool = False) -> Dict[str, Any]:
        """
        写入文件
        
        Args:
            file_path: 文件路径
            content: 文件内容
            overwrite: 是否覆盖已存在的文件
            
        Returns:
            dict: 操作结果
        """
        if not self._is_safe_path(file_path):
            raise ValueError(f"不允许访问路径: {file_path}")
        
        full_path = self.workspace_dir / file_path
        
        # 检查文件是否存在
        if full_path.exists() and not overwrite:
            raise FileExistsError(f"文件已存在: {file_path}")
        
        # 确保父目录存在
        full_path.parent.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"写入文件: {full_path}")
        
        with open(full_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        return {
            "status": "success",
            "file_path": str(full_path),
            "size": len(content),
            "lines": len(content.splitlines())
        }
    
    def list_files(self, directory: str = ".", pattern: str = "*") -> List[str]:
        """
        列出目录下的文件
        
        Args:
            directory: 目录路径
            pattern: 文件模式
            
        Returns:
            list: 文件列表
        """
        if not self._is_safe_path(directory):
            raise ValueError(f"不允许访问路径: {directory}")
        
        full_path = self.workspace_dir / directory
        
        if not full_path.is_dir():
            raise NotADirectoryError(f"不是目录: {directory}")
        
        files = []
        for item in full_path.glob(pattern):
            if item.is_file():
                rel_path = item.relative_to(self.workspace_dir)
                files.append(str(rel_path))
        
        return files
    
    def delete_file(self, file_path: str) -> Dict[str, Any]:
        """
        删除文件
        
        Args:
            file_path: 文件路径
            
        Returns:
            dict: 操作结果
        """
        if not self._is_safe_path(file_path):
            raise ValueError(f"不允许访问路径: {file_path}")
        
        full_path = self.workspace_dir / file_path
        
        if not full_path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        if not full_path.is_file():
            raise IsADirectoryError(f"是目录而非文件: {file_path}")
        
        logger.info(f"删除文件: {full_path}")
        
        full_path.unlink()
        
        return {
            "status": "success",
            "deleted": str(full_path)
        }
    
    def ensure_directory(self, directory: str) -> Dict[str, Any]:
        """
        确保目录存在
        
        Args:
            directory: 目录路径
            
        Returns:
            dict: 操作结果
        """
        if not self._is_safe_path(directory):
            raise ValueError(f"不允许访问路径: {directory}")
        
        full_path = self.workspace_dir / directory
        
        full_path.mkdir(parents=True, exist_ok=True)
        
        return {
            "status": "success",
            "directory": str(full_path)
        }


# 全局实例
_file_manager: Optional[FileManager] = None


def get_file_manager() -> FileManager:
    """获取全局文件管理器实例"""
    global _file_manager
    if _file_manager is None:
        _file_manager = FileManager()
    return _file_manager
