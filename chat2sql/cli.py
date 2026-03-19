from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console

from .agent import build_sql_agent
from .config import Settings


console = Console()


def _load_settings() -> Settings:
    # 尽量避免 Windows 控制台中文乱码
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        if hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

    # 优先加载项目根目录的 .env（存在则读取）
    project_root = Path(__file__).resolve().parents[1]
    load_dotenv(project_root / ".env", override=False)

    api_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("缺少环境变量 DEEPSEEK_API_KEY（请在 .env 中配置）")

    sqlite_path = os.getenv("SQLITE_DB_PATH", "").strip()
    if not sqlite_path:
        raise RuntimeError("缺少环境变量 SQLITE_DB_PATH（请在 .env 中配置）")

    show_sql = os.getenv("CHAT2SQL_SHOW_SQL", "0").strip() in {"1", "true", "True", "yes", "YES"}

    return Settings(
        deepseek_api_key=api_key,
        deepseek_base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1").strip(),
        deepseek_model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat").strip(),
        sqlite_db_path=sqlite_path,
        show_sql=show_sql,
    )


def main() -> None:
    parser = argparse.ArgumentParser(prog="chat2sql")
    parser.add_argument(
        "-q",
        "--query",
        type=str,
        default=None,
        help="单次提问模式：提供问题后执行一次并退出",
    )
    args = parser.parse_args()

    settings = _load_settings()
    agent, trace = build_sql_agent(settings)
    result_max_chars = int(os.getenv("CHAT2SQL_RESULT_MAX_CHARS", "4000").strip() or "4000")

    if args.query:
        trace.clear()
        result = agent.invoke({"input": args.query})
        if isinstance(result, dict):
            console.print("[bold]最终答案[/bold]")
            console.print(result.get("output", result))

            if trace.last_sql:
                console.print("\n[bold]SQL（最终执行版本）[/bold]")
                console.print(trace.last_sql)
            if trace.last_result is not None:
                console.print("\n[bold]查询结果（原始返回，可能被截断）[/bold]")
                text = str(trace.last_result)
                console.print(text[:result_max_chars] + ("..." if len(text) > result_max_chars else ""))
            if settings.show_sql and "intermediate_steps" in result:
                console.print("\n[dim]--- intermediate_steps（含 SQL）---[/dim]")
                console.print(result["intermediate_steps"])
        else:
            console.print(result)
        return

    console.print("[bold]chat2sql[/bold]：输入自然语言问题，回车发送；输入 exit 退出。")
    while True:
        try:
            q = console.input("\n[bold cyan]你[/bold cyan]> ").strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\n已退出。")
            return
        if not q:
            continue
        if q.lower() in {"exit", "quit", "q"}:
            console.print("已退出。")
            return

        try:
            trace.clear()
            result = agent.invoke({"input": q})
        except Exception as e:
            console.print(f"[bold red]执行失败：[/bold red]{e}")
            continue

        if isinstance(result, dict):
            output = result.get("output", result)
            console.print("\n[bold green]最终答案[/bold green]")
            console.print(output)

            if trace.last_sql:
                console.print("\n[bold]SQL（最终执行版本）[/bold]")
                console.print(trace.last_sql)
            if trace.last_result is not None:
                console.print("\n[bold]查询结果（原始返回，可能被截断）[/bold]")
                text = str(trace.last_result)
                console.print(text[:result_max_chars] + ("..." if len(text) > result_max_chars else ""))

            if settings.show_sql and "intermediate_steps" in result:
                console.print("\n[dim]--- intermediate_steps（含 SQL）---[/dim]")
                console.print(result["intermediate_steps"])
        else:
            console.print(f"\n[bold green]助手[/bold green]> {result}")


if __name__ == "__main__":
    main()

