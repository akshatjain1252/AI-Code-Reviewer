"""
Code style checker.
"""

import re
from typing import Optional
from dataclasses import dataclass

from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class StyleIssue:
    """A code style issue."""
    rule: str
    line: int
    column: int
    message: str
    severity: str = "LOW"


class StyleChecker:
    """Checks code style and formatting."""
    
    def __init__(self):
        self.logger = get_logger(__name__)
    
    def check(self, content: str, language: str) -> list[StyleIssue]:
        """
        Check code style.
        
        Args:
            content: Source code
            language: Programming language
            
        Returns:
            List of style issues
        """
        issues = []
        lines = content.splitlines()
        
        for line_num, line in enumerate(lines, 1):
            # Common checks
            
            # Line too long
            if len(line) > 120:
                issues.append(StyleIssue(
                    rule="line-too-long",
                    line=line_num,
                    column=120,
                    message=f"Line too long ({len(line)} > 120 characters)",
                ))
            
            # Trailing whitespace
            if line.rstrip() != line:
                issues.append(StyleIssue(
                    rule="trailing-whitespace",
                    line=line_num,
                    column=len(line.rstrip()),
                    message="Trailing whitespace",
                ))
            
            # Mixed tabs and spaces
            if '\t' in line and '    ' in line:
                issues.append(StyleIssue(
                    rule="mixed-indentation",
                    line=line_num,
                    column=0,
                    message="Mixed tabs and spaces in indentation",
                ))
        
        # Language-specific checks
        if language == "python":
            issues.extend(self._check_python(content, lines))
        elif language in ["javascript", "typescript"]:
            issues.extend(self._check_javascript(content, lines))
        
        return issues
    
    def _check_python(self, content: str, lines: list[str]) -> list[StyleIssue]:
        """Python-specific style checks."""
        issues = []
        
        for line_num, line in enumerate(lines, 1):
            # Multiple imports on one line
            if re.match(r'^import\s+\w+,', line):
                issues.append(StyleIssue(
                    rule="multiple-imports",
                    line=line_num,
                    column=0,
                    message="Multiple imports on one line",
                ))
            
            # Missing whitespace around operator
            if re.search(r'\w[+\-*/=]+\w', line) and '==' not in line:
                issues.append(StyleIssue(
                    rule="missing-whitespace",
                    line=line_num,
                    column=0,
                    message="Missing whitespace around operator",
                ))
        
        return issues
    
    def _check_javascript(self, content: str, lines: list[str]) -> list[StyleIssue]:
        """JavaScript-specific style checks."""
        issues = []
        
        for line_num, line in enumerate(lines, 1):
            # var usage
            if re.search(r'\bvar\s+', line):
                issues.append(StyleIssue(
                    rule="no-var",
                    line=line_num,
                    column=0,
                    message="Use 'let' or 'const' instead of 'var'",
                ))
            
            # == instead of ===
            if re.search(r'[^!=]==[^=]', line):
                issues.append(StyleIssue(
                    rule="eqeqeq",
                    line=line_num,
                    column=0,
                    message="Use '===' instead of '=='",
                ))
        
        return issues
