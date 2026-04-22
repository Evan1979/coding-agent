# Coding Agent - 智能编程助手

基于 **LangGraph** 和 **字节方舟 (Volcengine)** 模型的智能编程 Agent。

## 项目愿景

利用字节方舟 **Doubao-Coding-Pro** 模型的逻辑规划能力，结合 **LangGraph** 的循环状态管理，构建一个能自主完成"需求分析 -> 方案设计 -> 代码编写 -> 单元测试 -> 报错自愈"全流程的闭环编程助手。

## 核心技术选型

- **语言**: Python 3.11+
- **大模型**: 字节方舟 (Volcengine Ark) - doubao-coding-pro-2405
- **编排框架**: **LangGraph** (用于处理有状态的、循环的 Agent 逻辑)
- **基础库**: LangChain / LangChain-OpenAI
- **状态存储**: SQLite (本地开发) / PostgreSQL (生产环境)

## 目录结构

```
coding-agent/
├── src/
│   ├── config/              # 配置模块
│   │   └── settings.py      # 配置类定义
│   ├── graph/               # LangGraph 核心
│   │   ├── state.py         # 状态定义 (TypedDict)
│   │   ├── client.py        # 字节方舟 API 客户端
│   │   ├── graph.py         # 状态机定义
│   │   ├── checkpointer.py  # 状态持久化
│   │   ├── hitl.py          # 人机交互
│   │   └── security.py      # 安全模块
│   ├── nodes/              # 原子能力节点
│   └── tools/              # 外部调用工具
│       ├── file_manager.py  # 文件管理
│       ├── pytest_runner.py # 测试运行器
│       └── dependency_installer.py # 依赖安装
├── tests/                  # 测试用例
├── docs/                   # 设计文档
├── requirements.txt        # 依赖
├── main.py                # CLI 入口
└── api_server.py          # FastAPI 服务
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
export VOLCENGINE_API_KEY="your-api-key"
export VOLCENGINE_ENDPOINT="https://ark.cn-beijing.volces.com/api/v3"
export VOLCENGINE_MODEL_NAME="doubao-coding-pro-2405"
```

### 3. 运行

```bash
# 命令行模式
python main.py "帮我写一个快速排序算法"

# 交互模式
python main.py --interactive

# API 服务模式
python api_server.py
```

## 功能特性

### 核心能力

| 功能 | 描述 |
|------|------|
| **Planner** | 调用字节方舟模型生成结构化实现计划 |
| **Cutter** | 将大任务拆分为具体子任务 |
| **Coder** | 根据计划编写代码 |
| **Reviewer** | 静态审查代码逻辑和安全 |
| **Executor** | 沙箱执行代码并捕获错误 |
| **Self-Correction** | 错误时自动回到 Coder 重试 |

### 工具箱

| 工具 | 功能 |
|------|------|
| **FileManager** | 安全读写 .py, .json, .yaml 文件 |
| **PyTestRunner** | 自动发现并执行测试用例 |
| **DependencyInstaller** | 分析并安装缺失的依赖 |

### 人机交互

- **关键断点**: Planner 生成计划后暂停等待确认
- **计划修改**: 用户可以修改计划后再继续
- **状态回溯**: 支持回滚到任意检查点

### 安全性

- **敏感信息检测**: 检测硬编码密码、API Key、Token
- **沙箱执行**: 代码在受限环境中运行
- **Token 熔断**: 超过 500k tokens 时强制中断
- **速率限制**: API 调用频率控制

## API 接口

### 对话

```bash
# 基本对话
curl -X POST http://localhost:8080/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "帮我写一个快速排序"}'

# 流式对话
curl http://localhost:8080/api/v1/chat/stream?message=快速排序
```

### 会话管理

```bash
# 列出所有会话
curl http://localhost:8080/api/v1/sessions

# 获取会话历史
curl http://localhost:8080/api/v1/sessions/{session_id}/history

# 删除会话
curl -X DELETE http://localhost:8080/api/v1/sessions/{session_id}
```

### 审批

```bash
# 列出待审批
curl http://localhost:8080/api/v1/approvals

# 批准计划
curl -X POST http://localhost:8080/api/v1/approvals/{request_id} \
  -H "Content-Type: application/json" \
  -d '{"action": "approve", "comments": "LGTM"}'
```

### 工具

```bash
# 执行代码
curl -X POST http://localhost:8080/api/v1/tools/execute \
  -d 'code=print("Hello")'

# 分析依赖
curl -X POST http://localhost:8080/api/v1/tools/analyze-deps \
  -d 'code=import requests'
```

## 版本历史

| 版本 | 描述 | 状态 |
|------|------|------|
| v0.1.0 | Phase 1: 基础搭建 - LangGraph 状态机 | ✅ 完成 |
| v0.2.0 | Phase 2: 工具箱 (File, PyTest, Deps) | ✅ 完成 |
| v0.3.0 | Phase 3: Human-in-the-Loop 和回溯 | ✅ 完成 |
| v0.4.0 | Phase 4: 安全性和 API 服务 | ✅ 完成 |
| **v1.0.0** | **正式版本** | ✅ **完成** |

## 测试

```bash
# 运行所有测试
pytest tests/ -v

# 按阶段测试
pytest tests/test_phase1.py -v
pytest tests/test_phase2.py -v
pytest tests/test_phase3.py -v
pytest tests/test_phase4.py -v
```

## 设计文档

- [Phase 1 设计文档](docs/PHASE1_DESIGN.md)

## 注意事项

1. API Key 必须从环境变量读取，严禁明文写入代码
2. 代码执行在沙箱中进行，限制网络访问
3. Token 消耗超过 500k 时自动中断
4. 建议使用虚拟环境隔离依赖
