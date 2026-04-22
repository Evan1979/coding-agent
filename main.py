#!/usr/bin/env python3
"""
Coding Agent 主入口
基于 LangGraph 和字节方舟的智能编程助手

用法:
    python main.py "帮我写一个快速排序算法"
    python main.py --interactive
"""
import argparse
import logging
import sys
from typing import Optional

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


def setup_python_path():
    """设置 Python 路径"""
    import os
    current_dir = os.path.dirname(os.path.abspath(__file__))
    src_dir = os.path.join(current_dir, "src")
    if src_dir not in sys.path:
        sys.path.insert(0, src_dir)


def run_task(task: str, session_id: Optional[str] = None) -> dict:
    """
    运行编码任务
    
    Args:
        task: 用户需求描述
        session_id: 会话 ID
        
    Returns:
        dict: 执行结果
    """
    logger.info(f"开始执行任务: {task[:50]}...")
    
    try:
        from src.graph import run_agent
        
        result = run_agent(task, session_id)
        
        logger.info("=" * 50)
        logger.info("执行完成!")
        logger.info(f"完成的任务数: {len(result.get('completed_tasks', []))}")
        logger.info(f"Token 消耗: {result.get('token_usage', 0)}")
        logger.info("=" * 50)
        
        return {
            "status": "success",
            "result": result
        }
        
    except Exception as e:
        logger.error(f"执行失败: {e}", exc_info=True)
        return {
            "status": "error",
            "error": str(e)
        }


def interactive_mode():
    """交互模式"""
    print("=" * 50)
    print("Coding Agent - 交互模式")
    print("输入你的编程需求，或输入 'quit' 退出")
    print("=" * 50)
    
    from datetime import datetime
    
    session_id = f"session_{int(datetime.now().timestamp())}"
    
    while True:
        try:
            task = input("\n> ").strip()
            
            if task.lower() in ['quit', 'exit', 'q']:
                print("再见!")
                break
            
            if not task:
                continue
            
            result = run_task(task, session_id)
            
            if result["status"] == "success":
                state = result["result"]
                print("\n" + "=" * 50)
                print("生成的代码:")
                print("-" * 50)
                print(state.get("code_solution", "无"))
                print("=" * 50)
            else:
                print(f"\n错误: {result.get('error')}")
                
        except KeyboardInterrupt:
            print("\n再见!")
            break
        except Exception as e:
            print(f"\n发生错误: {e}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="Coding Agent - 基于 LangGraph 和字节方舟的智能编程助手"
    )
    
    parser.add_argument(
        "task",
        nargs="?",
        help="编程任务描述"
    )
    parser.add_argument(
        "-i", "--interactive",
        action="store_true",
        help="进入交互模式"
    )
    parser.add_argument(
        "-s", "--session",
        type=str,
        help="会话 ID"
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="详细输出"
    )
    
    args = parser.parse_args()
    
    # 设置日志级别
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # 设置 Python 路径
    setup_python_path()
    
    # 交互模式
    if args.interactive or not args.task:
        interactive_mode()
    else:
        # 单任务模式
        result = run_task(args.task, args.session)
        
        if result["status"] == "success":
            state = result["result"]
            print("\n" + "=" * 50)
            print("生成的代码:")
            print("-" * 50)
            print(state.get("code_solution", "无"))
            print("=" * 50)
            
            if state.get("test_errors"):
                print("\n执行错误:")
                print(state["test_errors"])
        else:
            print(f"\n错误: {result.get('error')}")
            sys.exit(1)


if __name__ == "__main__":
    main()
