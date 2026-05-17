# project-plan.md — mini-cc 需求调研与设计决策

## 1. 项目定位

| 问题       | 回答                                      |
| ---------- | ----------------------------------------- |
| 做什么？   | 一个模仿 Claude Code 的迷你 CLI Agent     |
| 目标？     | 学习 Agent 开发的核心原理                 |
| 环境管理？ | uv（Python）                              |
| 主力模型？ | deepseek-v4-flash（通过 OpenAI 兼容 API） |

选择的是 **方案 A：模仿 Claude Code**，而非单纯的 API 脚本或扩展生态项目。

---

## 2. 核心能力取舍

从 Claude Code 的众多能力中，选择了 4 项作为 Demo 核心：

| 能力                  | 决策 | 理由                                 |
| --------------------- | ---- | ------------------------------------ |
| 文件读写 + 代码搜索   | ✅   | Agent 的基础能力，必须               |
| 命令执行              | ✅   | CLI Agent 区别于聊天机器人的关键     |
| 多轮对话 + 上下文管理 | ✅   | Agent 持续工作的基础                 |
| 计划模式              | ✅   | Claude Code 的标志性特性，重要学习点 |
| 子 Agent 调度         | ❌   | 对 Demo 过度复杂                     |
| MCP 工具集成          | ❌   | 外部协议，不是核心原理               |

---

## 3. 架构方案选择

### 方案对比

| 方案        | 代码量  | 优点                         | 缺点                   |
| ----------- | ------- | ---------------------------- | ---------------------- |
| A: 单文件   | ~300行  | 一眼看完，上手快             | 无分层，不适合展示架构 |
| B: 模块分层 | ~600行  | 职责清晰，可独立理解每个模块 | 文件稍多               |
| C: 插件化   | ~1000行 | 可扩展                       | 过度设计               |

**选择方案 B**。理由：作为学习资料，分层能清楚展示 Agent 每个组件如何协作，每个文件短小精悍，不会给人"黑盒"感。

### 最终文件结构

```
mini_cc/
├── pyproject.toml
├── src/
│   ├── main.py           # REPL 入口 + 内置命令
│   ├── agent.py           # Agent 核心：消息循环，工具调度
│   ├── api_client.py      # DeepSeek API 封装
│   ├── context.py         # 上下文管理：消息历史、token 估算
│   ├── plan_mode.py       # 计划模式状态机
│   └── tools/
│       ├── __init__.py    # 工具注册表 + 权限分类
│       ├── files.py       # Read, Write, Edit, Grep, Glob
│       ├── bash.py        # 命令执行
│       └── permission.py  # 权限检查
```

---

## 4. 权限控制设计

| 工具类型 | 工具                        | 策略          |
| -------- | --------------------------- | ------------- |
| 只读     | read_file, grep, glob_tool  | 自动放行      |
| 写入     | write_file, edit_file, bash | 弹 [Y/n] 确认 |

Bash 命令额外安全检查：`rm -rf /`、`sudo`、`mkfs`、fork 炸弹等直接拒绝。

---

## 5. 计划模式设计

采用**手动切换**而非自动判断：

```
NORMAL ──(/plan)──→ PLANNING ──(/execute)──→ NORMAL
         ←──────────────────────────────────
```

| 状态     | 行为                                         |
| -------- | -------------------------------------------- |
| PLANNING | 可以调研（只读工具放行），写操作被拦截并提示 |
| NORMAL   | 所有工具可用                                 |

**为什么手动？** 自动判断"是否需要计划"对 deepseek-v4-flash 不够稳定。手动切换更可控，作为 Demo 更容易演示核心概念：计划阶段只能调研，用户确认后才执行。

---

## 6. 上下文管理设计

- **Token 估算**：`len(json(messages)) * 0.5`（不用 tiktoken，零额外依赖）
- **预算**：8000 tokens（模型 32K，留余量给响应和工具结果）
- **裁剪策略**：保留 system prompt + 前 2 轮 + 最近 6 轮，中间截断
- **不做**：流式输出、并行工具调用、上下文摘要压缩——保持 Demo 聚焦

---

## 7. 消息循环设计（agent.py 核心逻辑）

```
agent.run(user_input):
  1. 检查是否计划模式
  2. 追加 user message 到 context
  3. while 循环（最多 10 轮）：
     a. 调用 DeepSeek API（携带 tools 定义）
     b. 如果返回文本 → 打印返回
     c. 如果返回 tool_call → 权限检查 → 执行 → 结果回塞 context
  4. 超限处理：提示用户开新会话
```

---

## 8. 简化决策清单

这是刻意不做的功能，目的是保持代码聚焦、可读：

| 不做                       | 原因                                 |
| -------------------------- | ------------------------------------ |
| 流式输出（token by token） | 简化 REPL 渲染逻辑                   |
| 工具并行调用               | 一次一个工具，消息循环更清晰         |
| 上下文智能摘要             | 超过简单的裁剪规则就是额外复杂度     |
| 会话持久化                 | 初版会话结束即丢，后续可加 JSON 导出 |
| tiktoken 精确计数          | 避免额外 C/Rust 依赖，粗估够用       |

---

## 9. 数据流全景图

```
REPL Loop (main.py)
    │  /plan → 切计划模式
    │  /execute → 切正常模式
    │  /exit → 退出
    ▼
Agent Core (agent.py)              Context Store (context.py)
    │                                ├─ messages[]
    ├─ tools/                        ├─ system prompt
    │   ├─ files.py  (R+W)          └─ token budget
    │   └─ bash.py   (R+W)
    │
    ├─ plan_mode.py               Permission Gate
    │                              ├─ 只读: 自动放行
    │                              └─ 写入: Y/n 确认
    ▼
DeepSeek API (deepseek-v4-flash)
    OpenAI compatible /v1/chat/completions
```
