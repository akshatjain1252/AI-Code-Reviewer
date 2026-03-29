"""
Design pattern detector.
"""

import re
from typing import Optional
from dataclasses import dataclass

from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class PatternMatch:
    """A detected design pattern or anti-pattern."""
    name: str
    type: str  # "pattern" or "anti-pattern"
    line: int
    description: str
    suggestion: Optional[str] = None


class PatternDetector:
    """Detects design patterns and anti-patterns in code."""
    
    # Anti-patterns to detect
    ANTI_PATTERNS = {
        "python": [
            {
                "name": "god_class",
                "indicator": "class with >20 methods",
                "description": "Class has too many responsibilities",
                "suggestion": "Split into smaller, focused classes",
            },
            {
                "name": "long_method",
                "indicator": "function/method >50 lines",
                "description": "Method is too long",
                "suggestion": "Extract into smaller methods",
            },
        ],
        "javascript": [
            {
                "name": "callback_hell",
                "pattern": r"^\s{12,}",  # Deep nesting
                "description": "Deeply nested callbacks",
                "suggestion": "Use async/await or Promises",
            },
        ],
    }
    
    def __init__(self):
        self.logger = get_logger(__name__)
    
    def detect(self, content: str, language: str) -> list[PatternMatch]:
        """
        Detect patterns and anti-patterns.
        
        Args:
            content: Source code
            language: Programming language
            
        Returns:
            List of pattern matches
        """
        matches = []
        
        # Check for deep nesting (common anti-pattern)
        lines = content.splitlines()
        for line_num, line in enumerate(lines, 1):
            indent = len(line) - len(line.lstrip())
            if indent >= 20:  # 5+ levels of indentation
                matches.append(PatternMatch(
                    name="deep_nesting",
                    type="anti-pattern",
                    line=line_num,
                    description="Code has deep nesting (5+ levels)",
                    suggestion="Refactor to reduce nesting with early returns or extraction",
                ))
                break  # Only report once per file
        
        # Check for long functions (simplified)
        function_lengths = self._find_function_lengths(content, language)
        for func_name, start_line, length in function_lengths:
            if length > 50:
                matches.append(PatternMatch(
                    name="long_method",
                    type="anti-pattern",
                    line=start_line,
                    description=f"Function '{func_name}' is {length} lines long",
                    suggestion="Break into smaller, focused functions",
                ))
        
        return matches
    
    def _find_function_lengths(
        self,
        content: str,
        language: str
    ) -> list[tuple[str, int, int]]:
        """Find function names and their lengths."""
        results = []
        
        if language == "python":
            import re
            pattern = r'^(\s*)def\s+(\w+)\s*\('
            lines = content.splitlines()
            
            i = 0
            while i < len(lines):
                match = re.match(pattern, lines[i])
                if match:
                    indent = len(match.group(1))
                    func_name = match.group(2)
                    start = i + 1
                    
                    # Count lines until dedent
                    j = i + 1
                    while j < len(lines):
                        line = lines[j]
                        if line.strip() and not line.startswith(' ' * (indent + 1)):
                            break
                        j += 1
                    
                    length = j - start
                    results.append((func_name, start, length))
                    i = j
                else:
                    i += 1
        
        return results
