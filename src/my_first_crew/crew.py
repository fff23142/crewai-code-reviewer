#!/usr/bin/env python
import os
from pathlib import Path

from crewai import Agent, Crew, Process, Task, LLM
from crewai.project import CrewBase, agent, crew, task
from crewai_tools import DirectoryReadTool, FileReadTool
from crewai.tools import tool
import litellm

# ---------- 从环境变量读取配置 ----------
DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY")
TARGET_DIR = os.environ.get("TARGET_DIR", "./task")
SUPPORTED_EXTENSIONS = {".py", ".js", ".ts", ".tsx", ".go", ".java", ".rs", ".rb", ".php", ".c", ".cpp", ".h"}

# ---------- 配置 DeepSeek LLM ----------
llm_deepseek = LLM(
    model="deepseek/deepseek-chat",
    api_key=DEEPSEEK_API_KEY,
    base_url="https://api.deepseek.com/v1",
    temperature=0.7,
)

os.environ["OPENAI_API_KEY"] = "sk-dummy-placeholder"
os.environ["OPENAI_API_BASE"] = "https://api.deepseek.com/v1"


def detect_language(filepath: str) -> str:
    """根据文件扩展名返回语言名称。"""
    ext = Path(filepath).suffix.lower()
    mapping = {
        ".py": "Python",
        ".js": "JavaScript",
        ".ts": "TypeScript",
        ".tsx": "TypeScript/React",
        ".go": "Go",
        ".java": "Java",
        ".rs": "Rust",
        ".rb": "Ruby",
        ".php": "PHP",
        ".c": "C",
        ".cpp": "C++",
        ".h": "C/C++ Header",
    }
    return mapping.get(ext, f"Unknown ({ext})")


@tool("list_code_files")
def list_code_files(directory: str = "") -> str:
    """列出目录中所有支持的代码文件，返回文件路径和对应语言的列表。"""
    target = directory or TARGET_DIR
    p = Path(target)
    if not p.exists():
        return f"目录不存在: {target}"
    files = []
    for f in sorted(p.rglob("*")):
        if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS:
            lang = detect_language(str(f))
            files.append(f"  {f} — {lang}")
    if not files:
        return f"目录 {target} 中未找到支持的代码文件"
    return f"共 {len(files)} 个文件:\n" + "\n".join(files)


@CrewBase
class MyFirstCrew:
    agents_config = "config/agents.yaml"
    tasks_config = "config/tasks.yaml"

    def _get_common_tools(self):
        return [
            DirectoryReadTool(directory=TARGET_DIR),
            FileReadTool(encoding='utf-8'),
            list_code_files,
        ]

    @agent
    def code_reviewer(self) -> Agent:
        return Agent(
            config=self.agents_config["code_reviewer"],
            tools=self._get_common_tools(),
            llm=llm_deepseek,
            verbose=True,
            allow_code_execution=False,
        )

    @agent
    def code_stylist(self) -> Agent:
        return Agent(
            config=self.agents_config["code_stylist"],
            tools=self._get_common_tools(),
            llm=llm_deepseek,
            verbose=True,
        )

    @agent
    def security_auditor(self) -> Agent:
        return Agent(
            config=self.agents_config["security_auditor"],
            tools=self._get_common_tools(),
            llm=llm_deepseek,
            verbose=True,
        )

    @agent
    def report_summarizer(self) -> Agent:
        return Agent(
            config=self.agents_config["report_summarizer"],
            tools=self._get_common_tools(),
            llm=llm_deepseek,
            verbose=True,
        )

    @task
    def code_review_task(self) -> Task:
        return Task(
            config=self.tasks_config["code_review_task"],
            agent=self.code_reviewer(),
        )

    @task
    def style_check_task(self) -> Task:
        return Task(
            config=self.tasks_config["style_check_task"],
            agent=self.code_stylist(),
        )

    @task
    def security_audit_task(self) -> Task:
        return Task(
            config=self.tasks_config["security_audit_task"],
            agent=self.security_auditor(),
        )

    @task
    def report_summary_task(self) -> Task:
        return Task(
            config=self.tasks_config["report_summary_task"],
            agent=self.report_summarizer(),
        )

    @crew
    def crew(self) -> Crew:
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            verbose=True,
            memory=False,
            planning=False,
        )
