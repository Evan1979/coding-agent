# Coding Agent - 智能编程助手

基于 **LangGraph** 和 **字节方舟 (Volcengine)** 模型的智能编程 Agent。

## 项目愿景

利用字节方舟 **Doubao-Coding-Pro** 模型的逻辑规划能力，结合 **LangGraph** 的循环状态管理，构建一个能自主完成"需求分析 -> 方案设计 -> 代码编写 -> 单元测试 -> 报错自愈"全流程的闭环编程助手。

## 技术栈

- **语言**: Python 3.11+
- **大模型**: 字节方舟 (Volcengine Ark) - doubao-coding-pro
- **编排框架**: LangGraph
- **基础库**: LangChain / LangChain-OpenAI

## 项目结构

```
coding-agent/
├── src/
│   ├── config/          # 配置模块
│   ├── graph/           # LangGraph 状态机
│   ├── nodes/           # 原子能力节点
│   └── tools/           # 外部调用工具
├── tests/               # 测试用例
├── docs/                # 设计文档
├── requirements.txt     # 依赖
└── main.py             # 主入口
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
# 单任务模式
python main.py "帮我写一个快速排序算法"

# 交互模式
python main.py --interactive
```

## 版本历史

| 版本 | 描述 | 状态 |
|------|------|------|
| v0.1.0 | Phase 1: 基础搭建 - LangGraph 状态机 | ✅ 完成 |
| v0.2.0 | Phase 2: 节点实现完善 | 🔜 开发中 |
| v0.3.0 | Phase 3: 工具箱 | ⏳ 待开发 |
| v0.4.0 | Phase 4: Human-in-the-loop | ⏳ 待开发 |
| v1.0.0 | Phase 5: 完成 | ⏳ 待开发 |
