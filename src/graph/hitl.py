"""
人机交互模块
支持关键断点暂停、用户确认、计划修改
"""
import logging
from enum import Enum
from typing import Optional, Dict, Any, Callable, List
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


class ApprovalStatus(Enum):
    """审批状态"""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    MODIFIED = "modified"


@dataclass
class ApprovalRequest:
    """审批请求"""
    request_id: str
    session_id: str
    step_name: str
    content: Any  # 展示给用户的内容
    status: ApprovalStatus = ApprovalStatus.PENDING
    user_comments: Optional[str] = None
    modified_content: Optional[Any] = None
    created_at: str = ""
    
    def approve(self, comments: str = None):
        """批准"""
        self.status = ApprovalStatus.APPROVED
        self.user_comments = comments
    
    def reject(self, reason: str):
        """拒绝"""
        self.status = ApprovalStatus.REJECTED
        self.user_comments = reason
    
    def modify(self, new_content: Any, comments: str = None):
        """修改后批准"""
        self.status = ApprovalStatus.MODIFIED
        self.modified_content = new_content
        self.user_comments = comments


class HumanInTheLoop:
    """
    人机交互控制器
    
    支持:
    - 关键断点暂停
    - 计划审批
    - 用户修改
    - 状态回溯
    """
    
    def __init__(self, checkpointer=None):
        self.checkpointer = checkpointer
        self._pending_approvals: Dict[str, ApprovalRequest] = {}
        self._callbacks: Dict[str, Callable] = {}
        self._enabled = True
    
    def enable(self):
        """启用人机交互"""
        self._enabled = True
        logger.info("Human-in-the-loop 已启用")
    
    def disable(self):
        """禁用人机交互 (自动化模式)"""
        self._enabled = False
        logger.info("Human-in-the-loop 已禁用")
    
    @property
    def is_enabled(self) -> bool:
        """是否启用"""
        return self._enabled
    
    def request_approval(
        self,
        session_id: str,
        step_name: str,
        content: Any,
        callback: Optional[Callable] = None
    ) -> ApprovalRequest:
        """
        请求用户审批
        
        Args:
            session_id: 会话 ID
            step_name: 步骤名称
            content: 需要审批的内容
            callback: 审批完成后的回调函数
            
        Returns:
            ApprovalRequest: 审批请求对象
        """
        import uuid
        from datetime import datetime
        
        request = ApprovalRequest(
            request_id=str(uuid.uuid4())[:8],
            session_id=session_id,
            step_name=step_name,
            content=content,
            created_at=datetime.now().isoformat()
        )
        
        self._pending_approvals[request.request_id] = request
        
        if callback:
            self._callbacks[request.request_id] = callback
        
        logger.info(f"审批请求: {request.request_id} - {step_name}")
        
        if self._enabled:
            # 在自动化模式下，可能需要暂停等待
            # 这里记录请求，实际暂停由调用方控制
            pass
        
        return request
    
    def get_pending_approval(self, request_id: str) -> Optional[ApprovalRequest]:
        """获取待审批请求"""
        return self._pending_approvals.get(request_id)
    
    def list_pending_approvals(self, session_id: str = None) -> List[ApprovalRequest]:
        """列出待审批请求"""
        approvals = list(self._pending_approvals.values())
        
        if session_id:
            approvals = [a for a in approvals if a.session_id == session_id]
        
        return [a for a in approvals if a.status == ApprovalStatus.PENDING]
    
    def approve(
        self,
        request_id: str,
        comments: str = None
    ) -> bool:
        """
        批准请求
        
        Args:
            request_id: 请求 ID
            comments: 用户评论
            
        Returns:
            bool: 是否成功
        """
        request = self._pending_approvals.get(request_id)
        
        if not request:
            logger.warning(f"审批请求不存在: {request_id}")
            return False
        
        request.approve(comments)
        
        # 调用回调
        callback = self._callbacks.pop(request_id, None)
        if callback:
            callback(request)
        
        logger.info(f"审批通过: {request_id}")
        return True
    
    def reject(
        self,
        request_id: str,
        reason: str
    ) -> bool:
        """
        拒绝请求
        
        Args:
            request_id: 请求 ID
            reason: 拒绝原因
            
        Returns:
            bool: 是否成功
        """
        request = self._pending_approvals.get(request_id)
        
        if not request:
            logger.warning(f"审批请求不存在: {request_id}")
            return False
        
        request.reject(reason)
        
        # 调用回调
        callback = self._callbacks.pop(request_id, None)
        if callback:
            callback(request)
        
        logger.info(f"审批拒绝: {request_id} - {reason}")
        return True
    
    def modify_and_approve(
        self,
        request_id: str,
        new_content: Any,
        comments: str = None
    ) -> bool:
        """
        修改内容后批准
        
        Args:
            request_id: 请求 ID
            new_content: 修改后的内容
            comments: 用户评论
            
        Returns:
            bool: 是否成功
        """
        request = self._pending_approvals.get(request_id)
        
        if not request:
            logger.warning(f"审批请求不存在: {request_id}")
            return False
        
        request.modify(new_content, comments)
        
        # 调用回调
        callback = self._callbacks.pop(request_id, None)
        if callback:
            callback(request)
        
        logger.info(f"审批修改通过: {request_id}")
        return True
    
    def wait_for_approval(
        self,
        request_id: str,
        timeout: int = None
    ) -> ApprovalRequest:
        """
        等待用户审批 (阻塞)
        
        Args:
            request_id: 请求 ID
            timeout: 超时时间(秒)
            
        Returns:
            ApprovalRequest: 审批结果
            
        Raises:
            TimeoutError: 等待超时
        """
        import time
        
        start_time = time.time()
        
        while True:
            request = self._pending_approvals.get(request_id)
            
            if not request or request.status != ApprovalStatus.PENDING:
                return request
            
            if timeout and (time.time() - start_time) > timeout:
                raise TimeoutError(f"等待审批超时: {request_id}")
            
            time.sleep(0.5)
    
    def handle_plan_approval(
        self,
        session_id: str,
        plan: Dict[str, Any],
        on_approved: Callable = None,
        on_rejected: Callable = None
    ) -> Dict[str, Any]:
        """
        处理计划审批流程
        
        Args:
            session_id: 会话 ID
            plan: 生成的计划
            on_approved: 批准后的回调
            on_rejected: 拒绝后的回调
            
        Returns:
            dict: 处理结果
        """
        request = self.request_approval(
            session_id=session_id,
            step_name="planner",
            content=plan,
            callback=on_approved
        )
        
        if not self._enabled:
            # 自动化模式：自动批准
            self.approve(request.request_id)
            return {
                "status": "auto_approved",
                "plan": plan
            }
        
        return {
            "status": "pending_approval",
            "request_id": request.request_id,
            "plan": plan
        }
    
    def register_approval_callback(
        self,
        step_name: str,
        callback: Callable
    ):
        """
        注册审批回调
        
        Args:
            step_name: 步骤名称
            callback: 回调函数
        """
        self._callbacks[f"step_{step_name}"] = callback


# 全局实例
_hitl: Optional[HumanInTheLoop] = None


def get_hitl() -> HumanInTheLoop:
    """获取全局人机交互控制器"""
    global _hitl
    if _hitl is None:
        _hitl = HumanInTheLoop()
    return _hitl
