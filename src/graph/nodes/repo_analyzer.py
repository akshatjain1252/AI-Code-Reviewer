"""
Node 1: Repository Analyzer
Analyzes repository structure, fetches files, and prepares for review.
"""

import os
from pathlib import Path
from typing import Optional
import re

from src.graph.state import ReviewState, WorkflowStep
from src.models.review import RepositoryInfo, FileInfo, ReviewType
from src.utils.git_utils import GitUtils
from src.utils.file_utils import FileUtils
from src.utils.logger import get_logger
from src.config.settings import get_settings, RulesConfig

logger = get_logger(__name__)


def repo_analyzer_node(state: ReviewState) -> ReviewState:
    """
    Step 1: Repository Analysis
    
    This node:
    - Clones the repository if needed
    - Analyzes repository structure
    - Identifies files to review
    - Extracts repository metadata
    
    Args:
        state: Current workflow state
        
    Returns:
        Updated state with repository information
    """
    logger.info(
        "Starting repository analysis",
        review_id=state.review_id,
        review_type=state.review_type.value
    )
    
    state.current_step = WorkflowStep.REPO_ANALYSIS
    settings = get_settings()
    rules_config = RulesConfig()
    
    try:
        # Determine repository source
        git_utils: Optional[GitUtils] = None
        repo_path: Optional[str] = None
        
        if state.repo_local_path:
            # Local repository
            repo_path = state.repo_local_path
            git_utils = GitUtils(repo_path)
            logger.info("Using local repository", path=repo_path)
            
        elif state.repo_url:
            # Clone remote repository — use PR head branch if available
            clone_branch = state.metadata.get("head_branch") if state.metadata else None
            git_utils = GitUtils.clone_repository(
                url=state.repo_url,
                branch=clone_branch,
                depth=1  # Shallow clone for efficiency
            )
            repo_path = git_utils.repo_path
            logger.info("Cloned remote repository", url=state.repo_url, path=repo_path)
            
        else:
            state.add_error("No repository source provided", WorkflowStep.REPO_ANALYSIS)
            return state
        
        # Parse repository info from URL if available
        repo_info = _extract_repo_info(state.repo_url, repo_path)
        state.repository = repo_info
        
        # Get repository structure
        file_utils = FileUtils(repo_path)
        
        # Collect all files
        all_files = list(file_utils.list_files())
        state.file_tree = all_files
        state.total_files = len(all_files)
        
        logger.info("Repository scanned", total_files=state.total_files)
        
        # Build repository structure summary
        state.repo_structure = _build_repo_structure(all_files)
        
        # Determine files to review
        if state.review_type == ReviewType.PULL_REQUEST and state.pr_number:
            logger.info("PR review mode - will fetch changed files")
            # Fetch changed files via GitHub API
            pr_files = []
            if state.github_token and state.repository and state.repository.full_name:
                try:
                    from src.integrations.github_client import GitHubClient
                    enterprise_url = os.environ.get("GITHUB_BASE_URL", "")
                    gh_client = GitHubClient(
                        token=state.github_token,
                        base_url=f"{enterprise_url}/api/v3" if enterprise_url and enterprise_url in (state.repo_url or "") else None,
                    )
                    pr_files = gh_client.get_pr_files(
                        repo=state.repository.full_name,
                        pr_number=state.pr_number,
                    )
                    logger.info("Fetched PR changed files", count=len(pr_files))
                except Exception as e:
                    logger.warning("Failed to fetch PR files via API, falling back to all files", error=str(e))
            if pr_files:
                state.files_to_review = pr_files
            else:
                # Fallback: analyse all files in repo
                state.files_to_review = _filter_files_for_review(
                    all_files, file_utils, rules_config, settings.max_files_per_pr
                )
            logger.info("Files selected for review", count=len(state.files_to_review))
        else:
            # Full repo analysis - analyze code files
            files_to_review = _filter_files_for_review(
                all_files,
                file_utils,
                rules_config,
                settings.max_files_per_pr
            )
            
            state.files_to_review = files_to_review
            logger.info("Files selected for review", count=len(files_to_review))
        
        state.mark_step_complete(WorkflowStep.REPO_ANALYSIS)
        
    except Exception as e:
        logger.error("Repository analysis failed", error=str(e))
        state.add_error(f"Repository analysis failed: {str(e)}", WorkflowStep.REPO_ANALYSIS)
    
    return state


def _extract_repo_info(repo_url: Optional[str], local_path: str) -> RepositoryInfo:
    """Extract repository information from URL or local path."""
    
    name = Path(local_path).name
    owner = ""
    full_name = name
    
    if repo_url:
        # Parse GitHub URL
        # Formats: https://github.com/owner/repo.git
        #          git@github.com:owner/repo.git
        patterns = [
            r"github\.com[/:]([^/]+)/([^/]+?)(?:\.git)?$",
            r"gitlab\.com[/:]([^/]+)/([^/]+?)(?:\.git)?$",
            r"bitbucket\.org[/:]([^/]+)/([^/]+?)(?:\.git)?$",
        ]
        
        for pattern in patterns:
            match = re.search(pattern, repo_url)
            if match:
                owner = match.group(1)
                name = match.group(2)
                full_name = f"{owner}/{name}"
                break
    
    return RepositoryInfo(
        name=name,
        owner=owner,
        full_name=full_name,
        url=repo_url,
        local_path=local_path,
    )


def _build_repo_structure(files: list[str]) -> dict:
    """Build a summary of repository structure."""
    
    structure = {
        "directories": set(),
        "extensions": {},
        "top_level": [],
        "depth": 0,
    }
    
    for file_path in files:
        parts = Path(file_path).parts
        
        # Track directories
        for i in range(len(parts) - 1):
            dir_path = "/".join(parts[:i+1])
            structure["directories"].add(dir_path)
        
        # Track top-level items
        if len(parts) == 1:
            structure["top_level"].append(parts[0])
        elif parts[0] not in structure["top_level"]:
            structure["top_level"].append(parts[0])
        
        # Track extensions
        ext = Path(file_path).suffix.lower()
        if ext:
            structure["extensions"][ext] = structure["extensions"].get(ext, 0) + 1
        
        # Track max depth
        structure["depth"] = max(structure["depth"], len(parts))
    
    # Convert set to list for serialization
    structure["directories"] = list(structure["directories"])
    structure["directory_count"] = len(structure["directories"])
    
    return structure


def _filter_files_for_review(
    all_files: list[str],
    file_utils: FileUtils,
    rules_config: RulesConfig,
    max_files: int,
) -> list[FileInfo]:
    """Filter files to only include reviewable code files."""
    
    reviewable_extensions = set()
    for exts in rules_config.LANGUAGE_EXTENSIONS.values():
        reviewable_extensions.update(exts)
    
    files_to_review = []
    
    for file_path in all_files:
        # Check if should be ignored
        if file_utils.should_ignore(file_path):
            continue
        
        # Check extension
        ext = Path(file_path).suffix.lower()
        if ext not in reviewable_extensions:
            continue
        
        # Get file metadata
        metadata = file_utils.get_file_metadata(file_path)
        if not metadata:
            continue
        
        # Skip binary files
        if metadata.is_binary:
            continue
        
        # Skip very large files
        if metadata.size_bytes > rules_config.MAX_FILE_SIZE:
            continue
        
        # Create FileInfo
        file_info = FileInfo(
            path=file_path,
            language=metadata.language,
            size_bytes=metadata.size_bytes,
            lines_count=metadata.lines_count,
        )
        
        files_to_review.append(file_info)
        
        # Check max files limit
        if len(files_to_review) >= max_files:
            logger.warning(
                "Max files limit reached",
                limit=max_files,
                total_available=len(all_files)
            )
            break
    
    return files_to_review
