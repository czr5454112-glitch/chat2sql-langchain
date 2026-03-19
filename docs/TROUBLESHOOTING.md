# 常见问题排查（非常详细）

## 1) `sqlite3.OperationalError: unable to open database file`

### 现象

启动或执行查询时出现：

- `unable to open database file`

### 常见原因

- **路径写错**：`.env` 的 `SQLITE_DB_PATH` 不存在
- **权限问题**：文件被占用、只读、或当前账号无读取权限
- **URI 编码问题**：中文/空格路径在 URI 里被编码后解析异常（Windows 更常见）

### 本项目已做的处理

我们在 `chat2sql/agent.py` 使用了 `sqlite3.connect(真实路径)` 作为 SQLAlchemy `creator`，绕开了 URI 解析，通常能解决中文/空格路径打不开的问题。

### 你可以怎么验证

在 `chat2sql` 环境中跑：

```bash
python -c "import sqlite3; p=r'C:\规划总院实习\260309 ppt\20250920中国石油的天然气销售规划优化模型.db'; sqlite3.connect(p).execute('select 1').fetchone(); print('ok')"
```

---

## 2) DeepSeek 调用失败（401/403/429/timeout）

### 现象

- 401/403：认证失败
- 429：限流
- timeout：网络或服务端延迟

### 排查清单

- **Key 是否正确**：`.env` 的 `DEEPSEEK_API_KEY`
- **base url 是否正确**：默认 `DEEPSEEK_BASE_URL=https://api.deepseek.com/v1`
- **模型名是否可用**：默认 `DEEPSEEK_MODEL=deepseek-chat`
- **网络**：公司代理/校园网可能拦截；先用浏览器/命令行确认能访问对应域名

---

## 3) `conda run` 报 `UnicodeEncodeError: 'gbk' codec can't encode ...`

### 现象

在 PowerShell 里执行 `conda run -n chat2sql ...` 可能出现 conda 的异常报告并卡住。

### 原因

某些情况下 conda 会把包含中文的 stdout 以 GBK 编码写入，导致编码失败。

### 解决方案（推荐）

- 先 `conda activate chat2sql` 再 `python ...`
- 或直接使用环境里的 `python.exe`：

```powershell
& "C:\Users\38908\.conda\envs\chat2sql\python.exe" -m chat2sql.cli --query "这个数据库有哪些表？"
```

---

## 4) Agent 生成了不存在的表名/字段名

### 现象

报错类似：

- `no such table: ...`
- `no such column: ...`

### 解决思路

让 Agent “先看 schema 再写 SQL”：

- 先问：**“这个数据库有哪些表？”**
- 再问：**“请给我 `tbl_xxx` 的 schema”**
- 然后再提业务问题

同时建议打开：

- `.env`：`CHAT2SQL_SHOW_SQL=1`

这样你能看到它中间到底拿了哪些表结构信息、生成了什么 SQL。

---

## 5) 中文输出乱码

### 现象

控制台里中文显示成乱码。

### 说明

`chat2sql/cli.py` 已尝试对 stdout/stderr 做 `utf-8` reconfigure，但不同终端（PowerShell/cmd/Anaconda Prompt）行为可能不同。

### 建议

- 优先使用 Windows Terminal + PowerShell
- 或在 PowerShell 里设置 UTF-8：

```powershell
chcp 65001
```

