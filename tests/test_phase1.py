"""
Phase 1 测试用例 - 状态机和图逻辑测试
"""
import pytest
from datetime import datetime


class TestAgentState:
    """AgentState 测试"""
    
    def test_create_initial_state(self):
        """测试创建初始状态"""
        from src.graph.state import create_initial_state
        
        task = "帮我写一个快速排序"
        state = create_initial_state(task)
        
        assert state["task_description"] == task
        assert state["messages"] == []
        assert state["task_plan"] is None
        assert state["retry_count"] == 0
        assert state["completed_tasks"] == []
        assert "session_id" in state
        assert "created_at" in state
    
    def test_create_initial_state_with_session_id(self):
        """测试带 session_id 的初始状态"""
        from src.graph.state import create_initial_state
        
        session_id = "test_session_123"
        state = create_initial_state("任务", session_id)
        
        assert state["session_id"] == session_id
    
    def test_update_state(self):
        """测试状态更新"""
        from src.graph.state import create_initial_state, update_state
        
        state = create_initial_state("测试任务")
        new_state = update_state(state, retry_count=5, task_plan={"title": "Test"})
        
        assert new_state["retry_count"] == 5
        assert new_state["task_plan"]["title"] == "Test"
        assert "updated_at" in new_state


class TestVolcengineClient:
    """字节方舟客户端测试"""
    
    def test_client_initialization(self):
        """测试客户端初始化"""
        from src.graph.client import VolcengineClient
        from src.config import VolcengineConfig
        
        config = VolcengineConfig(
            api_key="test_key",
            endpoint="https://ark.cn-beijing.volces.com/api/v3",
            model_name="test-model"
        )
        client = VolcengineClient(config)
        
        assert client.config.api_key == "test_key"
        assert client.config.endpoint == "https://ark.cn-beijing.volces.com/api/v3"
    
    def test_parse_planning_response(self):
        """测试规划响应解析"""
        from src.graph.client import VolcengineClient
        import json
        
        client = VolcengineClient()
        
        # 测试 JSON 解析
        json_response = '''
        {
            "title": "快速排序实现",
            "steps": [
                {"id": 1, "description": "定义分区函数", "file": "quicksort.py", "function": "partition"},
                {"id": 2, "description": "实现递归排序", "file": "quicksort.py", "function": "quicksort"}
            ],
            "estimated_time": "10分钟",
            "dependencies": []
        }
        '''
        
        result = client._parse_response(json_response, "planning")
        
        assert result["title"] == "快速排序实现"
        assert len(result["steps"]) == 2


class TestGraphStructure:
    """图结构测试"""
    
    def test_create_graph(self):
        """测试创建图"""
        from src.graph.graph import create_coding_agent_graph
        
        graph = create_coding_agent_graph()
        
        assert graph is not None
        assert hasattr(graph, "invoke")
        assert hasattr(graph, "get_graph")
    
    def test_should_continue_logic(self):
        """测试条件边逻辑"""
        from src.graph.graph import should_continue
        
        # 无错误，完成所有任务 -> finish
        state_no_error = {
            "test_errors": None,
            "retry_count": 0,
            "max_retries": 3,
            "completed_tasks": ["task1", "task2"],
            "task_plan": {"steps": [{"id": 1}, {"id": 2}]}
        }
        assert should_continue(state_no_error) == "finish"
        
        # 有错误，还有重试次数 -> retry
        state_has_error = {
            "test_errors": "Some error",
            "retry_count": 1,
            "max_retries": 3,
            "completed_tasks": [],
            "task_plan": {"steps": []}
        }
        assert should_continue(state_has_error) == "retry"
        
        # 有错误，超过最大重试 -> replan
        state_max_retry = {
            "test_errors": "Some error",
            "retry_count": 3,
            "max_retries": 3,
            "completed_tasks": [],
            "task_plan": {"steps": []}
        }
        assert should_continue(state_max_retry) == "replan"


class TestConfig:
    """配置测试"""
    
    def test_volcengine_config_defaults(self):
        """测试字节方舟配置默认值"""
        from src.config import VolcengineConfig
        import os
        
        config = VolcengineConfig()
        
        assert config.api_key == os.getenv("VOLCENGINE_API_KEY", "")
        assert config.endpoint == "https://ark.cn-beijing.volces.com/api/v3"
        assert config.model_name == "doubao-coding-pro-2405"
        assert config.temperature == 0.7
    
    def test_security_config(self):
        """测试安全配置"""
        from src.config import SecurityConfig
        
        config = SecurityConfig()
        
        assert config.max_token_limit == 500000
        assert config.sandbox_enabled == True
        assert config.allow_network == False
    
    def test_app_config(self):
        """测试应用配置"""
        from src.config import AppConfig, get_config
        
        config = AppConfig()
        
        assert config.volcengine is not None
        assert config.security is not None
        assert config.checkpoint_dir == "./checkpoints"
        assert config.workspace_dir == "./workspace"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
