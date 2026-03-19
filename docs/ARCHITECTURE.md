# 架构与设计（非常详细）

## 1. 目标与边界

**目标**：把自然语言问题（中文）转换为 SQL，在本地 SQLite 数据库上执行，并把结果用自然语言返回。

**边界/约束**：

- 数据库是本地 `.db`（SQLite），路径可能包含中文与空格
- 大模型通过 DeepSeek 的 OpenAI 兼容接口调用
- 交互方式优先 CLI（可扩展到 Web）
- 现阶段不做用户权限/多租户/审计；只提供最小可用的 Agent

---

## 2. 组件总览

项目采用“LLM + Tools + Agent Executor”的典型 Agent 架构。

### 2.1 主要组件

- **CLI（`chat2sql/cli.py`）**
  - 负责读取 `.env`、解析命令行参数、进入交互循环、打印结果

- **Settings（`chat2sql/config.py`）**
  - 用 `pydantic` 描述配置：DeepSeek Key、base_url、model、SQLite 路径、是否显示 SQL

- **SQL Agent 构建（`chat2sql/agent.py`）**
  - 创建 LLM（`ChatOpenAI`）
  - 创建 DB 工具（`SQLDatabase` + `SQLDatabaseToolkit`）
  - 创建 SQL Agent（`create_sql_agent`），把“如何用工具查库”的能力打包给 Agent Executor

- **数据库（SQLite）**
  - 你提供的本地文件：`C:\规划总院实习\260309 ppt\20250920中国石油的天然气销售规划优化模型.db`

---

## 3. 执行链路（从输入到输出）

下面用“用户问：这个数据库有哪些表？”为例。

### 3.1 时序流程

1. **用户输入**
   - CLI 读取用户输入字符串 `q`

2. **Agent Executor 接收**
   - `agent.invoke({"input": q})`

3. **LLM 推理与工具选择**
   - LLM 决定调用 `sql_db_list_tables` 工具（由 LangChain 的 SQL toolkit 提供）

4. **工具执行**
   - 工具通过 SQLAlchemy Engine / sqlite3 连接读取 SQLite 的元信息（table list）

5. **工具结果返回给 LLM**
   - 工具输出表名列表

6. **LLM 组织最终答复**
   - 用自然语言汇总表名（可选择性继续调用 `sql_db_schema` 查看 schema）

7. **CLI 输出**
   - 打印 `最终答案`
   - 打印 `SQL（最终执行版本）`（路线 A：从工具执行层真实抓取）
   - 打印 `查询结果`（原始工具返回，可能截断）
   - 如果开启 `CHAT2SQL_SHOW_SQL=1`，还会显示 intermediate steps（包含工具调用和部分 SQL）

---

## 4. 为什么要特殊处理 Windows 中文路径

### 4.1 问题现象

在 Windows 上，如果你把 SQLite 文件路径拼进 URI（例如 `sqlite:///C:/.../xxx.db`），遇到**中文/空格**时：

- SQLAlchemy/SQLite 在解析 URI、编码/解码、以及底层打开文件时容易失败
- 常见报错：`sqlite3.OperationalError: unable to open database file`

### 4.2 本项目的解决方案

在 `chat2sql/agent.py` 中不再使用 `SQLDatabase.from_uri("sqlite:///...")`，而是：

- 直接用 `sqlite3.connect(真实路径)` 打开数据库
- 把这个连接函数作为 SQLAlchemy 的 `creator`

这样可以绕过 URI 编码与路径解析差异，显著提高稳定性。

核心思路（伪代码）：

```python
engine = create_engine("sqlite://", creator=lambda: sqlite3.connect(db_path))
db = SQLDatabase(engine)
```

---

## 5. Agent 选择与工具集

### 5.1 工具集（SQLDatabaseToolkit）

LangChain 的 SQL toolkit 通常会提供类似能力（实际名称可能随版本变化）：

- **列出表**：`sql_db_list_tables`
- **查看 schema**：`sql_db_schema`
- **执行 SQL**：`sql_db_query`
## 6. 路线 A 的实现方式：抓取“实际执行 SQL”

核心点是：**不让模型“复述 SQL”**，而是在工具执行层做记录，这样输出的 SQL 一定是“真正跑过的”。

实现策略：

- 用 `SQLTrace` 记录事件（SQL + result）
- 自定义 `TrackedQuerySQLDatabaseTool` 包装原始 `QuerySQLDatabaseTool`
  - 在 `_run(query)` 前后记录 query 与返回值
- 自定义 `TrackedSQLDatabaseToolkit` 替换 toolkit 中的 query tool
  - 这样 Agent 无论何时调用 `sql_db_query`，都会被跟踪

最终 CLI 在每次 `agent.invoke(...)` 后读取 `trace.last_sql` 与 `trace.last_result`，统一输出为：

- 最终答案
- SQL（最终执行版本）
- 查询结果（可能被截断）

- **检查 SQL 合法性**（部分版本/配置可能提供）

