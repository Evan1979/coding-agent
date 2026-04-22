"""
LangGraph 状态机定义
核心逻辑编排：Planner -> Cutter -> Coder -> Reviewer -> Executor
"""
import logging
from typing import Literal
from langgraph.graph import StateGraph, END

from .state import AgentState, create_initial_state, update_state

logger = logging.getLogger(__name__)


def create_coding_agent_graph():
    """
    创建编码 Agent 状态图
    
    图结构:
    START -> Planner -> Cutter -> Coder -> Reviewer -> Executor -> END
                    ^                      |
                    |______________________|
                    (Self-Correction Loop)
    
    Returns:
        StateGraph: 配置好的状态图
    """
    # 创建图
    graph = StateGraph(AgentState)
    
    # 添加节点
    graph.add_node("planner", planner_node)
    graph.add_node("cutter", cutter_node)
    graph.add_node("coder", coder_node)
    graph.add_node("reviewer", reviewer_node)
    graph.add_node("executor", executor_node)
    
    # 设置入口点
    graph.set_entry_point("planner")
    
    # 添加边
    graph.add_edge("planner", "cutter")
    graph.add_edge("cutter", "coder")
    graph.add_edge("coder", "reviewer")
    graph.add_edge("reviewer", "executor")
    
    # 条件边 - 自愈循环
    graph.add_conditional_edges(
        "executor",
        should_continue,
        {
            "retry": "coder",      # 重试编码
            "replan": "planner",   # 重新规划
            "finish": END          # 完成
        }
    )
    
    return graph.compile()


def should_continue(state: AgentState) -> Literal["retry", "replan", "finish"]:
    """
    条件边判断 - 执行器完成后的路由逻辑
    
    Args:
        state: 当前状态
        
    Returns:
        str: 下一节点标识
    """
    test_errors = state.get("test_errors")
    retry_count = state.get("retry_count", 0)
    max_retries = state.get("max_retries", 3)
    
    logger.info(f"Executor 完成: retry_count={retry_count}, has_errors={test_errors is not None}")
    
    if test_errors:
        if retry_count < max_retries:
            # 有错误但还有重试次数 -> 重试编码
            logger.info(f"进入重试循环: {retry_count + 1}/{max_retries}")
            return "retry"
        else:
            # 超过最大重试次数 -> 重新规划
            logger.warning("超过最大重试次数，进入重新规划")
            return "replan"
    else:
        # 无错误 -> 检查是否所有任务完成
        completed = state.get("completed_tasks", [])
        plan = state.get("task_plan", {})
        total_steps = len(plan.get("steps", []))
        
        if len(completed) >= total_steps:
            logger.info("所有任务完成，流程结束")
            return "finish"
        else:
            # 继续下一个任务 -> 返回 coder
            logger.info(f"任务 {len(completed) + 1}/{total_steps}，继续编码")
            return "retry"


# ==================== 节点实现 ====================

def planner_node(state: AgentState) -> AgentState:
    """
    Planner 节点 - 生成实现计划
    
    调用字节方舟编码模型，将用户需求转化为结构化步骤
    """
    logger.info("=== Planner 节点 ===")
    
    from .client import get_client
    
    task = state.get("task_description", "")
    client = get_client()
    
    # 调用规划提示词
    result = client.chat_with_planning_prompt(
        user_message=task,
        task="planning"
    )
    
    logger.info(f"生成计划: {result.get('title', 'Untitled')}")
    
    # 更新状态
    state = update_state(
        state,
        task_plan=result,
        retry_count=0,  # 重置重试计数
        current_task="planning"
    )
    
    return state


def cutter_node(state: AgentState) -> AgentState:
    """
    Cutter 节点 - 任务切割
    
    根据 Plan 将大任务拆分为具体的子任务/文件
    """
    logger.info("=== Cutter 节点 ===")
    
    plan = state.get("task_plan", {})
    steps = plan.get("steps", [])
    
    logger.info(f"切割任务为 {len(steps)} 个子任务")
    
    for i, step in enumerate(steps):
        logger.info(f"  子任务 {i+1}: {step.get('description')}")
    
    state = update_state(
        state,
        current_task="cutter"
    )
    
    return state


def coder_node(state: AgentState) -> AgentState:
    """
    Coder 节点 - 编写代码
    
    针对当前子任务编写代码，利用 Coding Plan 模型的 long context
    """
    logger.info("=== Coder 节点 ===")
    
    from .client import get_client
    
    plan = state.get("task_plan", {})
    completed = state.get("completed_tasks", [])
    current_task_idx = len(completed)
    
    steps = plan.get("steps", [])
    if current_task_idx >= len(steps):
        logger.warning("没有更多任务需要编码")
        return state
    
    current_step = steps[current_task_idx]
    current_task_desc = current_step.get("description", "")
    file_path = current_step.get("file", "output.py")
    
    logger.info(f"正在编码任务: {current_task_desc}")
    
    # 构建上下文
    context = {
        "current_task": current_task_desc,
        "file_path": file_path,
        "all_steps": str(plan.get("steps", [])),
        "current_step_index": current_task_idx + 1,
        "total_steps": len(steps)
    }
    
    client = get_client()
    
    # 调用编码提示词
    result = client.chat_with_planning_prompt(
        user_message=f"请为以下任务编写代码:\n{current_task_desc}",
        task="coding",
        context=context
    )
    
    code = result.get("raw_response", "")
    
    logger.info(f"生成代码长度: {len(code)} 字符")
    
    state = update_state(
        state,
        code_solution=code,
        current_task=f"coding:{current_task_desc}",
        retry_count=0  # 重置重试计数
    )
    
    return state


def reviewer_node(state: AgentState) -> AgentState:
    """
    Reviewer 节点 - 代码审查
    
    静态检查代码逻辑、安全隐患
    """
    logger.info("=== Reviewer 节点 ===")
    
    from .client import get_client
    
    code = state.get("code_solution", "")
    
    client = get_client()
    
    # 调用审查提示词
    result = client.chat_with_planning_prompt(
        user_message=f"请审查以下代码:\n```python\n{code}\n```",
        task="review"
    )
    
    status = result.get("status", "UNKNOWN")
    issues = result.get("issues", [])
    
    logger.info(f"审查结果: {status}")
    if issues:
        for issue in issues:
            logger.warning(f"  问题: {issue}")
    
    state = update_state(
        state,
        current_task="reviewer",
        review_result=result
    )
    
    return state


def executor_node(state: AgentState) -> AgentState:
    """
    Executor 节点 - 执行代码
    
    在沙箱中执行代码/测试用例，并捕获输出
    """
    logger.info("=== Executor 节点 ===")
    
    code = state.get("code_solution", "")
    test_errors = None
    
    try:
        # 使用 subprocess 执行代码
        import subprocess
        import sys
        
        # 创建临时文件执行
        result = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True,
            text=True,
            timeout=30,
            env={"PATH": "/usr/bin:/bin"}  # 限制环境变量
        )
        
        output = result.stdout
        error = result.stderr
        
        logger.info(f"执行输出: {output[:200]}...")
        
        if result.returncode != 0:
            test_errors = error
            logger.warning(f"执行错误: {error[:200]}")
        
        state = update_state(
            state,
            test_errors=test_errors,
            current_task="executor"
        )
        
    except subprocess.TimeoutExpired:
        test_errors = "执行超时 (30秒)"
        logger.error(test_errors)
        state = update_state(
            state,
            test_errors=test_errors
        )
    except Exception as e:
        test_errors = str(e)
        logger.error(f"执行异常: {e}")
        state = update_state(
            state,
            test_errors=test_errors
        )
    
    # 增加重试计数
    retry_count = state.get("retry_count", 0) + 1
    state["retry_count"] = retry_count
    
    return state


# ==================== 运行入口 ====================

def run_agent(task_description: str, session_id: str = None) -> AgentState:
    """
    运行编码 Agent
    
    Args:
        task_description: 用户需求描述
        session_id: 会话 ID
        
    Returns:
        AgentState: 最终状态
    """
    # 创建初始状态
    initial_state = create_initial_state(task_description, session_id)
    
    # 创建并运行图
    graph = create_coding_agent_graph()
    
    # 执行
    final_state = graph.invoke(initial_state)
    
    logger.info("=== Agent 运行完成 ===")
    logger.info(f"完成的任务: {len(final_state.get('completed_tasks', []))}")
    logger.info(f"总 Token 消耗: {final_state.get('token_usage', 0)}")
    
    return final_state


# 导出
__all__ = [
    "create_coding_agent_graph",
    "run_agent",
    "AgentState",
    "create_initial_state",
    "update_state"
]
