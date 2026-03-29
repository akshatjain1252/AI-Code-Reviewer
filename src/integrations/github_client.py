"""
GitHub API Client for AI PR Reviewer.
Handles all interactions with GitHub API.
"""

from typing import Optional
from dataclasses import dataclass

from github import Github, GithubException
from github.PullRequest import PullRequest
from github.Repository import Repository

from src.models.review import PullRequestInfo, FileInfo
from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class PRFile:
    """Simplified PR file info."""
    filename: str
    status: str
    additions: int
    deletions: int
    patch: Optional[str]


class GitHubClient:
    """Client for GitHub API operations."""
    
    def __init__(self, token: str, base_url: Optional[str] = None):
        """
        Initialize GitHub client.
        
        Args:
            token: GitHub Personal Access Token
            base_url: Base URL for GitHub Enterprise (optional)
        """
        if base_url:
            self._client = Github(base_url=base_url, login_or_token=token)
        else:
            self._client = Github(token)
        
        self._token = token
        logger.info("GitHub client initialized")
    
    def get_repository(self, repo_name: str) -> Repository:
        """
        Get a repository by name.
        
        Args:
            repo_name: Repository name (owner/repo)
            
        Returns:
            GitHub Repository object
        """
        return self._client.get_repo(repo_name)
    
    def get_pull_request(self, repo: str, pr_number: int) -> PullRequestInfo:
        """
        Get pull request information.
        
        Args:
            repo: Repository name (owner/repo)
            pr_number: Pull request number
            
        Returns:
            PullRequestInfo object
        """
        repository = self.get_repository(repo)
        pr = repository.get_pull(pr_number)
        
        return PullRequestInfo(
            number=pr.number,
            title=pr.title,
            description=pr.body,
            state=pr.state,
            author=pr.user.login,
            base_branch=pr.base.ref,
            head_branch=pr.head.ref,
            base_sha=pr.base.sha,
            head_sha=pr.head.sha,
            url=pr.html_url,
            diff_url=pr.diff_url,
            files_changed=pr.changed_files,
            additions=pr.additions,
            deletions=pr.deletions,
            commits=pr.commits,
            labels=[label.name for label in pr.labels],
            reviewers=[r.login for r in pr.get_review_requests()[0]],
        )
    
    def get_pr_files(self, repo: str, pr_number: int) -> list[FileInfo]:
        """
        Get files changed in a pull request.
        
        Args:
            repo: Repository name (owner/repo)
            pr_number: Pull request number
            
        Returns:
            List of FileInfo objects
        """
        repository = self.get_repository(repo)
        pr = repository.get_pull(pr_number)
        
        files = []
        for file in pr.get_files():
            file_info = FileInfo(
                path=file.filename,
                status=file.status,
                additions=file.additions,
                deletions=file.deletions,
                patch=file.patch,
            )
            files.append(file_info)
        
        return files
    
    def get_file_content(
        self,
        repo: str,
        file_path: str,
        ref: Optional[str] = None,
    ) -> Optional[str]:
        """
        Get file content from repository.
        
        Args:
            repo: Repository name (owner/repo)
            file_path: Path to file
            ref: Git reference (branch, commit, tag)
            
        Returns:
            File content as string
        """
        try:
            repository = self.get_repository(repo)
            content = repository.get_contents(file_path, ref=ref)
            
            if isinstance(content, list):
                logger.warning("Path is a directory", path=file_path)
                return None
            
            return content.decoded_content.decode("utf-8")
            
        except GithubException as e:
            logger.warning("Could not get file content", path=file_path, error=str(e))
            return None
    
    def create_pr_comment(
        self,
        repo: str,
        pr_number: int,
        body: str,
    ) -> int:
        """
        Create a comment on a pull request.
        
        Args:
            repo: Repository name (owner/repo)
            pr_number: Pull request number
            body: Comment body (markdown)
            
        Returns:
            Comment ID
        """
        repository = self.get_repository(repo)
        pr = repository.get_pull(pr_number)
        
        # Create issue comment (appears in conversation)
        comment = pr.create_issue_comment(body)
        
        logger.info(
            "Created PR comment",
            repo=repo,
            pr=pr_number,
            comment_id=comment.id
        )
        
        return comment.id
    
    def create_review(
        self,
        repo: str,
        pr_number: int,
        body: str,
        event: str = "COMMENT",
        comments: Optional[list[dict]] = None,
    ) -> int:
        """
        Create a pull request review.
        
        Args:
            repo: Repository name (owner/repo)
            pr_number: Pull request number
            body: Review body
            event: Review event (APPROVE, REQUEST_CHANGES, COMMENT)
            comments: List of inline comments (path, line, body)
            
        Returns:
            Review ID
        """
        repository = self.get_repository(repo)
        pr = repository.get_pull(pr_number)
        
        # Get the latest commit
        commit = pr.get_commits().reversed[0]
        
        # Create the review
        review = pr.create_review(
            commit=commit,
            body=body,
            event=event,
            comments=comments or [],
        )
        
        logger.info(
            "Created PR review",
            repo=repo,
            pr=pr_number,
            review_id=review.id,
            event=event
        )
        
        return review.id
    
    def add_labels(
        self,
        repo: str,
        pr_number: int,
        labels: list[str],
    ) -> None:
        """
        Add labels to a pull request.
        
        Args:
            repo: Repository name (owner/repo)
            pr_number: Pull request number
            labels: List of label names
        """
        repository = self.get_repository(repo)
        pr = repository.get_pull(pr_number)
        
        for label in labels:
            try:
                pr.add_to_labels(label)
            except GithubException:
                # Label might not exist
                logger.warning("Could not add label", label=label)
    
    def update_check_run(
        self,
        repo: str,
        check_run_id: int,
        status: str,
        conclusion: Optional[str] = None,
        output: Optional[dict] = None,
    ) -> None:
        """
        Update a check run status.
        
        Args:
            repo: Repository name (owner/repo)
            check_run_id: Check run ID
            status: Status (queued, in_progress, completed)
            conclusion: Conclusion (success, failure, neutral, etc.)
            output: Output object (title, summary, text)
        """
        repository = self.get_repository(repo)
        check_run = repository.get_check_run(check_run_id)
        
        kwargs = {"status": status}
        if conclusion:
            kwargs["conclusion"] = conclusion
        if output:
            kwargs["output"] = output
        
        check_run.edit(**kwargs)
        
        logger.info(
            "Updated check run",
            repo=repo,
            check_run_id=check_run_id,
            status=status
        )
    
    def verify_webhook_signature(
        self,
        payload: bytes,
        signature: str,
        secret: str,
    ) -> bool:
        """
        Verify GitHub webhook signature.
        
        Args:
            payload: Request payload
            signature: X-Hub-Signature-256 header
            secret: Webhook secret
            
        Returns:
            True if signature is valid
        """
        import hmac
        import hashlib
        
        if not signature.startswith("sha256="):
            return False
        
        expected = "sha256=" + hmac.new(
            secret.encode(),
            payload,
            hashlib.sha256
        ).hexdigest()
        
        return hmac.compare_digest(signature, expected)
