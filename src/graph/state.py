"""
状态定义 - LangGraph Agent 的全局状态
使用 TypedDict 定义状态模式
"""
from typing import TypedDict, List, Optional, Dict, Any
from datetime import datetime


class AgentState(TypedDict, total=False):
    """
    Agent 主状态定义
    
    Attributes:
        messages: 对话历史列表
        task_description: 用户原始需求描述
        task_plan: 编码计划模型生成的结构化步骤
        current_task: 当前正在执行的任务
        completed_tasks: 已完成的任务列表
        code_solution: 当前生成的代码块
        test_errors: 测试运行后的错误信息
        retry_count: 当前节点重试次数
        token_usage: Token 消耗统计
        session_id: 会话 ID
        created_at: 创建时间
        updated_at: 最后更新时间
    """
    # 对话历史
    messages: List[Dict[str, Any]]
    
    # 任务相关
    task_description: str
    task_plan: Optional[Dict[str, Any]]
    current_task: Optional[str]
    completed_tasks: List[str]
    
    # 代码相关
    code_solution: str
    test_errors: Optional[str]
    
    # 流程控制
    retry_count: int
    max_retries: int
    
    # 资源统计
    token_usage: int
    
    # 会话信息
    session_id: str
    created_at: str
    updated_at: str


class PlanningState(TypedDict, total=False):
    """规划阶段状态"""
    user_requirement: str
    generated_plan: Optional[Dict[str, Any]]
    plan_approved: bool
    plan_revision_notes: Optional[str]


class CodingState(TypedDict, total=False):
    """编码阶段状态"""
    current_subtask: str
    generated_code: str
    file_path: Optional[str]
    review_result: Optional[str]


class ExecutionState(TypedDict, total=False):
    """执行阶段状态"""
    execution_output: Optional[str]
    execution_error: Optional[str]
    test_results: Optional[Dict[str, Any]]


def create_initial_state(
    task_description: str,
    session_id: Optional[str] = None
) -> AgentState:
    """
    创建初始状态
    
    Args:
        task_description: 用户需求描述
        session_id: 会话 ID
        
    Returns:
        AgentState: 初始状态字典
    """
    from datetime import datetime
    
    now = datetime.now().isoformat()
    
    return AgentState(
        messages=[],
        task_description=task_description,
        task_plan=None,
        current_task=None,
        completed_tasks=[],
        code_solution="",
        test_errors=None,
        retry_count=0,
        max_retries=3,
        token_usage=0,
        session_id=session_id or f"session_{int(datetime.now().timestamp())}",
        created_at=now,
        updated_at=now
    )


def update_state(state: AgentState, **kwargs) -> AgentState:
    """
    更新状态
    
    Args:
        state: 当前状态
        **kwargs: 要更新的键值对
        
    Returns:
        AgentState: 更新后的状态
    """
    from datetime import datetime
    
    state.update(kwargs)
    state["updated_at"] = datetime.now().isoformat()
    return state
