"""
Node 2: Language Detector
Detects programming languages and frameworks in the repository.
"""

from collections import Counter
from pathlib import Path
from typing import Optional
import json

from src.graph.state import ReviewState, WorkflowStep
from src.utils.file_utils import FileUtils
from src.utils.logger import get_logger
from src.config.settings import RulesConfig

logger = get_logger(__name__)


# Framework detection patterns
FRAMEWORK_INDICATORS = {
    # Python frameworks
    "django": ["django", "settings.py", "manage.py", "wsgi.py"],
    "flask": ["flask", "app.py", "wsgi.py"],
    "fastapi": ["fastapi", "uvicorn"],
    "pytest": ["pytest", "conftest.py", "test_"],
    
    # JavaScript frameworks
    "react": ["react", "react-dom", "jsx"],
    "vue": ["vue", ".vue"],
    "angular": ["@angular", "angular.json"],
    "express": ["express"],
    "nextjs": ["next", "next.config"],
    
    # Other
    "docker": ["dockerfile", "docker-compose"],
    "kubernetes": ["kubernetes", "k8s", ".yaml"],
    "terraform": ["terraform", ".tf"],
    "aws-cdk": ["aws-cdk", "cdk.json"],
}


def language_detector_node(state: ReviewState) -> ReviewState:
    """
    Step 2: Language Detection
    
    This node:
    - Analyzes file extensions to detect languages
    - Identifies primary language
    - Detects frameworks and tools
    - Updates file information with language data
    
    Args:
        state: Current workflow state
        
    Returns:
        Updated state with language information
    """
    logger.info(
        "Starting language detection",
        review_id=state.review_id
    )
    
    state.current_step = WorkflowStep.LANGUAGE_DETECTION
    rules_config = RulesConfig()
    
    try:
        # Count languages by file extension
        language_counts = Counter()
        language_files = {}  # language -> list of files
        
        # Process all files in tree
        for file_path in state.file_tree:
            language = _detect_language_from_path(file_path, rules_config)
            if language:
                language_counts[language] += 1
                if language not in language_files:
                    language_files[language] = []
                language_files[language].append(file_path)
        
        state.detected_languages = dict(language_counts)
        
        # Determine primary language
        if language_counts:
            state.primary_language = language_counts.most_common(1)[0][0]
        
        logger.info(
            "Languages detected",
            languages=dict(language_counts),
            primary=state.primary_language
        )
        
        # Detect frameworks
        frameworks = _detect_frameworks(state, rules_config)
        state.frameworks_detected = frameworks
        
        logger.info("Frameworks detected", frameworks=frameworks)
        
        # Update files_to_review with language info
        for file_info in state.files_to_review:
            if not file_info.language:
                file_info.language = _detect_language_from_path(
                    file_info.path,
                    rules_config
                )
        
        # Store additional metadata
        state.metadata["language_files"] = language_files
        state.metadata["file_extensions"] = state.repo_structure.get("extensions", {})
        
        state.mark_step_complete(WorkflowStep.LANGUAGE_DETECTION)
        
    except Exception as e:
        logger.error("Language detection failed", error=str(e))
        state.add_error(f"Language detection failed: {str(e)}", WorkflowStep.LANGUAGE_DETECTION)
    
    return state


def _detect_language_from_path(file_path: str, rules_config: RulesConfig) -> Optional[str]:
    """Detect language from file path."""
    
    ext = Path(file_path).suffix.lower()
    
    for language, extensions in rules_config.LANGUAGE_EXTENSIONS.items():
        if ext in extensions:
            return language
    
    # Special files
    filename = Path(file_path).name.lower()
    special_mappings = {
        "dockerfile": "docker",
        "makefile": "make",
        "jenkinsfile": "groovy",
        "vagrantfile": "ruby",
        "gemfile": "ruby",
        "rakefile": "ruby",
        "cmakelists.txt": "cmake",
        "build.gradle": "groovy",
        "pom.xml": "java",
        "package.json": "javascript",
        "tsconfig.json": "typescript",
        "cargo.toml": "rust",
        "go.mod": "go",
        "go.sum": "go",
    }
    
    return special_mappings.get(filename)


def _detect_frameworks(state: ReviewState, rules_config: RulesConfig) -> list[str]:
    """Detect frameworks and tools used in the repository."""
    
    detected = []
    repo_path = state.repository.local_path if state.repository else None
    
    if not repo_path:
        return detected
    
    file_utils = FileUtils(repo_path)
    
    # Check for framework indicators in files
    files_str = "\n".join(state.file_tree).lower()
    
    for framework, indicators in FRAMEWORK_INDICATORS.items():
        for indicator in indicators:
            if indicator.lower() in files_str:
                if framework not in detected:
                    detected.append(framework)
                break
    
    # Check package files for dependencies
    package_files = [
        ("requirements.txt", _parse_requirements),
        ("package.json", _parse_package_json),
        ("Pipfile", _parse_pipfile),
        ("pyproject.toml", _parse_pyproject),
    ]
    
    for pkg_file, parser in package_files:
        if pkg_file in state.file_tree:
            content = file_utils.read_file(pkg_file)
            if content:
                packages = parser(content)
                
                # Check for framework packages
                for framework, indicators in FRAMEWORK_INDICATORS.items():
                    for indicator in indicators:
                        if any(indicator.lower() in pkg.lower() for pkg in packages):
                            if framework not in detected:
                                detected.append(framework)
    
    return detected


def _parse_requirements(content: str) -> list[str]:
    """Parse requirements.txt file."""
    packages = []
    for line in content.splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            # Remove version specifiers
            pkg = line.split("==")[0].split(">=")[0].split("<=")[0].split("[")[0]
            packages.append(pkg.strip())
    return packages


def _parse_package_json(content: str) -> list[str]:
    """Parse package.json file."""
    packages = []
    try:
        data = json.loads(content)
        packages.extend(data.get("dependencies", {}).keys())
        packages.extend(data.get("devDependencies", {}).keys())
    except json.JSONDecodeError:
        pass
    return packages


def _parse_pipfile(content: str) -> list[str]:
    """Parse Pipfile (simplified)."""
    packages = []
    in_packages = False
    
    for line in content.splitlines():
        line = line.strip()
        
        if line == "[packages]" or line == "[dev-packages]":
            in_packages = True
            continue
        elif line.startswith("["):
            in_packages = False
            continue
        
        if in_packages and "=" in line:
            pkg = line.split("=")[0].strip().strip('"').strip("'")
            packages.append(pkg)
    
    return packages


def _parse_pyproject(content: str) -> list[str]:
    """Parse pyproject.toml for dependencies (simplified)."""
    packages = []
    
    # Simple regex-based extraction
    import re
    
    # Look for dependencies array
    deps_match = re.search(r'dependencies\s*=\s*\[(.*?)\]', content, re.DOTALL)
    if deps_match:
        deps_str = deps_match.group(1)
        for match in re.findall(r'"([^"]+)"', deps_str):
            # Extract package name (before version specifier)
            pkg = match.split(">=")[0].split("<=")[0].split("==")[0].split("[")[0]
            packages.append(pkg.strip())
    
    return packages
