"""
安全模块
沙箱执行、Token 熔断、敏感信息检测
"""
import os
import sys
import re
import logging
import subprocess
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class SecurityLevel(Enum):
    """安全级别"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass
class SecurityConfig:
    """安全配置"""
    max_token_limit: int = 500000
    max_execution_time: int = 30
    allow_network: bool = False
    sandbox_enabled: bool = True
    security_level: SecurityLevel = SecurityLevel.HIGH


class SecurityChecker:
    """
    安全检查器
    
    检测敏感信息、安全漏洞
    """
    
    # 敏感信息模式
    SENSITIVE_PATTERNS = [
        (r'password\s*=\s*["\'](.+?)["\']', "硬编码密码"),
        (r'api[_-]?key\s*=\s*["\'](.+?)["\']', "API Key"),
        (r'secret\s*=\s*["\'](.+?)["\']', "密钥"),
        (r'token\s*=\s*["\'](.+?)["\']', "Token"),
        (r'Bearer\s+[A-Za-z0-9\-_]+', "认证 Token"),
        (r'aws[_-]?access[_-]?key', "AWS 密钥"),
        (r'-----BEGIN\s+(RSA\s+)?PRIVATE\s+KEY-----', "私钥"),
        (r'---\s+api[_-]?key\s*:', "YAML API Key"),
        (r'connection\s*=\s*["\']mongodb', "MongoDB 连接"),
        (r'postgresql://', "PostgreSQL 连接"),
        (r'mysql://', "MySQL 连接"),
    ]
    
    # 危险操作模式
    DANGEROUS_PATTERNS = [
        (r'eval\s*\(', "eval() 执行"),
        (r'exec\s*\(', "exec() 执行"),
        (r'__import__\s*\(', "动态导入"),
        (r'subprocess\.run\s*\(', "子进程执行"),
        (r'os\.system\s*\(', "系统命令执行"),
        (r'os\.popen\s*\(', "管道打开"),
        (r'shutil\.rmtree', "递归删除"),
        (r'os\.remove\s*\(', "文件删除"),
        (r'chmod\s*\(', "修改权限"),
        (r'socket\.connect\s*\(', "网络连接"),
    ]
    
    def __init__(self, config: Optional[SecurityConfig] = None):
        self.config = config or SecurityConfig()
    
    def check_code(self, code: str) -> Dict[str, Any]:
        """
        安全检查代码
        
        Args:
            code: Python 代码
            
        Returns:
            dict: 检查结果
        """
        issues = []
        warnings = []
        
        # 检查敏感信息
        for pattern, description in self.SENSITIVE_PATTERNS:
            matches = re.finditer(pattern, code, re.IGNORECASE)
            for match in matches:
                # 隐藏敏感值
                sensitive_value = match.group(1) if match.groups() else "***"
                if len(sensitive_value) > 4:
                    masked = sensitive_value[:2] + "***" + sensitive_value[-2:]
                else:
                    masked = "****"
                
                issues.append({
                    "type": "sensitive_info",
                    "description": description,
                    "line": code[:match.start()].count('\n') + 1,
                    "masked_value": masked
                })
        
        # 检查危险操作
        for pattern, description in self.DANGEROUS_PATTERNS:
            matches = re.finditer(pattern, code)
            for match in matches:
                warnings.append({
                    "type": "dangerous_operation",
                    "description": description,
                    "line": code[:match.start()].count('\n') + 1
                })
        
        return {
            "safe": len(issues) == 0,
            "issues": issues,
            "warnings": warnings,
            "total_issues": len(issues),
            "total_warnings": len(warnings)
        }
    
    def mask_sensitive_in_output(self, text: str) -> str:
        """
        遮蔽输出中的敏感信息
        
        Args:
            text: 原始文本
            
        Returns:
            str: 遮蔽后的文本
        """
        result = text
        
        for pattern, description in self.SENSITIVE_PATTERNS:
            if description in ["API Key", "Token", "密钥"]:
                result = re.sub(
                    pattern,
                    f'*** [{description}] ***',
                    result,
                    flags=re.IGNORECASE
                )
        
        return result


class SandboxExecutor:
    """
    沙箱执行器
    
    在受限环境中执行代码
    """
    
    def __init__(self, config: Optional[SecurityConfig] = None):
        self.config = config or SecurityConfig()
        self._token_counter = 0
    
    def execute(
        self,
        code: str,
        timeout: Optional[int] = None,
        capture_output: bool = True
    ) -> Dict[str, Any]:
        """
        在沙箱中执行代码
        
        Args:
            code: Python 代码
            timeout: 超时时间(秒)
            capture_output: 是否捕获输出
            
        Returns:
            dict: 执行结果
        """
        timeout = timeout or self.config.max_execution_time
        
        # 构建环境变量
        env = {
            "PATH": "/usr/bin:/bin",
            "PYTHONDONTWRITEBYTECODE": "1",
            "HOME": "/tmp",
            "TMPDIR": "/tmp"
        }
        
        # 如果不允许网络，移除网络相关环境变量
        if not self.config.allow_network:
            env.pop("HTTP_PROXY", None)
            env.pop("HTTPS_PROXY", None)
        
        try:
            result = subprocess.run(
                [sys.executable, "-c", code],
                capture_output=capture_output,
                text=True,
                timeout=timeout,
                env=env,
                cwd="/tmp",
                preexec_fn=os.setsid if hasattr(os, 'setsid') else None
            )
            
            return {
                "status": "success" if result.returncode == 0 else "failed",
                "returncode": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "timeout": False
            }
            
        except subprocess.TimeoutExpired:
            return {
                "status": "timeout",
                "error": f"执行超时 ({timeout}秒)",
                "timeout": True
            }
        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "timeout": False
            }
    
    def add_token_usage(self, tokens: int):
        """添加 Token 消耗"""
        self._token_counter += tokens
    
    @property
    def total_tokens(self) -> int:
        """获取总 Token 消耗"""
        return self._token_counter
    
    def reset_tokens(self):
        """重置 Token 计数"""
        self._token_counter = 0
    
    def check_token_limit(self, additional_tokens: int = 0) -> bool:
        """
        检查是否超过 Token 限制
        
        Args:
            additional_tokens: 额外消耗的 Token 数
            
        Returns:
            bool: 是否在限制内
        """
        return (self._token_counter + additional_tokens) <= self.config.max_token_limit


class RateLimiter:
    """
    速率限制器
    
    防止 API 调用过频
    """
    
    def __init__(self, max_calls: int = 10, window_seconds: int = 60):
        self.max_calls = max_calls
        self.window_seconds = window_seconds
        self._calls: List[float] = []
    
    def is_allowed(self) -> bool:
        """
        检查是否允许调用
        
        Returns:
            bool: 是否允许
        """
        import time
        
        now = time.time()
        cutoff = now - self.window_seconds
        
        # 移除过期的调用记录
        self._calls = [t for t in self._calls if t > cutoff]
        
        if len(self._calls) >= self.max_calls:
            return False
        
        self._calls.append(now)
        return True
    
    def wait_time(self) -> float:
        """
        获取需要等待的时间
        
        Returns:
            float: 秒数
        """
        import time
        
        if len(self._calls) < self.max_calls:
            return 0
        
        oldest = min(self._calls)
        return max(0, self.window_seconds - (time.time() - oldest))


# 全局实例
_security_checker: Optional[SecurityChecker] = None
_sandbox_executor: Optional[SandboxExecutor] = None
_rate_limiter: Optional[RateLimiter] = None


def get_security_checker() -> SecurityChecker:
    """获取全局安全检查器"""
    global _security_checker
    if _security_checker is None:
        _security_checker = SecurityChecker()
    return _security_checker


def get_sandbox_executor() -> SandboxExecutor:
    """获取全局沙箱执行器"""
    global _sandbox_executor
    if _sandbox_executor is None:
        _sandbox_executor = SandboxExecutor()
    return _sandbox_executor


def get_rate_limiter() -> RateLimiter:
    """获取全局速率限制器"""
    global _rate_limiter
    if _rate_limiter is None:
        _rate_limiter = RateLimiter()
    return _rate_limiter
