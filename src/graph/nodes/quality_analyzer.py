"""
Node 6: Quality Analyzer
Analyzes code quality, complexity, and maintainability.
"""

import re
from typing import Optional
from uuid import uuid4

from src.graph.state import ReviewState, WorkflowStep, ParsedFile
from src.models.issue import Issue, IssueSeverity, IssueCategory, IssueLocation
from src.utils.logger import get_logger
from src.config.settings import RulesConfig

logger = get_logger(__name__)


def quality_analyzer_node(state: ReviewState) -> ReviewState:
    """
    Step 6: Quality Analyzer
    
    This node:
    - Analyzes code complexity
    - Checks for code smells
    - Evaluates maintainability
    - Checks best practices
    
    Args:
        state: Current workflow state
        
    Returns:
        Updated state with quality issues
    """
    logger.info(
        "Starting quality analysis",
        review_id=state.review_id,
        files_count=len(state.parsed_files)
    )
    
    state.current_step = WorkflowStep.QUALITY_ANALYSIS
    rules_config = RulesConfig()
    
    quality_issues = []
    complexity_metrics = {}
    code_smells = []
    
    try:
        for parsed_file in state.parsed_files:
            language = parsed_file.language
            
            # Get rules for this language
            ruleset = state.active_rules.get(language)
            
            # Analyze complexity
            file_complexity = _analyze_complexity(parsed_file, rules_config)
            complexity_metrics[parsed_file.path] = file_complexity
            
            # Check complexity issues
            complexity_issues = _check_complexity_issues(parsed_file, file_complexity, rules_config)
            quality_issues.extend(complexity_issues)
            
            # Check for code smells
            smell_issues = _detect_code_smells(parsed_file, rules_config)
            code_smells.extend([{"file": parsed_file.path, "type": i.rule_id} for i in smell_issues])
            quality_issues.extend(smell_issues)
            
            # Apply quality rules
            if ruleset:
                for rule in ruleset.quality_rules:
                    issues = _check_quality_rule(parsed_file, rule)
                    quality_issues.extend(issues)
                
                # Apply best practices rules
                for rule in ruleset.best_practice_rules:
                    issues = _check_quality_rule(parsed_file, rule)
                    quality_issues.extend(issues)
                
                # Apply maintainability rules
                for rule in ruleset.maintainability_rules:
                    issues = _check_quality_rule(parsed_file, rule)
                    quality_issues.extend(issues)
        
        state.quality_issues = quality_issues.copy()  # Use copy to prevent loop issues
        state.complexity_metrics = complexity_metrics
        state.code_smells = code_smells
        
        # Add to all issues (direct append to avoid infinite loop via add_issue)
        for issue in list(quality_issues):
            state.all_issues.append(issue)
        
        logger.info(
            "Quality analysis complete",
            issues_found=len(quality_issues),
            code_smells=len(code_smells)
        )
        
        state.mark_step_complete(WorkflowStep.QUALITY_ANALYSIS)
        
    except Exception as e:
        logger.error("Quality analysis failed", error=str(e))
        state.add_error(f"Quality analysis failed: {str(e)}", WorkflowStep.QUALITY_ANALYSIS)
    
    return state


def _analyze_complexity(parsed_file: ParsedFile, rules_config: RulesConfig) -> dict:
    """Analyze file complexity metrics."""
    
    lines_info = parsed_file.lines_info or {}
    complexity_info = parsed_file.complexity or {}
    
    metrics = {
        "total_lines": lines_info.get("total", 0),
        "code_lines": lines_info.get("code", 0),
        "comment_lines": lines_info.get("comment", 0),
        "blank_lines": lines_info.get("blank", 0),
        "functions_count": len(parsed_file.functions),
        "classes_count": len(parsed_file.classes),
        "imports_count": len(parsed_file.imports),
        "cyclomatic_complexity": complexity_info.get("cyclomatic", 1),
        "max_function_complexity": 1,
        "avg_function_length": 0,
        "max_function_length": 0,
    }
    
    # Calculate function metrics
    if parsed_file.functions:
        function_lengths = []
        function_complexities = []
        
        for func in parsed_file.functions:
            if isinstance(func, dict):
                start = func.get("start_line", 0)
                end = func.get("end_line", start)
                length = end - start + 1
                function_lengths.append(length)
                
                complexity = func.get("complexity", 1)
                function_complexities.append(complexity)
        
        if function_lengths:
            metrics["avg_function_length"] = sum(function_lengths) / len(function_lengths)
            metrics["max_function_length"] = max(function_lengths)
        
        if function_complexities:
            metrics["max_function_complexity"] = max(function_complexities)
    
    # Calculate comment ratio
    if metrics["code_lines"] > 0:
        metrics["comment_ratio"] = metrics["comment_lines"] / metrics["code_lines"]
    else:
        metrics["comment_ratio"] = 0
    
    return metrics


def _check_complexity_issues(
    parsed_file: ParsedFile,
    complexity: dict,
    rules_config: RulesConfig,
) -> list[Issue]:
    """Check for complexity-related issues."""
    
    issues = []
    
    # Check file length
    if complexity["total_lines"] > rules_config.MAX_FILE_LENGTH:
        issues.append(Issue(
            id=f"QUA-{uuid4().hex[:8]}",
            rule_id="QUA001",
            title="File too long",
            description=f"File has {complexity['total_lines']} lines, exceeding the recommended maximum of {rules_config.MAX_FILE_LENGTH}.",
            severity=IssueSeverity.MEDIUM,
            category=IssueCategory.MAINTAINABILITY,
            location=IssueLocation(file_path=parsed_file.path, start_line=1),
            suggested_fix="Consider breaking this file into smaller, focused modules.",
        ))
    
    # Check function length
    for func in parsed_file.functions:
        if isinstance(func, dict):
            start = func.get("start_line", 0)
            end = func.get("end_line", start)
            length = end - start + 1
            
            if length > rules_config.MAX_FUNCTION_LENGTH:
                issues.append(Issue(
                    id=f"QUA-{uuid4().hex[:8]}",
                    rule_id="QUA002",
                    title=f"Function too long: {func.get('name', 'unknown')}",
                    description=f"Function has {length} lines, exceeding the recommended maximum of {rules_config.MAX_FUNCTION_LENGTH}.",
                    severity=IssueSeverity.MEDIUM,
                    category=IssueCategory.QUALITY,
                    location=IssueLocation(
                        file_path=parsed_file.path,
                        start_line=start,
                        end_line=end,
                    ),
                    suggested_fix="Break this function into smaller, single-purpose functions.",
                ))
            
            # Check complexity
            func_complexity = func.get("complexity", 1)
            thresholds = rules_config.COMPLEXITY_THRESHOLDS
            
            if func_complexity > thresholds["high"]:
                issues.append(Issue(
                    id=f"QUA-{uuid4().hex[:8]}",
                    rule_id="QUA003",
                    title=f"High cyclomatic complexity: {func.get('name', 'unknown')}",
                    description=f"Function has cyclomatic complexity of {func_complexity}, which makes it hard to test and maintain.",
                    severity=IssueSeverity.HIGH if func_complexity > thresholds["very_high"] else IssueSeverity.MEDIUM,
                    category=IssueCategory.QUALITY,
                    location=IssueLocation(
                        file_path=parsed_file.path,
                        start_line=start,
                    ),
                    suggested_fix="Reduce complexity by extracting helper functions or simplifying conditional logic.",
                ))
    
    return issues


def _detect_code_smells(parsed_file: ParsedFile, rules_config: RulesConfig) -> list[Issue]:
    """Detect common code smells."""
    
    issues = []
    content = parsed_file.content
    lines = content.splitlines()
    language = parsed_file.language
    
    # TODO/FIXME comments
    for line_num, line in enumerate(lines, 1):
        for marker in ["TODO", "FIXME", "HACK", "XXX", "BUG"]:
            if marker in line.upper() and ("#" in line or "//" in line):
                issues.append(Issue(
                    id=f"QUA-{uuid4().hex[:8]}",
                    rule_id="QUA_TODO",
                    title=f"{marker} comment found",
                    description=f"Found {marker} comment indicating incomplete or problematic code.",
                    severity=IssueSeverity.LOW,
                    category=IssueCategory.MAINTAINABILITY,
                    location=IssueLocation(file_path=parsed_file.path, start_line=line_num),
                    code_snippet=line.strip()[:100],
                ))
                break
    
    # Magic numbers (excluding common ones like 0, 1, 2, 100)
    magic_pattern = r"(?<![a-zA-Z_\d])(\d{3,})(?![a-zA-Z_\d])"
    for line_num, line in enumerate(lines, 1):
        # Skip comments and strings
        if line.strip().startswith(('#', '//', '/*', '*')):
            continue
        
        matches = re.findall(magic_pattern, line)
        for match in matches:
            issues.append(Issue(
                id=f"QUA-{uuid4().hex[:8]}",
                rule_id="QUA_MAGIC",
                title="Magic number detected",
                description=f"Magic number {match} found. Consider using a named constant.",
                severity=IssueSeverity.LOW,
                category=IssueCategory.MAINTAINABILITY,
                location=IssueLocation(file_path=parsed_file.path, start_line=line_num),
                suggested_fix=f"Define a constant with a descriptive name for {match}.",
            ))
    
    # Python-specific code smells
    if language == "python":
        # Bare except
        for line_num, line in enumerate(lines, 1):
            if re.search(r"except\s*:", line):
                issues.append(Issue(
                    id=f"QUA-{uuid4().hex[:8]}",
                    rule_id="QUA_BARE_EXCEPT",
                    title="Bare except clause",
                    description="Bare except clause catches all exceptions including system-exiting ones.",
                    severity=IssueSeverity.MEDIUM,
                    category=IssueCategory.BEST_PRACTICES,
                    location=IssueLocation(file_path=parsed_file.path, start_line=line_num),
                    suggested_fix="Catch specific exceptions instead of using bare except.",
                ))
        
        # Mutable default argument
        for line_num, line in enumerate(lines, 1):
            if re.search(r"def\s+\w+\s*\([^)]*=\s*\[\]", line) or \
               re.search(r"def\s+\w+\s*\([^)]*=\s*\{\}", line):
                issues.append(Issue(
                    id=f"QUA-{uuid4().hex[:8]}",
                    rule_id="QUA_MUTABLE_DEFAULT",
                    title="Mutable default argument",
                    description="Using mutable objects as default arguments can cause unexpected behavior.",
                    severity=IssueSeverity.MEDIUM,
                    category=IssueCategory.BUG,
                    location=IssueLocation(file_path=parsed_file.path, start_line=line_num),
                    suggested_fix="Use None as default and create the mutable object inside the function.",
                ))
        
        # Check for missing docstrings on public functions
        for func in parsed_file.functions:
            if isinstance(func, dict):
                name = func.get("name", "")
                if not name.startswith("_") and not func.get("docstring"):
                    issues.append(Issue(
                        id=f"QUA-{uuid4().hex[:8]}",
                        rule_id="QUA_NO_DOCSTRING",
                        title=f"Missing docstring: {name}",
                        description="Public function is missing a docstring.",
                        severity=IssueSeverity.LOW,
                        category=IssueCategory.DOCUMENTATION,
                        location=IssueLocation(
                            file_path=parsed_file.path,
                            start_line=func.get("start_line", 1),
                        ),
                        suggested_fix="Add a docstring describing the function's purpose, parameters, and return value.",
                    ))
    
    # JavaScript-specific code smells
    if language in ["javascript", "typescript"]:
        # var usage
        for line_num, line in enumerate(lines, 1):
            if re.search(r"\bvar\s+", line):
                issues.append(Issue(
                    id=f"QUA-{uuid4().hex[:8]}",
                    rule_id="QUA_VAR_USAGE",
                    title="Use of var",
                    description="Use 'let' or 'const' instead of 'var' for better scoping.",
                    severity=IssueSeverity.LOW,
                    category=IssueCategory.BEST_PRACTICES,
                    location=IssueLocation(file_path=parsed_file.path, start_line=line_num),
                    suggested_fix="Replace 'var' with 'const' (if not reassigned) or 'let'.",
                ))
        
        # console.log statements
        for line_num, line in enumerate(lines, 1):
            if re.search(r"console\.(log|debug|info)\s*\(", line):
                issues.append(Issue(
                    id=f"QUA-{uuid4().hex[:8]}",
                    rule_id="QUA_CONSOLE",
                    title="Console statement in code",
                    description="Console statements should be removed in production code.",
                    severity=IssueSeverity.LOW,
                    category=IssueCategory.BEST_PRACTICES,
                    location=IssueLocation(file_path=parsed_file.path, start_line=line_num),
                    suggested_fix="Remove console statement or use a proper logging library.",
                ))
    
    return issues


def _check_quality_rule(parsed_file: ParsedFile, rule: dict) -> list[Issue]:
    """Check a quality/best-practice rule against the file."""
    
    issues = []
    content = parsed_file.content
    lines = content.splitlines()
    
    patterns = rule.get("patterns", [])
    if isinstance(patterns, str):
        patterns = [patterns]
    
    for pattern in patterns:
        try:
            for line_num, line in enumerate(lines, 1):
                if re.search(pattern, line, re.IGNORECASE):
                    severity = rule.get("severity", "LOW")
                    issues.append(Issue(
                        id=f"QUA-{uuid4().hex[:8]}",
                        rule_id=rule.get("id", "CUSTOM"),
                        title=rule.get("name", "Quality Issue"),
                        description=rule.get("description", "A quality issue was detected."),
                        severity=IssueSeverity[severity],
                        category=IssueCategory.QUALITY,
                        location=IssueLocation(
                            file_path=parsed_file.path,
                            start_line=line_num,
                        ),
                        code_snippet=line.strip()[:200],
                    ))
        except re.error:
            logger.warning("Invalid regex pattern", pattern=pattern)
    
    return issues
