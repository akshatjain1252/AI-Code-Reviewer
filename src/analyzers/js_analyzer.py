"""
JavaScript/TypeScript code analyzer.
"""

import re
from typing import Optional
from dataclasses import dataclass, field

from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class JSAnalysisResult:
    """Result of JavaScript/TypeScript code analysis."""
    functions: list = field(default_factory=list)
    classes: list = field(default_factory=list)
    imports: list = field(default_factory=list)
    exports: list = field(default_factory=list)
    issues: list = field(default_factory=list)


class JavaScriptAnalyzer:
    """Analyzer for JavaScript/TypeScript source code."""
    
    def __init__(self):
        self.logger = get_logger(__name__)
    
    def analyze(self, content: str, file_path: str) -> JSAnalysisResult:
        """
        Analyze JavaScript/TypeScript source code.
        
        Args:
            content: Source code
            file_path: Path to the file
            
        Returns:
            Analysis result
        """
        result = JSAnalysisResult()
        
        # Extract imports
        import_patterns = [
            r'import\s+.*?\s+from\s+[\'"]([^\'"]+)[\'"]',
            r'import\s+[\'"]([^\'"]+)[\'"]',
            r'require\s*\(\s*[\'"]([^\'"]+)[\'"]\s*\)',
        ]
        
        for pattern in import_patterns:
            for match in re.finditer(pattern, content):
                result.imports.append(match.group(1))
        
        # Extract functions
        function_patterns = [
            (r'(?:async\s+)?function\s+(\w+)\s*\(', False),
            (r'(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?function', False),
            (r'(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?\([^)]*\)\s*=>', True),
        ]
        
        for pattern, is_arrow in function_patterns:
            for match in re.finditer(pattern, content):
                line_num = content[:match.start()].count('\n') + 1
                result.functions.append({
                    "name": match.group(1),
                    "lineno": line_num,
                    "is_arrow": is_arrow,
                })
        
        # Extract classes
        class_pattern = r'class\s+(\w+)(?:\s+extends\s+(\w+))?'
        for match in re.finditer(class_pattern, content):
            line_num = content[:match.start()].count('\n') + 1
            result.classes.append({
                "name": match.group(1),
                "lineno": line_num,
                "extends": match.group(2),
            })
        
        # Extract exports
        export_patterns = [
            r'export\s+(?:default\s+)?(?:class|function|const|let|var)\s+(\w+)',
            r'export\s*\{([^}]+)\}',
            r'module\.exports\s*=',
        ]
        
        for pattern in export_patterns:
            for match in re.finditer(pattern, content):
                if match.lastindex:
                    result.exports.append(match.group(1))
        
        return result
