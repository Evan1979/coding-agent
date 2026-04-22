"""
依赖安装器
自动识别并安装缺失的包
"""
import os
import sys
import json
import logging
import subprocess
import importlib.util
from typing import Dict, Any, List, Optional, Tuple

logger = logging.getLogger(__name__)


class DependencyInstaller:
    """
    Python 依赖安装器
    
    自动检测缺失的依赖并尝试安装
    """
    
    def __init__(self):
        self.installed_packages: Dict[str, str] = {}
    
    def check_package(self, package_name: str) -> bool:
        """
        检查包是否已安装
        
        Args:
            package_name: 包名
            
        Returns:
            bool: 是否已安装
        """
        package_variants = [
            package_name,
            package_name.replace("-", "_"),
            package_name.lower()
        ]
        
        for name in package_variants:
            if importlib.util.find_spec(name) is not None:
                return True
        
        return False
    
    def check_packages(self, packages: List[str]) -> Dict[str, bool]:
        """
        批量检查包
        
        Args:
            packages: 包名列表
            
        Returns:
            dict: {package_name: is_installed}
        """
        return {pkg: self.check_package(pkg) for pkg in packages}
    
    def install_package(
        self,
        package_name: str,
        version: Optional[str] = None,
        upgrade: bool = False
    ) -> Dict[str, Any]:
        """
        安装单个包
        
        Args:
            package_name: 包名
            version: 版本号 (可选)
            upgrade: 是否升级
            
        Returns:
            dict: 安装结果
        """
        # 构建包规格
        package_spec = package_name
        if version:
            package_spec = f"{package_name}=={version}"
        elif upgrade:
            package_spec = f"{package_name} --upgrade"
        
        logger.info(f"安装包: {package_spec}")
        
        # 检查是否已安装
        if self.check_package(package_name) and not upgrade:
            return {
                "status": "already_installed",
                "package": package_name,
                "message": f"{package_name} 已安装"
            }
        
        try:
            # 使用 subprocess 安装
            cmd = [
                sys.executable, "-m", "pip", "install",
                package_spec,
                "--quiet",
                "--no-input"
            ]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120
            )
            
            if result.returncode == 0:
                self.installed_packages[package_name] = version or "latest"
                
                return {
                    "status": "success",
                    "package": package_name,
                    "version": version or "latest"
                }
            else:
                return {
                    "status": "error",
                    "package": package_name,
                    "error": result.stderr
                }
                
        except subprocess.TimeoutExpired:
            return {
                "status": "timeout",
                "package": package_name,
                "error": "安装超时 (120秒)"
            }
        except Exception as e:
            return {
                "status": "error",
                "package": package_name,
                "error": str(e)
            }
    
    def install_packages(self, packages: List[str]) -> Dict[str, Any]:
        """
        批量安装包
        
        Args:
            packages: 包名列表
            
        Returns:
            dict: 安装结果汇总
        """
        results = {
            "total": len(packages),
            "success": 0,
            "failed": 0,
            "already_installed": 0,
            "details": []
        }
        
        for package in packages:
            result = self.install_package(package)
            
            if result["status"] == "success":
                results["success"] += 1
            elif result["status"] == "already_installed":
                results["already_installed"] += 1
            else:
                results["failed"] += 1
            
            results["details"].append(result)
        
        return results
    
    def parse_requirements(self, requirements_file: str) -> List[str]:
        """
        解析 requirements.txt 文件
        
        Args:
            requirements_file: 文件路径
            
        Returns:
            list: 包名列表
        """
        packages = []
        
        try:
            with open(requirements_file, 'r') as f:
                for line in f:
                    line = line.strip()
                    
                    # 跳过注释和空行
                    if not line or line.startswith("#"):
                        continue
                    
                    # 解析包规格
                    if ">=" in line:
                        pkg = line.split(">=")[0].strip()
                    elif "==" in line:
                        pkg = line.split("==")[0].strip()
                    elif "~=" in line:
                        pkg = line.split("~=")[0].strip()
                    else:
                        # 移除版本说明的其余部分
                        pkg = line.split("<")[0].strip().split(">")[0].strip()
                    
                    if pkg:
                        packages.append(pkg)
                        
        except FileNotFoundError:
            logger.error(f"文件不存在: {requirements_file}")
        except Exception as e:
            logger.error(f"解析失败: {e}")
        
        return packages
    
    def install_from_requirements(
        self,
        requirements_file: str = "requirements.txt"
    ) -> Dict[str, Any]:
        """
        从 requirements.txt 安装
        
        Args:
            requirements_file: requirements.txt 路径
            
        Returns:
            dict: 安装结果
        """
        packages = self.parse_requirements(requirements_file)
        
        if not packages:
            return {
                "status": "no_packages",
                "message": "未找到可安装的包"
            }
        
        logger.info(f"从 {requirements_file} 安装 {len(packages)} 个包")
        
        return self.install_packages(packages)
    
    def analyze_imports(self, code: str) -> List[str]:
        """
        分析代码中的导入语句
        
        Args:
            code: Python 代码
            
        Returns:
            list: 检测到的第三方包列表
        """
        import re
        
        # 标准库和内置模块
        stdlib = {
            "os", "sys", "re", "json", "datetime", "time", "math",
            "random", "collections", "itertools", "functools",
            " pathlib", "typing", "abc", "copy", "enum", "struct",
            "logging", "warnings", "threading", "multiprocessing",
            "subprocess", "socket", "urllib", "http", "email",
            "html", "xml", "zipfile", "tarfile", "gzip",
            "hashlib", "hmac", "secrets", "ssl", "cryptography"
        }
        
        # 正则匹配 import 语句
        patterns = [
            r'^import\s+(\w+)',
            r'^from\s+(\w+)\s+import',
        ]
        
        packages = set()
        
        for line in code.splitlines():
            line = line.strip()
            
            for pattern in patterns:
                match = re.match(pattern, line)
                if match:
                    module = match.group(1)
                    if module not in stdlib:
                        packages.add(module)
        
        return sorted(list(packages))
    
    def install_from_code(self, code: str) -> Dict[str, Any]:
        """
        从代码分析并安装依赖
        
        Args:
            code: Python 代码
            
        Returns:
            dict: 安装结果
        """
        packages = self.analyze_imports(code)
        
        if not packages:
            return {
                "status": "no_dependencies",
                "message": "未检测到第三方依赖"
            }
        
        logger.info(f"检测到 {len(packages)} 个第三方依赖: {packages}")
        
        return self.install_packages(packages)


# 全局实例
_dependency_installer: Optional[DependencyInstaller] = None


def get_dependency_installer() -> DependencyInstaller:
    """获取全局依赖安装器实例"""
    global _dependency_installer
    if _dependency_installer is None:
        _dependency_installer = DependencyInstaller()
    return _dependency_installer
