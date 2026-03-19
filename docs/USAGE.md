# 使用教程（非常详细）

## 1. 快速开始（你只要照做）

### 1.1 创建环境与安装依赖

在 **Anaconda Prompt**：

```bash
conda create -n chat2sql python=3.11 -y
conda activate chat2sql
cd C:\PROGRAMING\chat2sql
pip install -r requirements.txt
```

### 1.2 配置 `.env`

文件：`C:\PROGRAMING\chat2sql\.env`

你至少需要确认：

- `DEEPSEEK_API_KEY`
- `SQLITE_DB_PATH`

### 1.3 运行（交互式）

推荐方式：

```bash
conda activate chat2sql
cd C:\PROGRAMING\chat2sql
python -m chat2sql.cli
```

看到提示后输入问题即可。

---

## 2. 单次提问模式（脚本化/验证用）

### 2.1 PowerShell（直接用环境 python）

```powershell
cd C:\PROGRAMING\chat2sql
& "C:\Users\38908\.conda\envs\chat2sql\python.exe" -m chat2sql.cli --query "这个数据库有哪些表？"
```

### 2.2 适用场景

- 你想把它接入批处理/自动化脚本
- 你想在改代码后快速回归验证
- 你不想进入交互式循环

---

## 3. 怎么“问得更准”（避免幻觉表名/字段名）

LLM 生成 SQL 的准确性高度依赖“它是否掌握真实 schema”。建议按如下顺序提问：

### 3.1 第一类：先问结构

- “这个数据库有哪些表？”
- “请给我 `tbl_case` 的 schema（字段名+类型）”

### 3.2 第二类：再问业务逻辑

把你的业务口径写清楚：

- “按年份统计销量（销量字段是哪个？如果不确定先看 schema）”
- “筛选 2020 年方案：以 `tbl_case.case_name` 包含 `2020` 为准”

### 3.3 第三类：要求输出格式

例如：

- “结果请输出为：列名 + 前 20 行样例”
- “如果 SQL 需要多表 join，请先解释 join 逻辑再执行”

---

## 4. 示例问题库（可直接复制）

### 4.1 探索表与字段

- “列出所有表名”
- “`tbl_static_demand` 有哪些字段？挑最重要的 10 个解释一下”
- “哪些表看起来像结果表（output）？把表名列出来”

### 4.2 常见统计

- “按省份统计 `tbl_static_demand` 的条数，降序排列”
- “统计 `tbl_company` 里共有多少家公司？列出前 20 个 company_name”

### 4.3 诊断/数据质量

- “`tbl_static_demand` 中 `province` 为空的有多少条？”
- “找出 `tbl_static_supply` 中重复的 `code`（如果有）”

---

## 5. 调试：如何看到 Agent 生成的 SQL

在 `.env` 中设置：

- `CHAT2SQL_SHOW_SQL=1`

然后再运行程序，会打印 intermediate steps（包含工具调用、生成的 SQL 或 schema）。

---

## 6. 路线 A：在最终输出中展示“实际执行的 SQL + 查询结果”

本项目已默认启用“路线 A”能力：程序会在 Agent 执行过程中记录**最后一次真正执行过的 SQL**及其结果，并在每次回答后输出：

- 最终答案
- SQL（最终执行版本）
- 查询结果（原始返回，可能被截断）

### 6.1 查询结果截断长度

可以用环境变量控制最大输出字符数（默认 4000）：

- `CHAT2SQL_RESULT_MAX_CHARS=4000`


