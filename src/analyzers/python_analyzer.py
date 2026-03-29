"""
Python-specific code analyzer.
"""

import ast
from typing import Optional
from dataclasses import dataclass, field

from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class PythonAnalysisResult:
    """Result of Python code analysis."""
    complexity: int = 1
    functions: list = field(default_factory=list)
    classes: list = field(default_factory=list)
    imports: list = field(default_factory=list)
    issues: list = field(default_factory=list)


class PythonAnalyzer:
    """Analyzer for Python source code."""
    
    def __init__(self):
        self.logger = get_logger(__name__)
    
    def analyze(self, content: str, file_path: str) -> PythonAnalysisResult:
        """
        Analyze Python source code.
        
        Args:
            content: Python source code
            file_path: Path to the file
            
        Returns:
            Analysis result
        """
        result = PythonAnalysisResult()
        
        try:
            tree = ast.parse(content)
            
            # Extract imports
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        result.imports.append(alias.name)
                elif isinstance(node, ast.ImportFrom):
                    module = node.module or ""
                    for alias in node.names:
                        result.imports.append(f"{module}.{alias.name}")
            
            # Extract functions and classes
            for node in ast.iter_child_nodes(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    result.functions.append({
                        "name": node.name,
                        "lineno": node.lineno,
                        "args": [arg.arg for arg in node.args.args],
                        "is_async": isinstance(node, ast.AsyncFunctionDef),
                    })
                elif isinstance(node, ast.ClassDef):
                    result.classes.append({
                        "name": node.name,
                        "lineno": node.lineno,
                        "bases": [
                            base.id if isinstance(base, ast.Name) else str(base)
                            for base in node.bases
                        ],
                    })
            
            # Calculate complexity
            result.complexity = self._calculate_complexity(tree)
            
        except SyntaxError as e:
            result.issues.append({
                "type": "syntax_error",
                "message": str(e),
                "line": e.lineno,
            })
        
        return result
    
    def _calculate_complexity(self, tree: ast.AST) -> int:
        """Calculate cyclomatic complexity."""
        complexity = 1
        
        for node in ast.walk(tree):
            if isinstance(node, (ast.If, ast.While, ast.For, ast.AsyncFor)):
                complexity += 1
            elif isinstance(node, ast.ExceptHandler):
                complexity += 1
            elif isinstance(node, ast.BoolOp):
                complexity += len(node.values) - 1
        
        return complexity
