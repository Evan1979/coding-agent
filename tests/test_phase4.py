"""
Phase 4 测试用例 - 安全性和 API 测试
"""
import pytest
import tempfile
import os


class TestSecurityChecker:
    """SecurityChecker 测试"""
    
    def setup_method(self):
        """每个测试前创建实例"""
        from src.graph.security import SecurityChecker, SecurityConfig
        self.checker = SecurityChecker()
    
    def test_detect_hardcoded_password(self):
        """测试检测硬编码密码"""
        code = '''
password = "my_secret_password"
api_key = "sk-1234567890abcdef"
'''
        result = self.checker.check_code(code)
        
        assert result["safe"] is False
        assert len(result["issues"]) >= 2
    
    def test_detect_api_key(self):
        """测试检测 API Key"""
        code = 'api_key = "sk-live-abc123xyz"'
        result = self.checker.check_code(code)
        
        assert result["safe"] is False
        assert any("API Key" in i["description"] for i in result["issues"])
    
    def test_detect_dangerous_operations(self):
        """测试检测危险操作"""
        code = '''
eval("print('hello')")
exec("os.system('ls')")
'''
        result = self.checker.check_code(code)
        
        assert len(result["warnings"]) >= 2
        assert any("eval" in w["description"] for w in result["warnings"])
    
    def test_safe_code(self):
        """测试安全代码"""
        code = '''
def hello():
    return "Hello, World!"

result = hello()
print(result)
'''
        result = self.checker.check_code(code)
        
        assert result["safe"] is True
        assert len(result["issues"]) == 0
    
    def test_mask_sensitive_output(self):
        """测试遮蔽敏感输出"""
        text = "API Key: sk-1234567890abcdef"
        masked = self.checker.mask_sensitive_in_output(text)
        
        assert "sk-12" not in masked or "***" in masked


class TestSandboxExecutor:
    """SandboxExecutor 测试"""
    
    def setup_method(self):
        """每个测试前创建实例"""
        from src.graph.security import SandboxExecutor, SecurityConfig
        config = SecurityConfig(max_execution_time=5)
        self.executor = SandboxExecutor(config)
    
    def test_execute_simple_code(self):
        """测试执行简单代码"""
        code = 'print("Hello, World!")'
        result = self.executor.execute(code)
        
        assert result["status"] == "success"
        assert "Hello, World!" in result["stdout"]
    
    def test_execute_with_error(self):
        """测试执行错误代码"""
        code = 'raise ValueError("Test error")'
        result = self.executor.execute(code)
        
        assert result["status"] == "failed"
        assert "ValueError" in result["stderr"]
    
    def test_execute_timeout(self):
        """测试执行超时"""
        code = 'import time; time.sleep(10)'
        result = self.executor.execute(code, timeout=2)
        
        assert result["status"] == "timeout"
        assert result["timeout"] is True
    
    def test_token_counter(self):
        """测试 Token 计数"""
        self.executor.add_token_usage(1000)
        assert self.executor.total_tokens == 1000
        
        self.executor.add_token_usage(500)
        assert self.executor.total_tokens == 1500
        
        self.executor.reset_tokens()
        assert self.executor.total_tokens == 0
    
    def test_token_limit_check(self):
        """测试 Token 限制检查"""
        config = self.executor.config
        config.max_token_limit = 1000
        
        assert self.executor.check_token_limit(500) is True
        assert self.executor.check_token_limit(1001) is False


class TestRateLimiter:
    """RateLimiter 测试"""
    
    def test_is_allowed(self):
        """测试允许调用"""
        from src.graph.security import RateLimiter
        
        limiter = RateLimiter(max_calls=3, window_seconds=60)
        
        assert limiter.is_allowed() is True
        assert limiter.is_allowed() is True
        assert limiter.is_allowed() is True
        assert limiter.is_allowed() is False
    
    def test_wait_time(self):
        """测试等待时间"""
        from src.graph.security import RateLimiter
        import time
        
        limiter = RateLimiter(max_calls=2, window_seconds=1)
        
        limiter.is_allowed()
        limiter.is_allowed()
        
        wait = limiter.wait_time()
        assert wait > 0
        
        # 等待窗口过期
        time.sleep(1.1)
        assert limiter.wait_time() == 0


class TestSecurityConfig:
    """SecurityConfig 测试"""
    
    def test_default_config(self):
        """测试默认配置"""
        from src.graph.security import SecurityConfig, SecurityLevel
        
        config = SecurityConfig()
        
        assert config.max_token_limit == 500000
        assert config.max_execution_time == 30
        assert config.allow_network is False
        assert config.sandbox_enabled is True
        assert config.security_level == SecurityLevel.HIGH


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
