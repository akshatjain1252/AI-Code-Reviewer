"""
Node 5: Security Scanner
Scans code for security vulnerabilities and issues.
"""

import re
from typing import Optional
from uuid import uuid4

from src.graph.state import ReviewState, WorkflowStep, ParsedFile
from src.models.issue import Issue, IssueSeverity, IssueCategory, IssueLocation
from src.utils.logger import get_logger

logger = get_logger(__name__)


def security_scanner_node(state: ReviewState) -> ReviewState:
    """
    Step 5: Security Scanner
    
    This node:
    - Scans for hardcoded secrets
    - Detects security vulnerabilities
    - Checks for dangerous patterns
    - Identifies OWASP Top 10 issues
    
    Args:
        state: Current workflow state
        
    Returns:
        Updated state with security issues
    """
    logger.info(
        "Starting security scan",
        review_id=state.review_id,
        files_count=len(state.parsed_files)
    )
    
    state.current_step = WorkflowStep.SECURITY_SCAN
    security_issues = []
    secrets_found = []
    vulnerabilities = []
    
    # Performance settings
    MAX_FILE_SIZE = 100_000  # Skip files larger than 100KB
    MAX_ISSUES_PER_FILE = 20  # Limit issues per file
    
    try:
        for idx, parsed_file in enumerate(state.parsed_files):
            # Skip large files for performance
            if len(parsed_file.content) > MAX_FILE_SIZE:
                logger.debug("Skipping large file", file=parsed_file.path)
                continue
            
            language = parsed_file.language
            content = parsed_file.content
            
            # Get rules for this language
            ruleset = state.active_rules.get(language)
            if not ruleset:
                continue
            
            file_issues = []
            
            # Scan for secrets (fast patterns only)
            file_secrets = _scan_for_secrets_fast(parsed_file)
            secrets_found.extend(file_secrets)
            
            # Convert secrets to issues
            for secret in file_secrets[:MAX_ISSUES_PER_FILE]:
                issue = Issue(
                    id=f"SEC-{uuid4().hex[:8]}",
                    rule_id=secret["rule_id"],
                    title=f"Potential secret detected: {secret['type']}",
                    description=f"A potential {secret['type']} was found in the code. Secrets should never be committed to version control.",
                    severity=IssueSeverity.CRITICAL,
                    category=IssueCategory.SECURITY,
                    location=IssueLocation(
                        file_path=parsed_file.path,
                        start_line=secret["line"],
                    ),
                    code_snippet=secret.get("context", ""),
                    suggested_fix="Move this secret to environment variables or a secure secrets manager.",
                    references=[
                        "https://owasp.org/Top10/A07_2021-Identification_and_Authentication_Failures/"
                    ],
                    tags=["secrets", "owasp-a07"],
                )
                file_issues.append(issue)
            
            # Scan for vulnerabilities using rules (limit checks)
            for rule in ruleset.security_rules[:10]:  # Limit rules checked
                if len(file_issues) >= MAX_ISSUES_PER_FILE:
                    break
                issues = _check_security_rule_fast(parsed_file, rule)
                file_issues.extend(issues[:5])  # Limit per rule
            
            security_issues.extend(file_issues)
            vulnerabilities.extend(file_issues)
        
        state.security_issues = security_issues.copy()  # Use copy to prevent loop issues
        state.secrets_found = secrets_found
        state.vulnerabilities = [{"issue_id": v.id, "type": v.rule_id} for v in vulnerabilities]
        
        # Add to all issues (iterate over a copy to prevent infinite loop)
        for issue in list(security_issues):
            state.all_issues.append(issue)  # Add directly to avoid duplicate append
        
        logger.info(
            "Security scan complete",
            issues_found=len(security_issues),
            secrets_found=len(secrets_found)
        )
        
        state.mark_step_complete(WorkflowStep.SECURITY_SCAN)
        
    except Exception as e:
        logger.error("Security scan failed", error=str(e))
        state.add_error(f"Security scan failed: {str(e)}", WorkflowStep.SECURITY_SCAN)
    
    return state


def _scan_for_secrets_fast(parsed_file: ParsedFile) -> list[dict]:
    """Fast scan file for hardcoded secrets with simplified patterns."""
    
    secrets = []
    content = parsed_file.content
    lines = content.splitlines()
    
    # Simplified, fast secret patterns
    secret_patterns = [
        {
            "type": "AWS Access Key",
            "pattern": r"AKIA[0-9A-Z]{16}",
            "rule_id": "SECRET001",
        },
        {
            "type": "GitHub Token",
            "pattern": r"ghp_[a-zA-Z0-9]{36}",
            "rule_id": "SECRET003",
        },
        {
            "type": "Private Key",
            "pattern": r"-----BEGIN .*PRIVATE KEY-----",
            "rule_id": "SECRET005",
        },
        {
            "type": "Password Assignment",
            "pattern": r"(?:password|passwd|pwd)\s*=\s*['\"][^'\"]+['\"]",
            "rule_id": "SECRET007",
        },
    ]
    
    # Only scan first 1000 lines for performance
    for line_num, line in enumerate(lines[:1000], 1):
        stripped = line.strip()
        if not stripped or stripped.startswith(('#', '//', '/*', '*', '"""', "'''")):
            continue
        
        for pattern_info in secret_patterns:
            try:
                if re.search(pattern_info["pattern"], line, re.IGNORECASE):
                    context = line.strip()[:80]
                    secrets.append({
                        "type": pattern_info["type"],
                        "rule_id": pattern_info["rule_id"],
                        "line": line_num,
                        "context": context,
                    })
                    break  # One secret per line is enough
            except re.error:
                continue
    
    return secrets[:10]  # Cap secrets found


def _check_security_rule_fast(parsed_file: ParsedFile, rule: dict) -> list[Issue]:
    """Fast check a single security rule against the file."""
    
    issues = []
    content = parsed_file.content
    lines = content.splitlines()[:500]  # Only check first 500 lines
    
    patterns = rule.get("patterns", [])
    if isinstance(patterns, str):
        patterns = [patterns]
    
    for pattern in patterns[:3]:  # Limit patterns
        try:
            compiled = re.compile(pattern, re.IGNORECASE)
            for line_num, line in enumerate(lines, 1):
                if len(issues) >= 5:
                    break
                if compiled.search(line):
                    issue = Issue(
                        id=f"SEC-{uuid4().hex[:8]}",
                        rule_id=rule.get("id", "CUSTOM"),
                        title=rule.get("name", "Security Issue"),
                        description=rule.get("description", "A security issue was detected."),
                        severity=IssueSeverity[rule.get("severity", "HIGH")],
                        category=IssueCategory.SECURITY,
                        location=IssueLocation(
                            file_path=parsed_file.path,
                            start_line=line_num,
                        ),
                        code_snippet=line.strip()[:100],
                    )
                    issues.append(issue)
        except re.error:
            continue
    
    return issues


def _check_dangerous_functions(parsed_file: ParsedFile, functions: list[dict]) -> list[Issue]:
    """Check for usage of dangerous functions."""
    
    issues = []
    content = parsed_file.content
    lines = content.splitlines()
    
    for func_info in functions:
        func_name = func_info.get("name", "")
        pattern = rf"\b{re.escape(func_name)}\s*\("
        
        for line_num, line in enumerate(lines, 1):
            # Skip comments
            stripped = line.strip()
            if stripped.startswith(('#', '//', '/*', '*')):
                continue
            
            if re.search(pattern, line):
                issue = Issue(
                    id=f"SEC-{uuid4().hex[:8]}",
                    rule_id=f"DANGEROUS_{func_name.upper()}",
                    title=f"Dangerous function usage: {func_name}",
                    description=func_info.get("description", f"Usage of {func_name} can be dangerous."),
                    severity=IssueSeverity[func_info.get("severity", "HIGH")],
                    category=IssueCategory.SECURITY,
                    location=IssueLocation(
                        file_path=parsed_file.path,
                        start_line=line_num,
                    ),
                    code_snippet=line.strip()[:200],
                    suggested_fix=f"Consider using a safer alternative to {func_name}.",
                )
                issues.append(issue)
    
    return issues
