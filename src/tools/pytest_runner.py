"""
PyTest 运行器
自动扫描并执行目录下的测试用例
"""
import os
import sys
import json
import logging
import subprocess
from pathlib import Path
from typing import Optional, Dict, Any, List

logger = logging.getLogger(__name__)


class PyTestRunner:
    """
    PyTest 测试运行器
    
    在沙箱环境中执行测试用例
    """
    
    def __init__(self, workspace_dir: str = "./workspace"):
        self.workspace_dir = Path(workspace_dir).resolve()
        self._test_cache: Dict[str, Any] = {}
    
    def discover_tests(self, directory: str = ".") -> List[str]:
        """
        发现测试文件
        
        Args:
            directory: 搜索目录
            
        Returns:
            list: 测试文件列表
        """
        full_path = self.workspace_dir / directory
        
        if not full_path.exists():
            logger.warning(f"目录不存在: {full_path}")
            return []
        
        test_files = []
        
        # 查找 test_*.py 和 *_test.py 文件
        for pattern in ["test_*.py", "*_test.py"]:
            test_files.extend(full_path.glob(f"**/{pattern}"))
        
        # 排除 __pycache__
        test_files = [f for f in test_files if "__pycache__" not in str(f)]
        
        result = [str(f.relative_to(self.workspace_dir)) for f in test_files]
        
        logger.info(f"发现 {len(result)} 个测试文件")
        
        return result
    
    def run_tests(
        self,
        test_path: Optional[str] = None,
        verbose: bool = True,
        capture: str = "no",  # no, sys, fd
        timeout: int = 30
    ) -> Dict[str, Any]:
        """
        运行测试
        
        Args:
            test_path: 测试文件或目录路径
            verbose: 详细输出
            capture: 输出捕获模式
            timeout: 超时时间(秒)
            
        Returns:
            dict: 测试结果
        """
        if test_path:
            target = str(self.workspace_dir / test_path)
        else:
            target = str(self.workspace_dir)
        
        # 构建 pytest 命令
        cmd = [
            sys.executable, "-m", "pytest",
            target,
            "-v" if verbose else "-q",
            f"--capture={capture}",
            "--tb=short",
            "--color=no",
            "-o", f"json_report={self.workspace_dir}/test_report.json"
        ]
        
        logger.info(f"运行测试: {' '.join(cmd)}")
        
        try:
            # 限制环境变量
            env = {
                "PATH": "/usr/bin:/bin",
                "PYTHONDONTWRITEBYTECODE": "1",
                "PYTHONPATH": str(self.workspace_dir)
            }
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                env=env,
                cwd=str(self.workspace_dir)
            )
            
            # 读取 JSON 报告
            report_file = self.workspace_dir / "test_report.json"
            report = {}
            if report_file.exists():
                with open(report_file, 'r') as f:
                    report = json.load(f)
                report_file.unlink()  # 清理报告文件
            
            test_result = {
                "status": "passed" if result.returncode == 0 else "failed",
                "returncode": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "report": report
            }
            
            # 解析测试统计
            if report:
                summary = report.get("summary", {})
                test_result["stats"] = {
                    "passed": summary.get("passed", 0),
                    "failed": summary.get("failed", 0),
                    "skipped": summary.get("skipped", 0),
                    "error": summary.get("error", 0)
                }
            
            logger.info(f"测试完成: {test_result['status']}")
            
            return test_result
            
        except subprocess.TimeoutExpired:
            logger.error("测试超时")
            return {
                "status": "timeout",
                "error": f"测试执行超过 {timeout} 秒"
            }
        except Exception as e:
            logger.error(f"测试执行失败: {e}")
            return {
                "status": "error",
                "error": str(e)
            }
    
    def run_specific_test(self, test_file: str, test_name: str = None) -> Dict[str, Any]:
        """
        运行指定的测试
        
        Args:
            test_file: 测试文件路径
            test_name: 测试函数名 (可选)
            
        Returns:
            dict: 测试结果
        """
        if test_name:
            target = f"{test_file}::{test_name}"
        else:
            target = test_file
        
        return self.run_tests(target)
    
    def validate_code(self, code: str) -> Dict[str, Any]:
        """
        验证代码语法
        
        Args:
            code: Python 代码
            
        Returns:
            dict: 验证结果
        """
        import ast
        
        try:
            ast.parse(code)
            return {
                "valid": True,
                "status": "success"
            }
        except SyntaxError as e:
            return {
                "valid": False,
                "status": "error",
                "error": f"语法错误: {e.filename}:{e.lineno} - {e.msg}",
                "line": e.lineno,
                "column": e.offset
            }


# 全局实例
_pytest_runner: Optional[PyTestRunner] = None


def get_pytest_runner() -> PyTestRunner:
    """获取全局 PyTest 运行器实例"""
    global _pytest_runner
    if _pytest_runner is None:
        _pytest_runner = PyTestRunner()
    return _pytest_runner
