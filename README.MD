# 🔍 AI驱动的多智能体代码审查系统 (CrewAI + DeepSeek)

一个基于 CrewAI框架和 DeepSeek API的自动化代码审查系统。通过多角色 AI 团队（代码审查员、代码风格官、安全审计员、报告汇总员）对代码进行全自动质量分析，生成结构化 Markdown 报告。

## 🚀 特性

- **多角色协作**：4 个智能体顺序执行，模拟真实代码审查流程
- **多语言支持**：Python / JavaScript / TypeScript / Go / Java / Rust / Ruby / PHP / C / C++
- **低成本部署**：使用 DeepSeek API，单次审查成本低于 ¥0.01
- **GitHub Actions 集成**：PR 自动审查，结果直接评论在 PR 中
- **Docker 部署**：开箱即用的容器化方案
- **解决编码顽疾**：自定义 UTF-8 文件读取工具，突破 Windows GBK 限制
- **全配置化**：Agent 角色与任务均通过 YAML 定义，无需修改代码

## 📋 前置要求

- Python 3.12+
- [DeepSeek API Key](https://platform.deepseek.com/api_keys)
- （可选）Docker 和 Docker Compose

## 🛠️ 快速开始

### 方式一：本地运行

#### 1. 克隆仓库
```bash
git clone https://github.com/your-username/crewai-code-reviewer.git
cd crewai-code-reviewer
```

#### 2. 配置 API 密钥
```bash
cp .env.example .env
```
编辑 `.env` 文件：
```
DEEPSEEK_API_KEY=sk-你的真实密钥
OPENAI_API_BASE=https://api.deepseek.com/v1
OPENAI_API_KEY=dummy
```

#### 3. 安装依赖
```bash
uv sync
```

#### 4. 运行审查
默认审查 `task` 文件夹下所有支持的代码文件：
```bash
crewai run
```
指定审查目录：
```bash
TARGET_DIR=/path/to/your/code crewai run
```

### 方式二：Docker 部署

```bash
# 配置 .env 文件后
docker compose up

# 审查报告输出到 ./outputs/review_report.md
```

单文件审查：
```bash
docker compose run --rm review-one-file
```

### 方式三：GitHub Actions（PR 自动审查）

1. 在仓库 Settings → Secrets and variables → Actions 中添加 `DEEPSEEK_API_KEY`
2. 创建 PR 时自动触发审查，结果作为 PR 评论发布

工作流文件位于 `.github/workflows/pr-review.yml`。

## 🌐 支持的语言

| 扩展名 | 语言 | 审查规范 |
|--------|------|---------|
| `.py` | Python | PEP8 |
| `.js` | JavaScript | ESLint/Prettier |
| `.ts` `.tsx` | TypeScript | ESLint/Prettier |
| `.go` | Go | Effective Go / gofmt |
| `.java` | Java | Google Java Style |
| `.rs` | Rust | rustfmt / Clippy |
| `.rb` | Ruby | RuboCop |
| `.php` | PHP | PSR-12 |
| `.c` `.cpp` `.h` | C/C++ | LLVM/Google Style |

## 📂 项目结构

```
.
├── .env.example               # 环境变量模板
├── .gitignore
├── .dockerignore
├── Dockerfile
├── docker-compose.yml
├── README.md
├── pyproject.toml
├── uv.lock
├── .github/
│   └── workflows/
│       └── pr-review.yml      # GitHub Actions PR 自动审查
├── src/
│   └── my_first_crew/
│       ├── config/
│       │   ├── agents.yaml    # 多语言 Agent 定义
│       │   └── tasks.yaml     # 多语言任务定义
│       ├── crew.py            # Crew 定义 + 自定义工具
│       ├── main.py            # 入口（含 PR 审查模式）
│       └── tools/
│           └── custom_tool.py
├── scripts/
│   └── fix_encoding.py        # 编码转换工具
├── task/                      # 待审查代码目录
└── skills/
    └── code-review/
```

## 🎯 核心设计

### 多智能体角色分工

| Agent | 职责 |
|-------|------|
| 多语言代码审查员 | 逻辑、错误处理、性能，自动识别语言 |
| 多语言代码风格官 | 命名规范、注释、格式，按语言适配规范 |
| 多语言安全审计员 | SQL注入、XSS、硬编码密钥，含 CWE 编号 |
| 报告汇总员 | 整合前三份报告，输出 Top 5 问题 + 总体评分 |

### 工作流程
```mermaid
graph LR
    A[代码目录] --> B[代码审查员]
    B --> C[代码风格官]
    C --> D[安全审计员]
    D --> E[报告汇总员]
    E --> F[Markdown报告]
```

## 🔧 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `DEEPSEEK_API_KEY` | DeepSeek API 密钥 | 必填 |
| `OPENAI_API_BASE` | API 地址 | `https://api.deepseek.com/v1` |
| `TARGET_DIR` | 待审查代码目录 | `./task` |
| `PR_NUMBER` | PR 编号（CI 模式） | - |
| `PR_TITLE` | PR 标题（CI 模式） | - |

## 📄 许可证

本项目采用 MIT 许可证。详情如下：
MIT License

Copyright (c) 2025 fff23142

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
