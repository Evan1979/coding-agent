# Phase 1: 基础搭建 - 设计文档

## 1.1 概述

Phase 1 完成了 Coding Agent 的基础架构搭建，包括：
- LangGraph 状态机核心定义
- 字节方舟 API 客户端封装
- 基本的状态定义和转换逻辑

## 1.2 目录结构

```
coding-agent/
├── src/
│   ├── __init__.py           # 主包入口
│   ├── config/
│   │   └── __init__.py       # 配置模块
│   │       └── settings.py   # 配置类定义
│   └── graph/
│       ├── __init__.py       # Graph 模块入口
│       ├── state.py          # 状态定义 (TypedDict)
│       ├── client.py         # 字节方舟 API 客户端
│       └── graph.py          # LangGraph 状态机
├── tests/
│   ├── __init__.py
│   └── test_phase1.py        # Phase 1 测试用例
├── requirements.txt          # Python 依赖
├── main.py                   # 主入口
└── README.md
```

## 1.3 状态定义 (AgentState)

### 主要字段

| 字段 | 类型 | 描述 |
|------|------|------|
| `messages` | List[Dict] | 对话历史 |
| `task_description` | str | 用户需求描述 |
| `task_plan` | Dict | 编码计划 |
| `current_task` | str | 当前任务 |
| `completed_tasks` | List[str] | 已完成任务 |
| `code_solution` | str | 生成的代码 |
| `test_errors` | str | 测试错误 |
| `retry_count` | int | 重试次数 |
| `token_usage` | int | Token 消耗 |
| `session_id` | str | 会话 ID |

## 1.4 图逻辑 (Graph)

### 节点 (Nodes)

```
planner  -> cutter  -> coder  -> reviewer  -> executor
                                    ^              |
                                    |______________|
                                          (if error)
```

| 节点 | 功能 |
|------|------|
| `planner` | 调用字节方舟模型生成 Implementation Plan |
| `cutter` | 将大任务拆分为子任务 |
| `coder` | 编写具体代码 |
| `reviewer` | 静态审查代码 |
| `executor` | 执行代码并捕获错误 |

### 条件边 (Conditional Edges)

```python
should_continue(state) -> "retry" | "replan" | "finish"
```

判断逻辑：
- `retry`: 有错误但还有重试次数
- `replan`: 超过最大重试次数
- `finish`: 所有任务完成且无错误

## 1.5 API 客户端

### VolcengineClient

```python
from src.graph.client import VolcengineClient, get_client

client = get_client()
response = client.chat(messages=[{"role": "user", "content": "..."}])

# 使用特定提示词
result = client.chat_with_planning_prompt(
    user_message="任务描述",
    task="planning"  # planning | coding | review
)
```

## 1.6 使用方式

### 命令行

```bash
# 单任务
python main.py "帮我写一个快速排序"

# 交互模式
python main.py --interactive

# 带会话 ID
python main.py -s my_session "任务"
```

### API 调用

```python
from src.graph import run_agent

result = run_agent("帮我写一个快速排序", session_id="my_session")
print(result["code_solution"])
```

## 1.7 测试

```bash
cd coding-agent
pytest tests/test_phase1.py -v
```

## 1.8 待完成

- [ ] Phase 2: 完善各个节点的实现
- [ ] Phase 3: 添加工具箱 (File Manager, PyTest Runner)
- [ ] Phase 4: Human-in-the-loop
- [ ] Phase 5: 安全性和优化
