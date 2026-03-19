from __future__ import annotations

from pathlib import Path
import sqlite3

from langchain_community.agent_toolkits import SQLDatabaseToolkit
from langchain_community.agent_toolkits.sql.base import create_sql_agent
from langchain_community.tools.sql_database.tool import QuerySQLDatabaseTool
from langchain_community.utilities import SQLDatabase
from langchain_openai import ChatOpenAI
from sqlalchemy import create_engine

from .config import Settings
from .tracing import SQLTrace


class TrackedQuerySQLDatabaseTool(QuerySQLDatabaseTool):
    def __init__(self, *args, trace: SQLTrace, **kwargs):
        super().__init__(*args, **kwargs)
        self._trace = trace

    def _run(self, query: str, run_manager=None) -> str:  # type: ignore[override]
        result = super()._run(query, run_manager=run_manager)
        self._trace.record(query, result)
        return result


class TrackedSQLDatabaseToolkit(SQLDatabaseToolkit):
    def __init__(self, *args, trace: SQLTrace, **kwargs):
        super().__init__(*args, **kwargs)
        self._trace = trace

    def get_tools(self):  # type: ignore[override]
        tools = super().get_tools()
        replaced = []
        for tool in tools:
            if isinstance(tool, QuerySQLDatabaseTool):
                replaced.append(
                    TrackedQuerySQLDatabaseTool(
                        db=self.db,
                        trace=self._trace,
                        description=tool.description,
                        name=tool.name,
                    )
                )
            else:
                replaced.append(tool)
        return replaced


def build_sql_agent(settings: Settings) -> tuple[object, SQLTrace]:
    llm = ChatOpenAI(
        api_key=settings.deepseek_api_key,
        base_url=settings.deepseek_base_url,
        model=settings.deepseek_model,
        temperature=0,
    )

    # Windows + 中文/空格路径：避免用 URI，直接用 sqlite3 连接更稳
    db_path = str(Path(settings.sqlite_db_path).expanduser())
    engine = create_engine(
        "sqlite://",
        creator=lambda: sqlite3.connect(db_path),
    )
    db = SQLDatabase(engine)
    trace = SQLTrace()
    toolkit = TrackedSQLDatabaseToolkit(db=db, llm=llm, trace=trace)

    agent = create_sql_agent(
        llm=llm,
        toolkit=toolkit,
        verbose=settings.show_sql,
        agent_type="openai-tools",
        # 为了稳定抓取“最终执行 SQL”，我们自己用 trace 记录；
        # 这里仍可通过 CHAT2SQL_SHOW_SQL 打开 verbose 日志，但不强制返回中间步骤。
        return_intermediate_steps=False,
    )
    return agent, trace

