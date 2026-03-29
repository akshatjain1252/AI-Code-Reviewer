# AI PR Reviewer - Setup and Run Guide

## Table of Contents
1. [Prerequisites](#prerequisites)
2. [Installation](#installation)
3. [Configuration](#configuration)
4. [Running the Application](#running-the-application)
5. [Testing](#testing)
6. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### Required Software
- **Python 3.11+** - [Download Python](https://www.python.org/downloads/)
- **Git** - [Download Git](https://git-scm.com/downloads)
- **pip** - Comes with Python installation

### Optional (for full features)
- **AWS Account** - For AWS Bedrock LLM integration
- **GitHub Personal Access Token** - For PR review automation

### Verify Installation
```powershell
# Check Python version (must be 3.11+)
python --version

# Check pip
pip --version

# Check Git
git --version
```

---

## Installation

### Step 1: Clone or Navigate to Project
```powershell
cd "c:\Users\akshaja3\CISCO Projects\AI Code Review Automation"
```

### Step 2: Create Virtual Environment
```powershell
# Create virtual environment
python -m venv venv

# Activate virtual environment (Windows PowerShell)
.\venv\Scripts\Activate.ps1

# For Command Prompt use:
# .\venv\Scripts\activate.bat

# For Unix/macOS use:
# source venv/bin/activate
```

### Step 3: Install Dependencies
```powershell
# Install all required packages
pip install langgraph langchain langchain-anthropic langchain-aws
pip install pydantic pydantic-settings
pip install PyGithub gitpython
pip install flask click rich
pip install structlog pyyaml
pip install pytest pytest-asyncio
```

Or install from requirements (if available):
```powershell
pip install -r requirements.txt
```

### Step 4: Verify Installation
```powershell
# Test imports
python -c "from src.graph.workflow import create_review_workflow; print('Success!')"
```

---

## Configuration

### Environment Variables

Create a `.env` file in the project root:

```env
# GitHub Configuration (optional - for PR reviews)
GITHUB_TOKEN=your_github_personal_access_token

# AWS Bedrock Configuration (optional - for AI-powered reviews)
AWS_ACCESS_KEY_ID=your_aws_access_key
AWS_SECRET_ACCESS_KEY=your_aws_secret_key
AWS_REGION=us-east-1

# Anthropic Configuration (alternative to AWS)
ANTHROPIC_API_KEY=your_anthropic_api_key

# Application Settings
LOG_LEVEL=INFO
MAX_FILE_SIZE_KB=500
MAX_FILES_TO_REVIEW=100
```

### Without LLM (Basic Mode)
The application works without AWS/Anthropic keys - it will use rule-based analysis only and show a warning:
```
[warning] No LLM client available, using fallback analysis
```

---

## Running the Application

### Option 1: CLI - Analyze Local Repository

```powershell
# Activate virtual environment first
.\venv\Scripts\Activate.ps1

# Analyze current directory
python -m cli.commands analyze .

# Analyze with markdown output
python -m cli.commands analyze . --format markdown

# Analyze and save report to file
python -m cli.commands analyze . --format markdown --output report.md

# Analyze specific directory
python -m cli.commands analyze "C:\path\to\your\project"
```

### Option 2: CLI - Review a PR

```powershell
# Review a GitHub PR (requires GITHUB_TOKEN)
python -m cli.commands review-pr owner/repo 123

# Example
python -m cli.commands review-pr microsoft/vscode 12345
```

### Option 3: Start Webhook Server

```powershell
# Start the webhook server for automated PR reviews
python -m cli.commands server --port 5000

# The server will listen for GitHub webhook events
```

### Option 4: Python API

```python
from src.graph.workflow import create_review_workflow
from src.graph.state import create_initial_state
from src.models.review import ReviewType

# Create workflow
workflow = create_review_workflow()

# Create initial state for local repository
state = create_initial_state(
    ReviewType.REPOSITORY,
    repo_local_path="."
)

# Run the workflow
result = workflow.invoke(state)

# Access results
print(f"Grade: {result['scores'].grade}")
print(f"Score: {result['scores'].overall_score}")
print(f"Issues: {len(result['all_issues'])}")
```

---

## Testing

### Run All Tests
```powershell
# Activate virtual environment
.\venv\Scripts\Activate.ps1

# Run all tests
python -m pytest tests/ -v

# Run specific test file
python -m pytest tests/test_workflow.py -v

# Run with output capture disabled (see print statements)
python -m pytest tests/test_workflow.py -v -s
```

### Run Individual Test Classes
```powershell
# Test state management
python -m pytest tests/test_workflow.py::TestReviewState -v

# Test workflow nodes
python -m pytest tests/test_workflow.py::TestNodes -v

# Test full workflow
python -m pytest tests/test_workflow.py::TestWorkflow -v
```

### Quick Validation Test
```powershell
# Quick test to verify everything works
python -c "
from src.graph.workflow import create_review_workflow
from src.graph.state import create_initial_state
from src.models.review import ReviewType

workflow = create_review_workflow()
state = create_initial_state(ReviewType.REPOSITORY, repo_local_path='.')
result = workflow.invoke(state)
print(f'Grade: {result[\"scores\"].grade}')
print(f'Issues found: {len(result[\"all_issues\"])}')
print('All tests passed!')
"
```

### Expected Test Output
```
============================= test session starts =============================
platform win32 -- Python 3.11.8, pytest-9.0.2
collected 11 items

tests/test_workflow.py::TestReviewState::test_create_initial_state_repository PASSED
tests/test_workflow.py::TestReviewState::test_create_initial_state_pr PASSED
tests/test_workflow.py::TestReviewState::test_add_issue PASSED
tests/test_workflow.py::TestParsedFile::test_create_parsed_file PASSED
tests/test_workflow.py::TestRuleSet::test_create_ruleset PASSED
tests/test_workflow.py::TestWorkflow::test_create_workflow PASSED
tests/test_workflow.py::TestWorkflow::test_workflow_execution PASSED
tests/test_workflow.py::TestNodes::test_repo_analyzer_node PASSED
tests/test_workflow.py::TestNodes::test_language_detector_node PASSED
tests/test_workflow.py::TestNodes::test_security_scanner_node PASSED
tests/test_workflow.py::TestNodes::test_scoring_engine_node PASSED

============================= 11 passed in 6.31s ==============================
```

---

## Troubleshooting

### Common Issues

#### 1. Module Not Found Error
```
ModuleNotFoundError: No module named 'langgraph'
```
**Solution:** Activate virtual environment first:
```powershell
.\venv\Scripts\Activate.ps1
```

#### 2. PowerShell Execution Policy Error
```
cannot be loaded because running scripts is disabled on this system
```
**Solution:** Run PowerShell as Administrator and execute:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

#### 3. Python Version Error
```
Python 3.11+ is required
```
**Solution:** Install Python 3.11 or higher from python.org

#### 4. Import Errors
```
ImportError: cannot import name 'X' from 'Y'
```
**Solution:** Reinstall dependencies:
```powershell
pip install --upgrade langgraph langchain pydantic
```

#### 5. Slow Performance
If analysis takes too long:
- Reduce `MAX_FILES_TO_REVIEW` in settings
- Skip large files by setting `MAX_FILE_SIZE_KB`
- Use `--format json` for faster output

### Getting Help

1. Check the logs in console output
2. Run with debug logging:
   ```powershell
   $env:LOG_LEVEL="DEBUG"
   python -m cli.commands analyze .
   ```
3. Run individual nodes to isolate issues

---

## Quick Start Summary

```powershell
# 1. Navigate to project
cd "c:\Users\akshaja3\CISCO Projects\AI Code Review Automation"

# 2. Create and activate virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install langgraph langchain langchain-anthropic pydantic pydantic-settings PyGithub gitpython flask click rich structlog pyyaml pytest

# 4. Run analysis
python -m cli.commands analyze . --format markdown

# 5. Run tests
python -m pytest tests/ -v
```

**That's it! You're ready to use the AI PR Reviewer.**

---

## Webhook Setup for Automated PR Reviews

This section explains how to set up automatic PR reviews for **any GitHub repository** using webhooks.

### How It Works

```
┌─────────────────┐       ┌─────────────────┐       ┌─────────────────┐
│  GitHub Repo    │──────▶│  Your Server    │──────▶│  GitHub Repo    │
│  (PR Created)   │ POST  │  (Webhook)      │ API   │  (Review Posted)│
└─────────────────┘       └─────────────────┘       └─────────────────┘
```

1. Developer creates/updates a PR
2. GitHub sends webhook to your server
3. Server runs analysis workflow
4. Server posts review comments back to PR

### Step 1: Create GitHub Personal Access Token

1. Go to GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic)
2. Click "Generate new token (classic)"
3. Select scopes:
   - `repo` (Full control of private repositories)
   - `write:discussion` (Read and write discussions)
4. Copy the token (starts with `ghp_`)

### Step 2: Configure Environment

Create `.env` file:
```env
# Required for PR reviews
GITHUB_TOKEN=ghp_your_personal_access_token

# Optional: Webhook secret for security
GITHUB_WEBHOOK_SECRET=your_random_secret_string

# Optional: Minimum lines changed to trigger review (default: 10)
MIN_LINES_FOR_REVIEW=10

# Optional: AWS Bedrock for AI-powered reviews
AWS_ACCESS_KEY_ID=your_aws_key
AWS_SECRET_ACCESS_KEY=your_aws_secret
AWS_REGION=us-east-1
```

### Step 3: Start the Webhook Server

```powershell
# Activate environment
.\venv\Scripts\Activate.ps1

# Start server on port 5000
python -m cli.commands server --port 5000

# Server will show:
# * Running on http://0.0.0.0:5000
# * Webhook endpoint: http://your-server:5000/webhook
```

### Step 4: Expose Server to Internet

For GitHub to reach your server, you need a public URL. Options:

**Option A: ngrok (Development/Testing)**
```powershell
# Install ngrok: https://ngrok.com/download
ngrok http 5000

# Copy the forwarding URL, e.g.:
# https://abc123.ngrok.io
```

**Option B: Cloud Deployment (Production)**
- Deploy to AWS EC2, Azure VM, Google Cloud, etc.
- Use your server's public IP or domain

### Step 5: Configure GitHub Webhook

1. Go to your GitHub repository → Settings → Webhooks → Add webhook

2. Configure webhook:
   ```
   Payload URL: https://your-server.com/webhook  (or ngrok URL)
   Content type: application/json
   Secret: your_random_secret_string  (same as GITHUB_WEBHOOK_SECRET)
   ```

3. Select events:
   - ☑️ Pull requests
   - (Optional) ☑️ Pull request reviews

4. Click "Add webhook"

5. GitHub will send a ping - check "Recent Deliveries" for green checkmark ✓

### Step 6: Test the Integration

1. Create a test PR in your repository
2. Watch server logs for incoming webhook
3. Check PR for review comments

**Expected Server Logs:**
```
[info] Received webhook event=pull_request delivery_id=abc123
[info] Processing PR repo=owner/repo pr=1 action=opened
[info] Starting review workflow review_id=xyz789
[info] Review completed score=75.5
[info] Posted review comment comment_id=123456
[info] Created PR review review_id=789012 event=COMMENT
```

**PR Will Show:**
- Summary comment with score and grade
- Inline comments on critical/high issues
- Review status (Approve/Request Changes/Comment)

### Webhook API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/webhook` | POST | GitHub webhook receiver |
| `/health` | GET | Health check |
| `/review` | POST | Manual review trigger |
| `/reviews/<id>` | GET | Get review status |

### Manual Review via API

```bash
# Trigger review manually
curl -X POST http://localhost:5000/review \
  -H "Content-Type: application/json" \
  -d '{"repo": "owner/repo", "pr_number": 123}'

# Check review status
curl http://localhost:5000/reviews/abc123
```

### Skip Review Options

Add these labels to a PR to skip review:
- `skip-review` - Skips automated review entirely

Configure minimum changes in `.env`:
```env
MIN_LINES_FOR_REVIEW=50  # Skip PRs with fewer than 50 lines changed
```

### Review Actions

The reviewer automatically sets PR review status:

| Condition | Review Status |
|-----------|---------------|
| Critical issues found | REQUEST_CHANGES |
| Score < 60 | REQUEST_CHANGES |
| Score 60-79 | COMMENT |
| Score >= 80 | APPROVE |

### Example PR Comment

```markdown
## 🔍 AI Code Review

**Score:** 75/100 (Grade: C)

### Summary
- Files Analyzed: 12
- Issues Found: 8
  - Critical: 0
  - High: 2
  - Medium: 4
  - Low: 2

### Issues
1. **[HIGH]** Potential SQL injection in `db/queries.py:45`
2. **[HIGH]** Hardcoded API key in `config.py:12`
3. **[MEDIUM]** Function too complex in `utils.py:89`

### Recommendations
1. Use parameterized queries for database operations
2. Move secrets to environment variables
3. Consider refactoring complex functions
```

### Troubleshooting Webhooks

**Webhook not receiving events:**
- Check webhook URL is accessible (test with curl)
- Verify webhook is active in GitHub settings
- Check "Recent Deliveries" for errors

**401 Invalid Signature:**
- Ensure `GITHUB_WEBHOOK_SECRET` matches webhook secret in GitHub

**Review not posting:**
- Verify `GITHUB_TOKEN` has `repo` scope
- Check token isn't expired
- Ensure token has access to the repository

**Server crashes:**
- Check logs for Python errors
- Ensure all dependencies are installed
- Verify `.env` file is loaded
