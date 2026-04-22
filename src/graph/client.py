"""
字节方舟 API 客户端封装
使用 LangChain-OpenAI 的 OpenAI 兼容接口
"""
import os
import logging
from typing import Optional, List, Dict, Any, Callable

from langchain_openai import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage, AIMessage

from ..config import VolcengineConfig, get_config

logger = logging.getLogger(__name__)


class VolcengineClient:
    """
    字节方舟 API 客户端
    
    封装 LangChain-OpenAI 的 ChatOpenAI，支持字节方舟的 OpenAI 兼容接口
    """
    
    def __init__(self, config: Optional[VolcengineConfig] = None):
        self.config = config or get_config().volcengine
        self._client: Optional[ChatOpenAI] = None
        self._total_tokens = 0
    
    @property
    def client(self) -> ChatOpenAI:
        """延迟初始化 ChatOpenAI 客户端"""
        if self._client is None:
            self._client = ChatOpenAI(
                api_key=self.config.api_key,
                base_url=self.config.endpoint,
                model=self.config.model_name,
                temperature=self.config.temperature,
                max_tokens=self.config.max_tokens,
                timeout=self.config.timeout,
            )
        return self._client
    
    def chat(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """
        发送对话请求
        
        Args:
            messages: 消息列表 [{"role": "user", "content": "..."}]
            system_prompt: 系统提示词
            temperature: 温度参数
            max_tokens: 最大 token 数
            
        Returns:
            str: AI 回复内容
        """
        # 构建 LangChain 消息格式
        langchain_messages = []
        
        if system_prompt:
            langchain_messages.append(SystemMessage(content=system_prompt))
        
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            
            if role == "user":
                langchain_messages.append(HumanMessage(content=content))
            elif role == "assistant":
                langchain_messages.append(AIMessage(content=content))
            elif role == "system":
                langchain_messages.append(SystemMessage(content=content))
        
        # 调用 API
        try:
            response = self.client.invoke(langchain_messages)
            content = response.content
            
            # 统计 token (如果有)
            if hasattr(response, 'usage') and response.usage:
                self._total_tokens += response.usage.total_tokens or 0
            
            return content
            
        except Exception as e:
            logger.error(f"API 调用失败: {e}")
            raise
    
    def chat_with_planning_prompt(
        self,
        user_message: str,
        task: str,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        使用规划提示词进行对话
        
        Args:
            user_message: 用户消息
            task: 当前任务类型 ("planning", "coding", "review")
            context: 额外上下文
            
        Returns:
            Dict: 解析后的响应
        """
        system_prompts = {
            "planning": """你是一个专业的编程规划专家。
请将用户需求分解为具体的实现步骤。
输出格式必须为 JSON：
{
    "title": "任务标题",
    "steps": [
        {"id": 1, "description": "步骤描述", "file": "文件名.py", "function": "函数名"},
        ...
    ],
    "estimated_time": "预计时间",
    "dependencies": ["依赖描述"]
}
只输出 JSON，不要有其他内容。""",
            
            "coding": """你是一个专业的 Python 程序员。
根据以下计划编写高质量的 Python 代码。
要求：
1. 遵循 PEP 8 规范
2. 添加详细的注释
3. 处理异常情况
4. 编写可测试的代码
只输出代码，不要有其他内容。""",
            
            "review": """你是一个专业的代码审查专家。
审查代码并检查：
1. 逻辑错误
2. 安全漏洞（如硬编码密码）
3. 性能问题
4. 代码风格
输出格式：
{
    "status": "PASS" | "FAIL",
    "issues": ["问题1", "问题2"],
    "suggestions": ["建议1", "建议2"]
}"""
        }
        
        prompt = system_prompts.get(task, system_prompts["coding"])
        
        if context:
            context_str = "\n".join([f"{k}: {v}" for k, v in context.items()])
            user_message = f"{user_message}\n\n上下文:\n{context_str}"
        
        response = self.chat(
            messages=[{"role": "user", "content": user_message}],
            system_prompt=prompt,
            temperature=0.7 if task == "planning" else 0.3
        )
        
        return self._parse_response(response, task)
    
    def _parse_response(self, response: str, task: str) -> Dict[str, Any]:
        """解析响应内容"""
        import json
        import re
        
        # 尝试提取 JSON
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass
        
        # 如果解析失败，返回原始内容和任务类型
        return {
            "raw_response": response,
            "task": task,
            "parsed": False
        }
    
    @property
    def total_tokens(self) -> int:
        """获取总 token 消耗"""
        return self._total_tokens
    
    def reset_token_count(self):
        """重置 token 计数"""
        self._total_tokens = 0


# 全局客户端实例
_client: Optional[VolcengineClient] = None


def get_client() -> VolcengineClient:
    """获取全局客户端实例"""
    global _client
    if _client is None:
        _client = VolcengineClient()
    return _client
