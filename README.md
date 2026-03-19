# chat2sql

`chat2sql` 是一个**本地 SQLite 自然语言查询 Agent**：你用中文提问，它会调用大模型（DeepSeek）把问题转成 SQL，并在本地 `.db` 上执行，再把结果用自然语言解释给你。

本项目参考了 LangChain 官方 SQL Agent 的思路：**LLM + 工具（数据库）+ 代理执行器（Agent Executor）**。

---

## 你已经得到什么

- **可运行的命令行 Agent**：交互式对话或单次提问模式
- **对中文/空格 Windows 路径更稳的 SQLite 连接方式**（避免 URI 编码坑）
- **通过 `.env` 配置 DeepSeek 与数据库路径**
- **可选显示 Agent 的中间步骤/生成 SQL**（用于调试与可解释性）

项目根目录：`c:\PROGRAMING\chat2sql`

---

## 项目结构（文件级说明）

```
chat2sql/
  chat2sql/
    __init__.py
    config.py          # Settings 数据结构（模型、Key、DB 路径、开关）
    agent.py           # 构建 SQL Agent（LLM + DB 工具 + agent executor）
    cli.py             # 命令行入口（交互模式 / 单次提问模式）
  .env                 # 运行时配置（你当前已写入 Key 与 DB 路径）
  .env.example         # 示例配置（用于拷贝）
  requirements.txt     # Python 依赖
  .gitignore
  pyproject.toml       # 目前只放了 ruff 配置（可扩展）
  README.md
  docs/
    ARCHITECTURE.md    # 详细架构与数据流（见下文）
    USAGE.md           # 详细使用教程与示例问题（见下文）
    TROUBLESHOOTING.md # 常见报错与排查（见下文）
```

---

## Agent 架构（核心概念 + 数据流）

你可以把它理解成 4 层：

- **输入层（CLI）**：收集你的自然语言问题
- **推理层（LLM，DeepSeek）**：理解意图、决定要用哪些数据库工具、生成 SQL 或查询计划
- **工具层（SQLDatabaseToolkit）**：提供“列出表/看 schema/执行 SQL”等工具
- **数据层（SQLite）**：你给的 `.db` 文件，真实执行 SQL 返回结果

一次典型请求的数据流：

1. 你在 CLI 输入问题（例如“这个数据库有哪些表？”）
2. Agent Executor 把问题交给 LLM
3. LLM 判断需要调用工具（如 `sql_db_list_tables` / `sql_db_schema` / `sql_db_query`）
4. LangChain 执行工具调用，读本地 SQLite
5. 工具返回表名 / schema / 查询结果
6. LLM 综合结果，输出自然语言答案（可附带中间步骤）

更完整的架构与执行细节见：

- `docs/ARCHITECTURE.md`

---

## 安装与环境（Anaconda）

在 **Anaconda Prompt** 执行：

```bash
conda create -n chat2sql python=3.11 -y
conda activate chat2sql
cd C:\PROGRAMING\chat2sql
pip install -r requirements.txt
```

### 重要提示：关于 `conda run` 的中文编码坑

你这台机器上我实际遇到过 `conda run ...` 触发 `UnicodeEncodeError: 'gbk' codec can't encode ...`。
因此**推荐使用**：

- `conda activate chat2sql` 后直接 `python ...`
- 或直接调用环境里的 `python.exe`（见下方运行方式 2）

---

## 配置（.env）

配置文件：`chat2sql/.env`（也可参考 `.env.example`）

你至少需要确认这几个键：

- **`DEEPSEEK_API_KEY`**：DeepSeek 的 Key
- **`SQLITE_DB_PATH`**：SQLite 数据库绝对路径
- **`DEEPSEEK_BASE_URL`**：默认 `https://api.deepseek.com/v1`
- **`DEEPSEEK_MODEL`**：默认 `deepseek-chat`
- **`CHAT2SQL_SHOW_SQL`**：`1` 时输出中间步骤（常用于调试）
- **`CHAT2SQL_RESULT_MAX_CHARS`**：查询结果最大输出字符数（默认 4000）

你当前数据库路径示例：

`C:\规划总院实习\260309 ppt\20250920中国石油的天然气销售规划优化模型.db`

---

## 运行方式（两种）

### 方式 1（推荐）：激活环境后运行

```bash
conda activate chat2sql
cd C:\PROGRAMING\chat2sql
python -m chat2sql.cli
```

### 方式 2：直接用环境里的 python.exe

在 PowerShell：

```powershell
cd C:\PROGRAMING\chat2sql
& "C:\Users\38908\.conda\envs\chat2sql\python.exe" -m chat2sql.cli
```

---

## 单次提问模式（用于脚本/验证）

```powershell
cd C:\PROGRAMING\chat2sql
& "C:\Users\38908\.conda\envs\chat2sql\python.exe" -m chat2sql.cli --query "这个数据库有哪些表？"
```

运行后每次回答会按以下结构输出：

- `最终答案`
- `SQL（最终执行版本）`
- `查询结果（原始返回，可能被截断）`

---

## 示例提问（从简单到复杂）

- **探索库结构**
  - “这个数据库有哪些表？”
  - “`tbl_case` 表有哪些字段？每个字段的含义是什么（按你理解解释即可）？”

- **查询业务数据**
  - “列出 `tbl_case` 中所有方案的 `case_name` 和 `sort_no`，按 `sort_no` 升序”
  - “按省份统计 `tbl_static_demand` 的数量”

- **高级一点（需要你确认字段/表名后效果最好）**
  - “筛选 2020 年方案相关的结果表，输出关键指标（总成本、收入等）”

更详细的问题模板与“如何问得更准”，见：

- `docs/USAGE.md`

---

## 常见问题与排查

见 `docs/TROUBLESHOOTING.md`，包含：

- `unable to open database file`（路径/权限/URI/SQLAlchemy）
- DeepSeek 请求失败（Key、Base URL、网络、模型名）
- 中文输出乱码（PowerShell/编码）
- Agent 生成了错误的表名/字段名（如何引导它先看 schema）

---

## 二次开发（你下一步可能会想做）

- **只读安全**：限制只能 `SELECT`，禁止 `INSERT/UPDATE/DELETE/DROP`
- **更强提示词**：要求“先看 schema 再写 SQL”，并对输出格式做约束（表格/JSON）
- **自定义工具**：比如“输出前 N 行样例”“统计缺失值”“导出 CSV”
- **Web UI**：用 Streamlit/Gradio 做一个对话网页

如果你想继续，我可以按你的偏好把“只读 SQL 安全 + 更接近官方示例的 prompt/agent 策略”补上。

