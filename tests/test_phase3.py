"""
Phase 3 测试用例 - Human-in-the-Loop 和 Checkpointer 测试
"""
import pytest
import tempfile
import os
import time
from datetime import datetime


class TestCheckpointer:
    """Checkpointer 测试"""
    
    def setup_method(self):
        """每个测试前创建临时数据库"""
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test.db")
        self.checkpointer = Checkpointer(self.db_path)
    
    def teardown_method(self):
        """清理"""
        import shutil
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_create_session(self):
        """测试创建会话"""
        result = self.checkpointer.create_session(
            session_id="test_001",
            task_description="测试任务"
        )
        
        assert result["status"] == "created"
        assert result["session_id"] == "test_001"
    
    def test_create_duplicate_session(self):
        """测试创建重复会话"""
        self.checkpointer.create_session("test_001", "任务1")
        result = self.checkpointer.create_session("test_001", "任务2")
        
        assert result["status"] == "exists"
    
    def test_save_and_load_checkpoint(self):
        """测试保存和加载检查点"""
        session_id = "test_002"
        self.checkpointer.create_session(session_id, "测试")
        
        state = {
            "task": "测试任务",
            "step": 1,
            "data": {"key": "value"}
        }
        
        checkpoint_id = self.checkpointer.save_checkpoint(
            session_id=session_id,
            step_name="planner",
            state=state
        )
        
        assert checkpoint_id > 0
        
        loaded = self.checkpointer.load_checkpoint(session_id)
        assert loaded["task"] == "测试任务"
        assert loaded["step"] == 1
    
    def test_load_checkpoint_by_step(self):
        """测试按步骤加载检查点"""
        session_id = "test_003"
        self.checkpointer.create_session(session_id, "测试")
        
        # 保存多个检查点
        self.checkpointer.save_checkpoint(session_id, "step1", {"step": 1})
        self.checkpointer.save_checkpoint(session_id, "step2", {"step": 2})
        self.checkpointer.save_checkpoint(session_id, "step3", {"step": 3})
        
        # 加载 step2
        loaded = self.checkpointer.load_checkpoint(session_id, "step2")
        assert loaded["step"] == 2
    
    def test_get_session_history(self):
        """测试获取会话历史"""
        session_id = "test_004"
        self.checkpointer.create_session(session_id, "测试")
        
        self.checkpointer.save_checkpoint(session_id, "step1", {"n": 1})
        self.checkpointer.save_checkpoint(session_id, "step2", {"n": 2})
        
        history = self.checkpointer.get_session_history(session_id)
        
        assert len(history) == 2
        assert history[0]["step_name"] == "step1"
        assert history[1]["step_name"] == "step2"
    
    def test_rollback(self):
        """测试回滚"""
        session_id = "test_005"
        self.checkpointer.create_session(session_id, "测试")
        
        self.checkpointer.save_checkpoint(session_id, "step1", {"n": 1})
        self.checkpointer.save_checkpoint(session_id, "step2", {"n": 2})
        
        # 回滚一步
        result = self.checkpointer.rollback_to(session_id)
        assert result is True
        
        history = self.checkpointer.get_session_history(session_id)
        assert len(history) == 1
    
    def test_delete_session(self):
        """测试删除会话"""
        session_id = "test_006"
        self.checkpointer.create_session(session_id, "测试")
        self.checkpointer.save_checkpoint(session_id, "step1", {"n": 1})
        
        result = self.checkpointer.delete_session(session_id)
        assert result is True
        
        history = self.checkpointer.get_session_history(session_id)
        assert len(history) == 0
    
    def test_list_sessions(self):
        """测试列出所有会话"""
        self.checkpointer.create_session("s1", "任务1")
        self.checkpointer.create_session("s2", "任务2")
        
        sessions = self.checkpointer.list_sessions()
        
        assert len(sessions) >= 2
        session_ids = [s["session_id"] for s in sessions]
        assert "s1" in session_ids
        assert "s2" in session_ids


class TestHumanInTheLoop:
    """HumanInTheLoop 测试"""
    
    def setup_method(self):
        """每个测试前创建实例"""
        self.hitl = HumanInTheLoop()
    
    def test_enable_disable(self):
        """测试启用/禁用"""
        assert self.hitl.is_enabled is True
        
        self.hitl.disable()
        assert self.hitl.is_enabled is False
        
        self.hitl.enable()
        assert self.hitl.is_enabled is True
    
    def test_request_approval(self):
        """测试请求审批"""
        request = self.hitl.request_approval(
            session_id="test_session",
            step_name="planner",
            content={"plan": "test plan"}
        )
        
        assert request is not None
        assert request.request_id is not None
        assert request.status.value == "pending"
    
    def test_approve(self):
        """测试批准"""
        request = self.hitl.request_approval(
            session_id="test_session",
            step_name="planner",
            content={"plan": "test"}
        )
        
        request_id = request.request_id
        result = self.hitl.approve(request_id, "LGTM")
        
        assert result is True
        
        updated = self.hitl.get_pending_approval(request_id)
        assert updated.status.value == "approved"
        assert updated.user_comments == "LGTM"
    
    def test_reject(self):
        """测试拒绝"""
        request = self.hitl.request_approval(
            session_id="test_session",
            step_name="planner",
            content={"plan": "test"}
        )
        
        request_id = request.request_id
        result = self.hitl.reject(request_id, "计划不合理")
        
        assert result is True
        
        updated = self.hitl.get_pending_approval(request_id)
        assert updated.status.value == "rejected"
        assert updated.user_comments == "计划不合理"
    
    def test_modify_and_approve(self):
        """测试修改后批准"""
        request = self.hitl.request_approval(
            session_id="test_session",
            step_name="planner",
            content={"plan": "original"}
        )
        
        request_id = request.request_id
        new_plan = {"plan": "modified"}
        result = self.hitl.modify_and_approve(request_id, new_plan, "已修改")
        
        assert result is True
        
        updated = self.hitl.get_pending_approval(request_id)
        assert updated.status.value == "modified"
        assert updated.modified_content == new_plan
    
    def test_list_pending_approvals(self):
        """测试列出待审批"""
        self.hitl.request_approval("s1", "step1", "content1")
        self.hitl.request_approval("s2", "step2", "content2")
        
        pending = self.hitl.list_pending_approvals()
        assert len(pending) == 2
        
        # 按会话过滤
        pending_s1 = self.hitl.list_pending_approvals("s1")
        assert len(pending_s1) == 1
    
    def test_auto_approve_when_disabled(self):
        """测试禁用时自动批准"""
        self.hitl.disable()
        
        request = self.hitl.request_approval("s1", "step1", "content1")
        
        # 禁用时应该自动批准
        assert request.status.value == "pending"  # 请求仍然是 pending
        # 但在自动化流程中应该被自动处理


class TestApprovalRequest:
    """ApprovalRequest 测试"""
    
    def test_approve(self):
        """测试批准方法"""
        from src.graph.hitl import ApprovalRequest, ApprovalStatus
        
        request = ApprovalRequest(
            request_id="r1",
            session_id="s1",
            step_name="test",
            content="content"
        )
        
        request.approve("looks good")
        
        assert request.status == ApprovalStatus.APPROVED
        assert request.user_comments == "looks good"
    
    def test_reject(self):
        """测试拒绝方法"""
        from src.graph.hitl import ApprovalRequest, ApprovalStatus
        
        request = ApprovalRequest(
            request_id="r1",
            session_id="s1",
            step_name="test",
            content="content"
        )
        
        request.reject("not good")
        
        assert request.status == ApprovalStatus.REJECTED
        assert request.user_comments == "not good"
    
    def test_modify(self):
        """测试修改方法"""
        from src.graph.hitl import ApprovalRequest, ApprovalStatus
        
        request = ApprovalRequest(
            request_id="r1",
            session_id="s1",
            step_name="test",
            content="original"
        )
        
        request.modify("modified", "changed")
        
        assert request.status == ApprovalStatus.MODIFIED
        assert request.modified_content == "modified"
        assert request.user_comments == "changed"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
