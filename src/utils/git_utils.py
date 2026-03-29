"""
Git utilities for repository operations.
"""

import os
import tempfile
import shutil
from pathlib import Path
from typing import Optional
from dataclasses import dataclass

from git import Repo, GitCommandError
from git.diff import Diff

from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class DiffInfo:
    """Information about a file diff."""
    file_path: str
    status: str  # 'A' (added), 'M' (modified), 'D' (deleted), 'R' (renamed)
    additions: int
    deletions: int
    patch: Optional[str]
    old_path: Optional[str] = None  # For renames


class GitUtils:
    """Utility class for Git operations."""
    
    def __init__(self, repo_path: Optional[str] = None):
        """
        Initialize GitUtils.
        
        Args:
            repo_path: Path to local repository. If None, uses current directory.
        """
        self.repo_path = repo_path
        self._repo: Optional[Repo] = None
        
    @property
    def repo(self) -> Repo:
        """Get the Git repository object."""
        if self._repo is None:
            if self.repo_path:
                self._repo = Repo(self.repo_path)
            else:
                self._repo = Repo(os.getcwd())
        return self._repo
    
    @classmethod
    def clone_repository(
        cls,
        url: str,
        target_path: Optional[str] = None,
        branch: Optional[str] = None,
        depth: Optional[int] = None,
    ) -> "GitUtils":
        """
        Clone a repository.
        
        Args:
            url: Repository URL
            target_path: Target directory. If None, uses temp directory.
            branch: Specific branch to clone
            depth: Shallow clone depth
            
        Returns:
            GitUtils instance for the cloned repo
        """
        if target_path is None:
            target_path = tempfile.mkdtemp(prefix="ai_pr_review_")
        
        logger.info("Cloning repository", url=url, target=target_path)
        
        clone_kwargs = {}
        if branch:
            clone_kwargs["branch"] = branch
        if depth:
            clone_kwargs["depth"] = depth
            
        try:
            Repo.clone_from(url, target_path, **clone_kwargs)
            logger.info("Repository cloned successfully", path=target_path)
            return cls(target_path)
        except GitCommandError as e:
            logger.error("Failed to clone repository", error=str(e))
            raise
    
    def get_current_branch(self) -> str:
        """Get current branch name."""
        return self.repo.active_branch.name
    
    def get_default_branch(self) -> str:
        """Get the default branch name."""
        try:
            # Try to get from remote HEAD
            for ref in self.repo.remotes.origin.refs:
                if ref.name == "origin/HEAD":
                    return ref.ref.name.replace("origin/", "")
        except Exception:
            pass
        
        # Fallback to common defaults
        for branch_name in ["main", "master"]:
            try:
                self.repo.heads[branch_name]
                return branch_name
            except IndexError:
                continue
        
        return "main"
    
    def get_file_content(self, file_path: str, ref: Optional[str] = None) -> Optional[str]:
        """
        Get file content from repository.
        
        Args:
            file_path: Path to file relative to repo root
            ref: Git reference (commit, branch, tag). If None, uses working tree.
            
        Returns:
            File content as string, or None if file doesn't exist
        """
        try:
            if ref:
                # Get from specific commit/branch
                commit = self.repo.commit(ref)
                blob = commit.tree / file_path
                return blob.data_stream.read().decode("utf-8")
            else:
                # Get from working tree
                full_path = Path(self.repo_path or ".") / file_path
                if full_path.exists():
                    return full_path.read_text(encoding="utf-8")
                return None
        except Exception as e:
            logger.debug("Could not read file", file=file_path, ref=ref, error=str(e))
            return None
    
    def get_changed_files(
        self,
        base_ref: str,
        head_ref: Optional[str] = None,
    ) -> list[DiffInfo]:
        """
        Get list of changed files between two refs.
        
        Args:
            base_ref: Base reference (commit SHA, branch)
            head_ref: Head reference. If None, uses current HEAD.
            
        Returns:
            List of DiffInfo objects
        """
        head = head_ref or "HEAD"
        
        try:
            base_commit = self.repo.commit(base_ref)
            head_commit = self.repo.commit(head)
            
            diffs = base_commit.diff(head_commit)
            
            result = []
            for diff in diffs:
                diff_info = self._parse_diff(diff)
                if diff_info:
                    result.append(diff_info)
            
            logger.info(
                "Found changed files",
                base=base_ref,
                head=head,
                count=len(result)
            )
            return result
            
        except GitCommandError as e:
            logger.error("Failed to get changed files", error=str(e))
            raise
    
    def _parse_diff(self, diff: Diff) -> Optional[DiffInfo]:
        """Parse a git diff object into DiffInfo."""
        try:
            # Determine file path and status
            if diff.new_file:
                status = "A"
                file_path = diff.b_path
            elif diff.deleted_file:
                status = "D"
                file_path = diff.a_path
            elif diff.renamed:
                status = "R"
                file_path = diff.b_path
            else:
                status = "M"
                file_path = diff.b_path or diff.a_path
            
            # Get patch
            patch = None
            try:
                patch = diff.diff.decode("utf-8") if diff.diff else None
            except UnicodeDecodeError:
                pass
            
            # Count additions/deletions from patch
            additions = 0
            deletions = 0
            if patch:
                for line in patch.split("\n"):
                    if line.startswith("+") and not line.startswith("+++"):
                        additions += 1
                    elif line.startswith("-") and not line.startswith("---"):
                        deletions += 1
            
            return DiffInfo(
                file_path=file_path,
                status=status,
                additions=additions,
                deletions=deletions,
                patch=patch,
                old_path=diff.a_path if diff.renamed else None,
            )
        except Exception as e:
            logger.debug("Failed to parse diff", error=str(e))
            return None
    
    def get_all_files(
        self,
        ref: Optional[str] = None,
        extensions: Optional[list[str]] = None,
    ) -> list[str]:
        """
        Get all files in the repository.
        
        Args:
            ref: Git reference. If None, uses working tree.
            extensions: Filter by file extensions (e.g., ['.py', '.js'])
            
        Returns:
            List of file paths
        """
        files = []
        
        if ref:
            commit = self.repo.commit(ref)
            for item in commit.tree.traverse():
                if item.type == "blob":
                    files.append(item.path)
        else:
            # Working tree
            repo_path = Path(self.repo_path or ".")
            for item in repo_path.rglob("*"):
                if item.is_file() and not str(item).startswith(".git"):
                    files.append(str(item.relative_to(repo_path)))
        
        # Filter by extensions
        if extensions:
            files = [f for f in files if any(f.endswith(ext) for ext in extensions)]
        
        return files
    
    def get_commit_info(self, ref: str = "HEAD") -> dict:
        """Get information about a commit."""
        commit = self.repo.commit(ref)
        return {
            "sha": commit.hexsha,
            "short_sha": commit.hexsha[:7],
            "author": str(commit.author),
            "author_email": commit.author.email,
            "date": commit.committed_datetime.isoformat(),
            "message": commit.message.strip(),
        }
    
    def cleanup(self) -> None:
        """Clean up cloned repository (if it was a temp directory)."""
        if self.repo_path and self.repo_path.startswith(tempfile.gettempdir()):
            logger.info("Cleaning up temporary repository", path=self.repo_path)
            shutil.rmtree(self.repo_path, ignore_errors=True)
