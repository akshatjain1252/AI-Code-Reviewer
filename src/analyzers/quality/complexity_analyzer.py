"""
Code complexity analyzer.
"""

from typing import Optional
from dataclasses import dataclass

from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass 
class ComplexityMetrics:
    """Complexity metrics for code."""
    cyclomatic: int = 1
    cognitive: int = 0
    lines_of_code: int = 0
    comment_lines: int = 0
    blank_lines: int = 0
    functions: int = 0
    classes: int = 0


class ComplexityAnalyzer:
    """Analyzes code complexity metrics."""
    
    def __init__(self):
        self.logger = get_logger(__name__)
    
    def analyze(self, content: str, language: str) -> ComplexityMetrics:
        """
        Analyze code complexity.
        
        Args:
            content: Source code
            language: Programming language
            
        Returns:
            Complexity metrics
        """
        lines = content.splitlines()
        
        metrics = ComplexityMetrics(
            lines_of_code=len([l for l in lines if l.strip()]),
            blank_lines=len([l for l in lines if not l.strip()]),
        )
        
        # Count comments
        in_block_comment = False
        for line in lines:
            stripped = line.strip()
            
            if language == "python":
                if stripped.startswith('#'):
                    metrics.comment_lines += 1
            else:
                if '/*' in stripped:
                    in_block_comment = True
                if in_block_comment:
                    metrics.comment_lines += 1
                if '*/' in stripped:
                    in_block_comment = False
                elif stripped.startswith('//'):
                    metrics.comment_lines += 1
        
        # Calculate cyclomatic complexity
        metrics.cyclomatic = self._calculate_cyclomatic(content, language)
        
        return metrics
    
    def _calculate_cyclomatic(self, content: str, language: str) -> int:
        """Calculate cyclomatic complexity."""
        import re
        
        complexity = 1
        
        # Decision points
        patterns = {
            "python": [
                r'\bif\b', r'\belif\b', r'\bfor\b', r'\bwhile\b',
                r'\band\b', r'\bor\b', r'\bexcept\b',
            ],
            "javascript": [
                r'\bif\b', r'\belse\s+if\b', r'\bfor\b', r'\bwhile\b',
                r'\bcase\b', r'\bcatch\b', r'&&', r'\|\|', r'\?',
            ],
        }
        
        lang_patterns = patterns.get(language, patterns["javascript"])
        
        for pattern in lang_patterns:
            complexity += len(re.findall(pattern, content))
        
        return complexity
