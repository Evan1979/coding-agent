"""
FastAPI 服务入口
提供 REST API 接口
"""
import os
import sys
import logging
from typing import Optional, List, Dict, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from datetime import datetime

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 添加 src 路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))


# ==================== Pydantic 模型 ====================

class ChatRequest(BaseModel):
    """对话请求"""
    message: str = Field(..., description="用户消息")
    session_id: Optional[str] = Field(None, description="会话 ID")
    system_prompt: Optional[str] = Field(None, description="系统提示词")
    enable_hitl: bool = Field(True, description="是否启用人机交互")


class ChatResponse(BaseModel):
    """对话响应"""
    session_id: str
    message: str
    status: str
    metadata: Optional[Dict[str, Any]] = None


class ApprovalRequest(BaseModel):
    """审批请求"""
    request_id: str = Field(..., description="审批请求 ID")
    action: str = Field(..., description="操作: approve, reject, modify")
    comments: Optional[str] = Field(None, description="评论")
    modified_content: Optional[Any] = Field(None, description="修改后的内容")


class ApprovalResponse(BaseModel):
    """审批响应"""
    status: str
    request_id: str
    message: str


class SessionInfo(BaseModel):
    """会话信息"""
    session_id: str
    created_at: str
    updated_at: str
    task_description: Optional[str] = None
    status: str


class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str
    version: str
    timestamp: str


# ==================== 应用启动 ====================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期"""
    logger.info("Coding Agent API 启动")
    yield
    logger.info("Coding Agent API 关闭")


# 创建应用
app = FastAPI(
    title="Coding Agent API",
    description="基于 LangGraph 和字节方舟的智能编程助手 API",
    version="0.1.0",
    lifespan=lifespan
)

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================== API 端点 ====================

@app.get("/", tags=["root"])
async def root():
    """根路径"""
    return {
        "service": "Coding Agent API",
        "version": "0.1.0",
        "docs": "/docs"
    }


@app.get("/health", response_model=HealthResponse, tags=["system"])
async def health():
    """健康检查"""
    return {
        "status": "UP",
        "version": "0.1.0",
        "timestamp": datetime.now().isoformat()
    }


@app.post("/api/v1/chat", response_model=ChatResponse, tags=["chat"])
async def chat(request: ChatRequest, background_tasks: BackgroundTasks):
    """
    对话接口
    
    发送消息并获取 AI 响应
    """
    from src.graph import run_agent, get_hitl, get_client
    
    try:
        # 获取组件
        hitl = get_hitl()
        client = get_client()
        
        # 禁用人机交互检查
        if not request.enable_hitl:
            hitl.disable()
        
        # 运行 Agent
        result = run_agent(request.message, request.session_id)
        
        return ChatResponse(
            session_id=result.get("session_id", ""),
            message=result.get("code_solution", ""),
            status="success",
            metadata={
                "completed_tasks": result.get("completed_tasks", []),
                "token_usage": client.total_tokens
            }
        )
        
    except Exception as e:
        logger.error(f"对话失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/chat/stream", tags=["chat"])
async def chat_stream(message: str, session_id: Optional[str] = None):
    """
    流式对话接口 (SSE)
    
    返回 Server-Sent Events 流
    """
    from src.graph import run_agent
    
    async def generate():
        try:
            result = run_agent(message, session_id)
            
            # 发送完成事件
            yield f"event: done\ndata: {result.get('code_solution', '')}\n\n"
            
        except Exception as e:
            yield f"event: error\ndata: {str(e)}\n\n"
    
    return generate()


@app.get("/api/v1/sessions", response_model=List[SessionInfo], tags=["session"])
async def list_sessions():
    """列出所有会话"""
    from src.graph import get_checkpointer
    
    try:
        checkpointer = get_checkpointer()
        sessions = checkpointer.list_sessions()
        return sessions
    except Exception as e:
        logger.error(f"获取会话列表失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/sessions/{session_id}", response_model=SessionInfo, tags=["session"])
async def get_session(session_id: str):
    """获取会话详情"""
    from src.graph import get_checkpointer
    
    checkpointer = get_checkpointer()
    history = checkpointer.get_session_history(session_id)
    
    if not history:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    return {
        "session_id": session_id,
        "created_at": history[0]["created_at"] if history else "",
        "updated_at": history[-1]["created_at"] if history else "",
        "status": "active"
    }


@app.delete("/api/v1/sessions/{session_id}", tags=["session"])
async def delete_session(session_id: str):
    """删除会话"""
    from src.graph import get_checkpointer
    
    checkpointer = get_checkpointer()
    success = checkpointer.delete_session(session_id)
    
    if success:
        return {"status": "success", "message": "会话已删除"}
    else:
        raise HTTPException(status_code=404, detail="会话不存在")


@app.get("/api/v1/sessions/{session_id}/history", tags=["session"])
async def get_session_history(session_id: str):
    """获取会话历史"""
    from src.graph import get_checkpointer
    
    checkpointer = get_checkpointer()
    history = checkpointer.get_session_history(session_id)
    
    if not history:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    return {"session_id": session_id, "history": history}


# ==================== 审批接口 ====================

@app.post("/api/v1/approvals", response_model=ApprovalResponse, tags=["approval"])
async def create_approval(
    session_id: str,
    step_name: str,
    content: Any
):
    """创建审批请求"""
    from src.graph import get_hitl
    
    hitl = get_hitl()
    
    request = hitl.request_approval(
        session_id=session_id,
        step_name=step_name,
        content=content
    )
    
    return ApprovalResponse(
        status="pending",
        request_id=request.request_id,
        message="审批请求已创建"
    )


@app.get("/api/v1/approvals", response_model=List[Dict], tags=["approval"])
async def list_approvals(session_id: Optional[str] = None):
    """列出待审批请求"""
    from src.graph import get_hitl
    
    hitl = get_hitl()
    approvals = hitl.list_pending_approvals(session_id)
    
    return [
        {
            "request_id": a.request_id,
            "session_id": a.session_id,
            "step_name": a.step_name,
            "status": a.status.value,
            "created_at": a.created_at
        }
        for a in approvals
    ]


@app.post("/api/v1/approvals/{request_id}", response_model=ApprovalResponse, tags=["approval"])
async def handle_approval(request_id: str, approval: ApprovalRequest):
    """处理审批请求"""
    from src.graph import get_hitl
    
    hitl = get_hitl()
    
    if approval.action == "approve":
        hitl.approve(request_id, approval.comments)
        message = "已批准"
    elif approval.action == "reject":
        hitl.reject(request_id, approval.comments or "拒绝")
        message = "已拒绝"
    elif approval.action == "modify":
        hitl.modify_and_approve(request_id, approval.modified_content, approval.comments)
        message = "已修改并批准"
    else:
        raise HTTPException(status_code=400, detail="无效的操作")
    
    return ApprovalResponse(
        status="processed",
        request_id=request_id,
        message=message
    )


# ==================== 工具接口 ====================

@app.post("/api/v1/tools/execute", tags=["tools"])
async def execute_code(code: str, timeout: int = 30):
    """执行代码"""
    from src.graph.security import get_sandbox_executor, get_security_checker
    
    # 安全检查
    checker = get_security_checker()
    check_result = checker.check_code(code)
    
    if not check_result["safe"]:
        raise HTTPException(
            status_code=400,
            detail=f"代码包含敏感信息: {check_result['issues']}"
        )
    
    # 执行
    executor = get_sandbox_executor()
    result = executor.execute(code, timeout=timeout)
    
    # 遮蔽敏感输出
    if result.get("stdout"):
        result["stdout"] = checker.mask_sensitive_in_output(result["stdout"])
    
    return result


@app.post("/api/v1/tools/analyze-deps", tags=["tools"])
async def analyze_dependencies(code: str):
    """分析代码依赖"""
    from src.tools import get_dependency_installer
    
    installer = get_dependency_installer()
    packages = installer.analyze_imports(code)
    
    return {
        "packages": packages,
        "to_install": [p for p in packages if not installer.check_package(p)]
    }


# ==================== 主程序 ====================

def main():
    """运行服务器"""
    import uvicorn
    
    port = int(os.getenv("PORT", "8080"))
    host = os.getenv("HOST", "0.0.0.0")
    
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()
