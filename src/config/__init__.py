"""
配置模块 - 字节方舟 API 和环境配置
"""
import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class VolcengineConfig:
    """字节方舟配置"""
    api_key: str = os.getenv("VOLCENGINE_API_KEY", "")
    endpoint: str = os.getenv("VOLCENGINE_ENDPOINT", "https://ark.cn-beijing.volces.com/api/v3")
    model_name: str = os.getenv("VOLCENGINE_MODEL_NAME", "doubao-coding-pro-2405")
    temperature: float = 0.7
    max_tokens: int = 4096
    top_p: float = 0.9
    timeout: int = 60


@dataclass
class SecurityConfig:
    """安全配置"""
    max_token_limit: int = 500000  # Token 消耗上限
    sandbox_enabled: bool = True  # 是否启用沙箱
    allow_network: bool = False    # 是否允许网络访问


@dataclass
class AppConfig:
    """应用配置"""
    volcengine: VolcengineConfig = VolcengineConfig()
    security: SecurityConfig = SecurityConfig()
    checkpoint_dir: str = "./checkpoints"
    workspace_dir: str = "./workspace"


def get_config() -> AppConfig:
    """获取配置单例"""
    return AppConfig()
