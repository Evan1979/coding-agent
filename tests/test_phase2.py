"""
Phase 2 测试用例 - 工具箱测试
"""
import pytest
import os
import tempfile
from pathlib import Path


class TestFileManager:
    """FileManager 测试"""
    
    def setup_method(self):
        """每个测试前创建临时目录"""
        self.test_dir = tempfile.mkdtemp()
        self.fm = FileManager(self.test_dir)
    
    def teardown_method(self):
        """清理"""
        import shutil
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)
    
    def test_write_and_read_file(self):
        """测试文件读写"""
        content = "Hello, World!"
        result = self.fm.write_file("test.txt", content)
        
        assert result["status"] == "success"
        assert result["size"] == len(content)
        
        read_content = self.fm.read_file("test.txt")
        assert read_content == content
    
    def test_write_file_overwrite_false(self):
        """测试不覆盖已存在文件"""
        self.fm.write_file("test.txt", "content1")
        
        with pytest.raises(FileExistsError):
            self.fm.write_file("test.txt", "content2", overwrite=False)
    
    def test_write_file_overwrite_true(self):
        """测试覆盖已存在文件"""
        self.fm.write_file("test.txt", "content1")
        result = self.fm.write_file("test.txt", "content2", overwrite=True)
        
        assert result["status"] == "success"
        assert self.fm.read_file("test.txt") == "content2"
    
    def test_list_files(self):
        """测试列出文件"""
        self.fm.write_file("file1.py", "# file1")
        self.fm.write_file("file2.py", "# file2")
        self.fm.write_file("readme.txt", "readme")
        
        files = self.fm.list_files(".", "*.py")
        
        assert len(files) == 2
        assert "file1.py" in files
        assert "file2.py" in files
    
    def test_delete_file(self):
        """测试删除文件"""
        self.fm.write_file("test.txt", "content")
        
        result = self.fm.delete_file("test.txt")
        
        assert result["status"] == "success"
        assert not os.path.exists(self.fm.workspace_dir / "test.txt")
    
    def test_ensure_directory(self):
        """测试确保目录存在"""
        result = self.fm.ensure_directory("subdir/nested")
        
        assert result["status"] == "success"
        assert (self.fm.workspace_dir / "subdir" / "nested").exists()
    
    def test_safe_path_check(self):
        """测试路径安全检查"""
        # 正常路径应该安全
        assert self.fm._is_safe_path("test.txt")
        
        # 尝试访问父目录应该不安全
        assert not self.fm._is_safe_path("../etc/passwd")


class TestPyTestRunner:
    """PyTestRunner 测试"""
    
    def setup_method(self):
        """每个测试前创建临时目录"""
        self.test_dir = tempfile.mkdtemp()
        self.runner = PyTestRunner(self.test_dir)
    
    def teardown_method(self):
        """清理"""
        import shutil
        if os.path.exists(self.test_dir):
            shutil.rmtree(self.test_dir)
    
    def test_discover_tests(self):
        """测试发现测试文件"""
        # 创建测试文件
        test_file = Path(self.test_dir) / "test_sample.py"
        test_file.write_text("""
def test_example():
    assert True
""")
        
        tests = self.runner.discover_tests()
        
        assert len(tests) >= 1
    
    def test_validate_code_valid(self):
        """测试代码语法验证 - 有效代码"""
        code = """
def hello():
    return "Hello, World!"
"""
        result = self.runner.validate_code(code)
        
        assert result["valid"] is True
        assert result["status"] == "success"
    
    def test_validate_code_invalid(self):
        """测试代码语法验证 - 无效代码"""
        code = """
def hello()
    return "Hello, World!"
"""
        result = self.runner.validate_code(code)
        
        assert result["valid"] is False
        assert "SyntaxError" in result["error"]


class TestDependencyInstaller:
    """DependencyInstaller 测试"""
    
    def setup_method(self):
        """每个测试前重置"""
        self.installer = DependencyInstaller()
    
    def test_check_package_installed(self):
        """测试检查已安装的包"""
        # 标准库应该已安装
        assert self.installer.check_package("json") is True
        assert self.installer.check_package("os") is True
    
    def test_check_package_not_installed(self):
        """测试检查未安装的包"""
        assert self.installer.check_package("nonexistent_package_xyz123") is False
    
    def test_check_packages_batch(self):
        """测试批量检查"""
        packages = ["json", "nonexistent_xyz123"]
        results = self.installer.check_packages(packages)
        
        assert results["json"] is True
        assert results["nonexistent_xyz123"] is False
    
    def test_analyze_imports(self):
        """测试分析代码导入"""
        code = """
import os
import sys
from typing import List, Dict
import requests
import numpy as np
"""
        packages = self.installer.analyze_imports(code)
        
        # os, sys, typing 是标准库，不应该出现
        assert "requests" in packages
        assert "numpy" in packages
        assert "os" not in packages
        assert "sys" not in packages
    
    def test_parse_requirements(self):
        """测试解析 requirements.txt"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write("requests>=2.28.0\n")
            f.write("numpy==1.24.0\n")
            f.write("# comment\n")
            f.write("pandas\n")
            f.write("\n")  # 空行
            temp_file = f.name
        
        try:
            packages = self.installer.parse_requirements(temp_file)
            
            assert len(packages) == 3
            assert "requests" in packages
            assert "numpy" in packages
            assert "pandas" in packages
        finally:
            os.unlink(temp_file)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
