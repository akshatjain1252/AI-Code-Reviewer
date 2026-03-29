<div align="center">

# 🤖 AI Code Reviewer

### Automated, AI-powered pull request reviews — powered by LangGraph & Claude / AWS Bedrock

[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue?logo=python&logoColor=white)](https://python.org)
[![LangGraph](https://img.shields.io/badge/LangGraph-workflow-orange?logo=langchain&logoColor=white)](https://github.com/langchain-ai/langgraph)
[![Claude / Bedrock](https://img.shields.io/badge/LLM-Claude%20%7C%20Bedrock-purple?logo=amazonaws&logoColor=white)](https://aws.amazon.com/bedrock/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

</div>

---

> **AI Code Reviewer** is a production-ready code analysis pipeline that automatically reviews GitHub pull requests — catching security vulnerabilities, code quality issues, and style violations before they merge. It combines static analysis with a 10-step LangGraph agentic workflow and deep LLM reasoning to produce actionable, human-readable review comments posted directly on your PR.

---

## ✨ Features at a Glance

| Capability | Details |
|---|---|
| 🔁 **10-Step LangGraph Workflow** | End-to-end pipeline from repo scanning to GitHub PR comment |
| 🌐 **Multi-Language Support** | Python, JavaScript, TypeScript, Java, and more |
| 🔐 **Security Scanning** | OWASP checks, secret detection, dependency vulnerability scanning |
| 📊 **Quality Analysis** | Cyclomatic complexity, code smells, maintainability index |
| 🧠 **AI-Powered Review** | Deep analysis with Claude (Anthropic) or AWS Bedrock |
| 💬 **GitHub Integration** | Inline PR comments with structured Markdown/JSON reports |
| 🏆 **Graded Scoring** | Weighted scores across Security, Quality, Maintainability, and Best Practices |
| 🚀 **Flexible Deployment** | Local CLI, REST API, or automated GitHub webhook server |

---

## 🚀 Quick Start

### 1 — Clone & Install

```bash
git clone https://github.com/your-org/ai-code-reviewer.git
cd ai-code-reviewer

# Create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # macOS/Linux
venv\Scripts\activate           # Windows

# Install dependencies
pip install -r requirements.txt
```

### 2 — Configure Environment

```bash
cp .env.example .env
```

Open `.env` and fill in your credentials:

```env
# ── GitHub ─────────────────────────────────────
GITHUB_TOKEN=ghp_your_github_token
GITHUB_WEBHOOK_SECRET=your_webhook_secret   # only needed for webhook mode

# ── LLM — pick ONE provider ────────────────────
# Option A: Anthropic Claude
ANTHROPIC_API_KEY=sk-ant-your_key

# Option B: AWS Bedrock
USE_BEDROCK=true
AWS_ACCESS_KEY_ID=your_aws_key
AWS_SECRET_ACCESS_KEY=your_aws_secret
AWS_REGION=us-east-1
```

### 3 — Run

<details>
<summary><strong>📁 Analyze a Local Repository</strong></summary>

```bash
# Analyze current directory
python -m src.main analyze .

# Save report to file
python -m src.main analyze /path/to/repo -o report.md
```

</details>

<details>
<summary><strong>🔍 Review a GitHub Pull Request</strong></summary>

```bash
# Review PR #123 on owner/repo
python -m src.main review-pr owner/repo 123

# Pass a token explicitly
python -m src.main review-pr owner/repo 123 --token YOUR_TOKEN
```

</details>

<details>
<summary><strong>🌐 Start the Webhook Server (for automated reviews)</strong></summary>

```bash
python -m src.main server --port 5000
```

Then configure GitHub:

1. Go to your repo **Settings → Webhooks → Add webhook**
2. Set **Payload URL** to `http://your-server:5000/webhook`
3. Set **Content type** to `application/json`
4. Choose **Pull request** events
5. Set **Secret** to match `GITHUB_WEBHOOK_SECRET` in your `.env`

Every new PR will now be reviewed automatically.

</details>

---

## 🔄 How It Works — The 10-Step Pipeline

```
 PR Opened / Local Repo
        │
        ▼
┌─────────────────────────────────────────────────────────┐
│  Step 1 │ Repository Analyzer   — clone & index repo    │
│  Step 2 │ Language Detector     — detect langs & frames │
│  Step 3 │ Rule Engine Setup     — load rule configs     │
│  Step 4 │ Code Parser           — AST extraction        │
│  Step 5 │ Security Scanner      — SAST, secrets, CVEs   │
│  Step 6 │ Quality Analyzer      — complexity, smells    │
│  Step 7 │ AI Reviewer           — LLM deep analysis     │
│  Step 8 │ Scoring Engine        — weighted grade calc   │
│  Step 9 │ Report Generator      — Markdown / JSON       │
│  Step 10│ GitHub Publisher      — post PR review        │
└─────────────────────────────────────────────────────────┘
        │
        ▼
  Detailed PR comment posted on GitHub ✅
```

---

## 🏆 Scoring & Grading

The reviewer produces a **0–100 composite score** across four weighted dimensions:

| Category | Weight | What It Covers |
|---|---|---|
| 🔐 Security | **40%** | Vulnerabilities, hardcoded secrets, injection risks |
| 🐛 Quality | **25%** | Bugs, cyclomatic complexity, anti-patterns |
| 🧩 Maintainability | **20%** | Documentation, structure, readability |
| 📐 Best Practices | **15%** | Style, conventions, standards compliance |

**Letter grades:**

| Grade | Score | Meaning |
|---|---|---|
| 🟢 A | 90 – 100 | Excellent — ship it |
| 🔵 B | 80 – 89 | Good — minor suggestions |
| 🟡 C | 70 – 79 | Acceptable — address comments |
| 🟠 D | 60 – 69 | Needs improvement |
| 🔴 F | < 60 | Requires major rework |

---

## 📁 Project Structure

```
ai-code-reviewer/
├── src/
│   ├── main.py               ← CLI entry point
│   ├── config/
│   │   ├── settings.py       ← App-wide configuration
│   │   └── rules/            ← YAML rule definitions per language
│   ├── graph/
│   │   ├── workflow.py       ← LangGraph graph definition
│   │   ├── state.py          ← Shared workflow state
│   │   └── nodes/            ← One file per pipeline step (steps 1–10)
│   ├── analyzers/
│   │   ├── python_analyzer.py
│   │   ├── js_analyzer.py
│   │   ├── security/         ← Secrets, vulns, dependency checks
│   │   └── quality/          ← Complexity, style, pattern detection
│   ├── integrations/
│   │   ├── github_client.py  ← GitHub REST API wrapper
│   │   ├── llm_client.py     ← Anthropic / Bedrock abstraction
│   │   └── webhook_server.py ← Flask webhook listener
│   ├── models/               ← Pydantic data models
│   └── utils/                ← Logging, file & git helpers
├── cli/                      ← Click CLI commands
├── tests/                    ← Test suite
├── .env.example              ← Environment variable template
└── requirements.txt
```

---

## 🛠 API Reference

### Python API

```python
from src.main import analyze_repository, review_pull_request

# Analyze a local repository
result = analyze_repository("/path/to/repo")
print(f"Score: {result['score']}  Grade: {result['grade']}")

# Review a GitHub PR and post comments
result = review_pull_request(
    repo="owner/repo",
    pr_number=123,
    github_token="ghp_your_token"
)
```

### REST API (Webhook Server)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Health check |
| `POST` | `/review` | Trigger a review manually |
| `GET` | `/reviews/<id>` | Fetch review status / result |

```bash
# Manually trigger a review
curl -X POST http://localhost:5000/review \
  -H "Content-Type: application/json" \
  -d '{"repo": "owner/repo", "pr_number": 123}'
```

---

## 🧩 Custom Rules

Drop a YAML file into `src/config/rules/` to add your own checks:

```yaml
# src/config/rules/custom_rules.yaml
security:
  - id: CUSTOM001
    name: no_dangerous_eval
    description: "Disallow use of eval() with user input"
    severity: HIGH
    patterns:
      - "eval\\(.*request\\."
      - "eval\\(.*input\\("
```

---

## 💡 IDE Integration

**VS Code + GitHub Copilot workflow:**

```bash
# 1. Run a local analysis and save the report
python -m src.main analyze . -o review.md

# 2. Open review.md and share it with Copilot Chat
#    Ask: "Fix the issues listed in this review"

# 3. Optionally copy rules to your Copilot instructions
cp src/config/rules/python_rules.yaml .github/copilot-instructions.md
```

---

## 🤝 Contributing

Contributions are welcome! To get started:

1. Fork the repository
2. Create a feature branch: `git checkout -b feat/my-feature`
3. Commit your changes with clear messages
4. Open a pull request — the reviewer will automatically analyze it 🤖

Please ensure new code passes existing tests:

```bash
pytest tests/ -v
```

---

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.
