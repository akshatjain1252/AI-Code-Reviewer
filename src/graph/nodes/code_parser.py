"""
Node 4: Code Parser
Parses source files and extracts structural information.
"""

import ast
import re
from typing import Optional, Any
from pathlib import Path
from dataclasses import dataclass, field

from src.graph.state import ReviewState, WorkflowStep, ParsedFile
from src.models.review import FileInfo
from src.utils.file_utils import FileUtils
from src.utils.logger import get_logger
from src.config.settings import RulesConfig

logger = get_logger(__name__)


@dataclass
class FunctionInfo:
    """Information about a function/method."""
    name: str
    start_line: int
    end_line: int
    args: list[str] = field(default_factory=list)
    decorators: list[str] = field(default_factory=list)
    docstring: Optional[str] = None
    is_async: bool = False
    complexity: int = 1


@dataclass
class ClassInfo:
    """Information about a class."""
    name: str
    start_line: int
    end_line: int
    bases: list[str] = field(default_factory=list)
    methods: list[FunctionInfo] = field(default_factory=list)
    docstring: Optional[str] = None


def code_parser_node(state: ReviewState) -> ReviewState:
    """
    Step 4: Code Parser
    
    This node:
    - Reads file contents
    - Parses source code into AST (where possible)
    - Extracts functions, classes, imports
    - Calculates basic metrics
    
    Args:
        state: Current workflow state
        
    Returns:
        Updated state with parsed files
    """
    logger.info(
        "Starting code parsing",
        review_id=state.review_id,
        files_count=len(state.files_to_review)
    )
    
    state.current_step = WorkflowStep.CODE_PARSING
    rules_config = RulesConfig()
    
    repo_path = state.repository.local_path if state.repository else None
    file_utils = FileUtils(repo_path) if repo_path else None
    
    parsed_files = []
    skipped_files = []
    
    try:
        for file_info in state.files_to_review:
            try:
                # Read file content
                content = None
                if file_utils:
                    content = file_utils.read_file(file_info.path)
                
                # Fallback: extract content from patch (PR diff)
                if not content and file_info.patch:
                    patch_lines = []
                    for line in file_info.patch.splitlines():
                        if line.startswith('+') and not line.startswith('+++'):
                            patch_lines.append(line[1:])
                    content = '\n'.join(patch_lines) if patch_lines else None
                
                if not content:
                    skipped_files.append(file_info.path)
                    continue
                
                # Store content in file_info
                file_info.content = content
                
                # Parse based on language
                parsed = _parse_file(file_info, content, rules_config)
                
                if parsed:
                    parsed_files.append(parsed)
                else:
                    skipped_files.append(file_info.path)
                    
            except Exception as e:
                logger.warning(
                    "Failed to parse file",
                    file=file_info.path,
                    error=str(e)
                )
                skipped_files.append(file_info.path)
        
        state.parsed_files = parsed_files
        state.skipped_files = skipped_files
        
        logger.info(
            "Code parsing complete",
            parsed=len(parsed_files),
            skipped=len(skipped_files)
        )
        
        state.mark_step_complete(WorkflowStep.CODE_PARSING)
        
    except Exception as e:
        logger.error("Code parsing failed", error=str(e))
        state.add_error(f"Code parsing failed: {str(e)}", WorkflowStep.CODE_PARSING)
    
    return state


def _parse_file(file_info: FileInfo, content: str, rules_config: RulesConfig) -> Optional[ParsedFile]:
    """Parse a single file based on its language."""
    
    language = file_info.language or "unknown"
    
    # Calculate basic metrics
    lines_info = _count_lines(content)
    
    # Create base parsed file
    parsed = ParsedFile(
        path=file_info.path,
        language=language,
        content=content,
        lines_info=lines_info,
    )
    
    # Language-specific parsing
    if language == "python":
        _parse_python(parsed, content)
    elif language in ["javascript", "typescript"]:
        _parse_javascript(parsed, content)
    else:
        # Generic parsing for other languages
        _parse_generic(parsed, content)
    
    return parsed


def _parse_python(parsed: ParsedFile, content: str) -> None:
    """Parse Python source code using AST."""
    
    try:
        tree = ast.parse(content)
        parsed.ast = tree
        
        # Extract imports
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    parsed.imports.append(alias.name)
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                for alias in node.names:
                    parsed.imports.append(f"{module}.{alias.name}")
        
        # Extract functions and classes
        for node in ast.iter_child_nodes(tree):
            if isinstance(node, ast.FunctionDef) or isinstance(node, ast.AsyncFunctionDef):
                func_info = _extract_python_function(node)
                parsed.functions.append(func_info.__dict__)
                
            elif isinstance(node, ast.ClassDef):
                class_info = _extract_python_class(node)
                parsed.classes.append(class_info.__dict__)
        
        # Calculate complexity
        parsed.complexity = _calculate_python_complexity(tree)
        
    except SyntaxError as e:
        logger.debug("Python syntax error", file=parsed.path, error=str(e))
        # Still try generic parsing
        _parse_generic(parsed, content)


def _extract_python_function(node: ast.FunctionDef) -> FunctionInfo:
    """Extract information from a Python function node."""
    
    args = []
    for arg in node.args.args:
        args.append(arg.arg)
    
    decorators = []
    for dec in node.decorator_list:
        if isinstance(dec, ast.Name):
            decorators.append(dec.id)
        elif isinstance(dec, ast.Attribute):
            decorators.append(dec.attr)
    
    docstring = ast.get_docstring(node)
    
    return FunctionInfo(
        name=node.name,
        start_line=node.lineno,
        end_line=node.end_lineno or node.lineno,
        args=args,
        decorators=decorators,
        docstring=docstring,
        is_async=isinstance(node, ast.AsyncFunctionDef),
        complexity=_calculate_node_complexity(node),
    )


def _extract_python_class(node: ast.ClassDef) -> ClassInfo:
    """Extract information from a Python class node."""
    
    bases = []
    for base in node.bases:
        if isinstance(base, ast.Name):
            bases.append(base.id)
        elif isinstance(base, ast.Attribute):
            bases.append(base.attr)
    
    methods = []
    for item in node.body:
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
            methods.append(_extract_python_function(item))
    
    docstring = ast.get_docstring(node)
    
    return ClassInfo(
        name=node.name,
        start_line=node.lineno,
        end_line=node.end_lineno or node.lineno,
        bases=bases,
        methods=methods,
        docstring=docstring,
    )


def _calculate_python_complexity(tree: ast.AST) -> dict:
    """Calculate complexity metrics for Python code."""
    
    complexity = {
        "cyclomatic": 1,
        "functions": 0,
        "classes": 0,
        "branches": 0,
        "loops": 0,
    }
    
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            complexity["functions"] += 1
            complexity["cyclomatic"] += _calculate_node_complexity(node) - 1
        elif isinstance(node, ast.ClassDef):
            complexity["classes"] += 1
        elif isinstance(node, (ast.If, ast.IfExp)):
            complexity["branches"] += 1
        elif isinstance(node, (ast.For, ast.While, ast.AsyncFor)):
            complexity["loops"] += 1
    
    return complexity


def _calculate_node_complexity(node: ast.AST) -> int:
    """Calculate cyclomatic complexity of a single node."""
    
    complexity = 1
    
    for child in ast.walk(node):
        if isinstance(child, (ast.If, ast.While, ast.For, ast.AsyncFor)):
            complexity += 1
        elif isinstance(child, ast.ExceptHandler):
            complexity += 1
        elif isinstance(child, ast.BoolOp):
            complexity += len(child.values) - 1
        elif isinstance(child, ast.IfExp):
            complexity += 1
    
    return complexity


def _parse_javascript(parsed: ParsedFile, content: str) -> None:
    """Parse JavaScript/TypeScript using regex (basic parsing)."""
    
    # Extract imports
    import_patterns = [
        r'import\s+.*?\s+from\s+[\'"]([^\'"]+)[\'"]',
        r'import\s+[\'"]([^\'"]+)[\'"]',
        r'require\s*\(\s*[\'"]([^\'"]+)[\'"]\s*\)',
    ]
    
    for pattern in import_patterns:
        for match in re.finditer(pattern, content):
            parsed.imports.append(match.group(1))
    
    # Extract functions
    function_patterns = [
        r'(?:async\s+)?function\s+(\w+)\s*\(([^)]*)\)',
        r'(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?\([^)]*\)\s*=>',
        r'(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?function',
    ]
    
    for pattern in function_patterns:
        for match in re.finditer(pattern, content):
            line_num = content[:match.start()].count('\n') + 1
            parsed.functions.append({
                "name": match.group(1),
                "start_line": line_num,
                "end_line": line_num,  # Simplified
            })
    
    # Extract classes
    class_pattern = r'class\s+(\w+)(?:\s+extends\s+(\w+))?'
    for match in re.finditer(class_pattern, content):
        line_num = content[:match.start()].count('\n') + 1
        parsed.classes.append({
            "name": match.group(1),
            "start_line": line_num,
            "end_line": line_num,
            "bases": [match.group(2)] if match.group(2) else [],
        })
    
    _parse_generic(parsed, content)


def _parse_generic(parsed: ParsedFile, content: str) -> None:
    """Generic parsing for any language."""
    
    if parsed.complexity is None:
        parsed.complexity = {
            "lines": len(content.splitlines()),
            "characters": len(content),
        }


def _count_lines(content: str) -> dict:
    """Count different types of lines in code."""
    
    lines = content.splitlines()
    total = len(lines)
    blank = 0
    comment = 0
    code = 0
    
    for line in lines:
        stripped = line.strip()
        if not stripped:
            blank += 1
        elif stripped.startswith(('#', '//', '/*', '*', "'\"\"", "'''")):
            comment += 1
        else:
            code += 1
    
    return {
        "total": total,
        "code": code,
        "comment": comment,
        "blank": blank,
    }
