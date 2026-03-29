# AI PR Reviewer - Workflow and Architecture Guide

## Table of Contents
1. [System Overview](#system-overview)
2. [Architecture Diagram](#architecture-diagram)
3. [10-Step Workflow](#10-step-workflow)
4. [Data Flow](#data-flow)
5. [Complete Example: Start to End](#complete-example-start-to-end)
6. [Sample Output](#sample-output)
7. [Key Components](#key-components)

---

## System Overview

The AI PR Reviewer is an automated code review system built with **LangGraph** that analyzes repositories or pull requests through a 10-step workflow pipeline. It detects security vulnerabilities, code quality issues, and provides actionable recommendations.

### Key Features
- **10-Step Analysis Pipeline** - Comprehensive code review workflow
- **Multi-Language Support** - Python, JavaScript, TypeScript, etc.
- **Security Scanning** - Detects secrets, vulnerabilities, OWASP issues
- **Quality Analysis** - Code complexity, code smells, best practices
- **AI-Powered Review** - Optional LLM integration for deep analysis
- **Scoring System** - A+ to F grading with detailed metrics
- **Multiple Output Formats** - Markdown, JSON, GitHub PR comments

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           AI PR REVIEWER SYSTEM                              │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌─────────────┐     ┌─────────────────────────────────────────────────┐    │
│  │   INPUT     │     │              LANGGRAPH WORKFLOW                 │    │
│  │             │     │                                                  │    │
│  │ • Local Repo│────▶│  ┌───────┐   ┌───────┐   ┌───────┐   ┌───────┐ │    │
│  │ • GitHub PR │     │  │ Node  │──▶│ Node  │──▶│ Node  │──▶│ Node  │ │    │
│  │ • Webhook   │     │  │  1-4  │   │  5-6  │   │   7   │   │ 8-10  │ │    │
│  └─────────────┘     │  │Analyze│   │Security│   │  AI   │   │Report │ │    │
│                      │  └───────┘   │Quality │   │Review │   │Score  │ │    │
│                      │              └───────┘   └───────┘   └───────┘ │    │
│                      └─────────────────────────────────────────────────┘    │
│                                         │                                    │
│                                         ▼                                    │
│  ┌─────────────────────────────────────────────────────────────────────┐    │
│  │                           OUTPUT                                      │    │
│  │  • Review Report (Markdown/JSON)                                     │    │
│  │  • Score: 0-100 with Grade (A+ to F)                                 │    │
│  │  • Issues List (Security, Quality, Best Practices)                   │    │
│  │  • GitHub PR Comments (optional)                                     │    │
│  └─────────────────────────────────────────────────────────────────────┘    │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 10-Step Workflow

The workflow executes these 10 nodes sequentially:

```
START
  │
  ▼
┌─────────────────────────────────────────┐
│ 1. REPO ANALYZER                        │
│    • Scan repository structure          │
│    • Filter reviewable files            │
│    • Collect file metadata              │
└────────────────────┬────────────────────┘
                     ▼
┌─────────────────────────────────────────┐
│ 2. LANGUAGE DETECTOR                    │
│    • Detect programming languages       │
│    • Identify frameworks (Flask, etc.)  │
│    • Determine primary language         │
└────────────────────┬────────────────────┘
                     ▼
┌─────────────────────────────────────────┐
│ 3. RULE ENGINE                          │
│    • Load language-specific rules       │
│    • Configure security rules           │
│    • Set up quality checks              │
└────────────────────┬────────────────────┘
                     ▼
┌─────────────────────────────────────────┐
│ 4. CODE PARSER                          │
│    • Parse source files                 │
│    • Extract AST information            │
│    • Identify functions, classes        │
└────────────────────┬────────────────────┘
                     ▼
┌─────────────────────────────────────────┐
│ 5. SECURITY SCANNER                     │
│    • Detect hardcoded secrets           │
│    • Check for vulnerabilities          │
│    • OWASP Top 10 analysis              │
└────────────────────┬────────────────────┘
                     ▼
┌─────────────────────────────────────────┐
│ 6. QUALITY ANALYZER                     │
│    • Calculate code complexity          │
│    • Detect code smells                 │
│    • Check best practices               │
└────────────────────┬────────────────────┘
                     ▼
┌─────────────────────────────────────────┐
│ 7. AI REVIEWER (Optional)               │
│    • LLM-powered deep analysis          │
│    • Generate insights                  │
│    • Provide recommendations            │
└────────────────────┬────────────────────┘
                     ▼
┌─────────────────────────────────────────┐
│ 8. SCORING ENGINE                       │
│    • Calculate security score           │
│    • Calculate quality score            │
│    • Compute overall grade              │
└────────────────────┬────────────────────┘
                     ▼
┌─────────────────────────────────────────┐
│ 9. REPORT GENERATOR                     │
│    • Generate detailed report           │
│    • Format for Markdown/JSON           │
│    • Create summary                     │
└────────────────────┬────────────────────┘
                     ▼
┌─────────────────────────────────────────┐
│ 10. GITHUB PUBLISHER (Optional)         │
│    • Post comments to PR                │
│    • Add review status                  │
│    • Create inline comments             │
└────────────────────┬────────────────────┘
                     ▼
                   END
```

---

## Data Flow

### State Object (ReviewState)
The workflow passes a `ReviewState` object through each node:

```python
@dataclass
class ReviewState:
    # Identity
    review_id: str              # Unique review identifier
    review_type: ReviewType     # REPOSITORY or PULL_REQUEST
    
    # Input
    repo_url: str               # GitHub repository URL
    repo_local_path: str        # Local path to repository
    pr_number: int              # PR number (if applicable)
    
    # Analysis Results
    files_to_review: list       # Files selected for review
    parsed_files: list          # Parsed file information
    detected_languages: dict    # {"python": 44, "js": 10}
    primary_language: str       # "python"
    
    # Issues Found
    security_issues: list       # Security vulnerabilities
    quality_issues: list        # Code quality problems
    ai_issues: list             # AI-detected issues
    all_issues: list            # Combined issues
    
    # Scores
    scores: Scores              # Security, quality, overall scores
    
    # Output
    report: Report              # Final report object
```

### Issue Structure
```python
@dataclass
class Issue:
    id: str                     # "SEC-abc12345"
    rule_id: str                # "SECRET001"
    title: str                  # "Potential secret detected"
    description: str            # Detailed description
    severity: IssueSeverity     # CRITICAL, HIGH, MEDIUM, LOW
    category: IssueCategory     # SECURITY, QUALITY, etc.
    location: IssueLocation     # File path and line number
    code_snippet: str           # Relevant code
    suggested_fix: str          # How to fix
```

---

## Complete Example: Start to End

### Step 1: Initialize
```powershell
# Navigate and activate environment
cd "c:\Users\akshaja3\CISCO Projects\AI Code Review Automation"
.\venv\Scripts\Activate.ps1
```

### Step 2: Run Analysis via CLI
```powershell
python -m cli.commands analyze . --format markdown
```

### Step 3: What Happens Internally

```
[14:00:01] Starting review workflow
           review_id=abc12345 review_type=repository

[14:00:01] Node 1: Repository Analysis
           • Scanning directory: .
           • Found 52 total files
           • Selected 44 reviewable files

[14:00:01] Node 2: Language Detection
           • Languages: {python: 44}
           • Primary language: python
           • Frameworks: [flask, pytest, django]

[14:00:01] Node 3: Rule Engine Setup
           • Loading Python rules
           • Security rules: 14
           • Quality rules: 5
           • Total rules configured: 29

[14:00:01] Node 4: Code Parsing
           • Parsing 44 files
           • Extracting functions, classes, imports
           • Parse complete: 44 files processed

[14:00:01] Node 5: Security Scanning
           • Scanning for secrets
           • Checking vulnerabilities
           • Found: 7 security issues, 2 secrets

[14:00:02] Node 6: Quality Analysis
           • Analyzing complexity
           • Detecting code smells
           • Found: 170 quality issues, 75 code smells

[14:00:02] Node 7: AI Review
           • [Warning] No LLM client available
           • Using fallback analysis
           • Generated basic recommendations

[14:00:02] Node 8: Scoring
           • Security Score: 85.8/100
           • Quality Score: 33.5/100
           • Maintainability: 57.4/100
           • Best Practices: 100.0/100
           • Overall Score: 69.2/100
           • Grade: D

[14:00:02] Node 9: Report Generation
           • Creating summary
           • Formatting issues
           • Report generated

[14:00:02] Node 10: GitHub Publisher
           • [Skipped] Local review only
           • No PR to update

[14:00:02] Workflow Complete!
           • Total issues: 177
           • Final grade: D
           • Time elapsed: 1.2 seconds
```

### Step 4: View Results

The CLI displays:
```
╭─────────────────────────────── Review Results ───────────────────────────────╮
│                                                                              │
│ Score: 69/100 (Grade: D)                                                     │
│ Files Analyzed: 44                                                           │
│ Issues Found: 177                                                            │
│                                                                              │
│   • Critical: 2                                                              │
│   • High: 5                                                                  │
│   • Medium: 22                                                               │
│   • Low: 148                                                                 │
│                                                                              │
╰──────────────────────────────────────────────────────────────────────────────╯

                              Issues Found
┏━━━━━━━━━━┳━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Severity ┃ Category        ┃ File                   ┃ Title                  ┃
┡━━━━━━━━━━╇━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━┩
│ CRITICAL │ security        │ src/analyzers/...      │ Potential secret       │
│          │                 │                        │ detected: Private Key  │
│ HIGH     │ security        │ src/graph/workflow.py  │ weak_cryptography      │
│ MEDIUM   │ quality         │ cli/commands.py:220    │ Function too long      │
│ LOW      │ maintainability │ cli/commands.py:135    │ Magic number detected  │
└──────────┴─────────────────┴────────────────────────┴────────────────────────┘
...and 173 more issues

Recommendations:
  1. Review and address all critical security issues before merging
  2. Consider adding more inline documentation
  3. Ensure adequate test coverage for new code
  4. Review complexity metrics and refactor where needed
  5. Follow consistent coding standards across the codebase
```

---

## Sample Output

### JSON Output
```json
{
  "review_id": "abc12345-def6-7890",
  "score": 69.175,
  "grade": "D",
  "files_analyzed": 44,
  "summary": {
    "critical": 2,
    "high": 5,
    "medium": 22,
    "low": 148,
    "total": 177
  },
  "scores": {
    "security": 85.8,
    "quality": 33.5,
    "maintainability": 57.4,
    "best_practices": 100.0,
    "overall": 69.175
  },
  "issues": [
    {
      "id": "SEC-abc12345",
      "severity": "CRITICAL",
      "category": "security",
      "title": "Potential secret detected: Private Key",
      "file": "src/analyzers/security/secrets_detector.py",
      "line": 45,
      "description": "A potential Private Key was found in the code.",
      "suggested_fix": "Move this secret to environment variables."
    }
  ]
}
```

### Markdown Report
```markdown
# Code Review Report

## Summary
- **Review ID:** abc12345-def6-7890
- **Score:** 69/100 (Grade: D)
- **Files Analyzed:** 44
- **Total Issues:** 177

## Score Breakdown
| Category        | Score  |
|-----------------|--------|
| Security        | 85.8   |
| Quality         | 33.5   |
| Maintainability | 57.4   |
| Best Practices  | 100.0  |
| **Overall**     | **69.2** |

## Critical Issues
### 1. Potential secret detected: Private Key
- **File:** src/analyzers/security/secrets_detector.py:45
- **Severity:** CRITICAL
- **Description:** A potential Private Key was found in the code.
- **Fix:** Move this secret to environment variables.

## Recommendations
1. Address all critical security issues immediately
2. Refactor complex functions (>50 lines)
3. Add unit tests for uncovered code
```

---

## Key Components

### File Structure
```
AI Code Review Automation/
├── src/
│   ├── graph/
│   │   ├── workflow.py       # LangGraph workflow definition
│   │   ├── state.py          # ReviewState dataclass
│   │   └── nodes/            # 10 workflow nodes
│   │       ├── repo_analyzer.py
│   │       ├── language_detector.py
│   │       ├── rule_engine.py
│   │       ├── code_parser.py
│   │       ├── security_scanner.py
│   │       ├── quality_analyzer.py
│   │       ├── ai_reviewer.py
│   │       ├── scoring_engine.py
│   │       ├── report_generator.py
│   │       └── github_publisher.py
│   ├── models/
│   │   ├── issue.py          # Issue data model
│   │   ├── review.py         # Review types
│   │   └── report.py         # Report model
│   ├── config/
│   │   ├── settings.py       # Configuration
│   │   └── rules/            # YAML rule definitions
│   │       ├── python_rules.yaml
│   │       ├── javascript_rules.yaml
│   │       └── security_rules.yaml
│   └── integrations/
│       ├── github_client.py  # GitHub API
│       ├── llm_client.py     # LLM integration
│       └── webhook_server.py # Flask webhook
├── cli/
│   └── commands.py           # CLI interface
├── tests/
│   └── test_workflow.py      # Test suite
└── docs/
    ├── SETUP_AND_RUN.md      # Setup guide
    └── WORKFLOW_GUIDE.md     # This document
```

### Scoring Formula
```
Overall Score = (Security × 0.30) + (Quality × 0.25) + 
                (Maintainability × 0.25) + (Best Practices × 0.20)

Grade Mapping:
  A+: 95-100    A: 90-94     B+: 85-89
  B:  80-84     C+: 75-79    C:  70-74
  D:  60-69     F:  0-59
```

### Issue Severity Levels
| Level    | Impact    | Scoring Penalty |
|----------|-----------|-----------------|
| CRITICAL | Blocking  | -10 points      |
| HIGH     | Serious   | -5 points       |
| MEDIUM   | Moderate  | -2 points       |
| LOW      | Minor     | -0.5 points     |

---

## Quick Reference

```powershell
# Setup
cd "c:\Users\akshaja3\CISCO Projects\AI Code Review Automation"
.\venv\Scripts\Activate.ps1

# Analyze local repo
python -m cli.commands analyze .

# Analyze with output file
python -m cli.commands analyze . --format markdown --output report.md

# Run tests
python -m pytest tests/ -v

# Review GitHub PR
python -m cli.commands review-pr owner/repo 123
```

**The workflow is now fully operational and ready for code reviews!**
