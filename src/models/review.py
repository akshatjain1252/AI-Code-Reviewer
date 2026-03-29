"""
Review data models for the AI PR Reviewer system.
"""

from datetime import datetime
from enum import Enum
from typing import Optional, Any
from pydantic import BaseModel, Field

from .issue import Issue, IssueSummary


class ReviewStatus(str, Enum):
    """Status of a review."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class ReviewType(str, Enum):
    """Type of review."""
    PULL_REQUEST = "pull_request"
    LOCAL_FILES = "local_files"
    REPOSITORY = "repository"
    COMMIT = "commit"


class FileInfo(BaseModel):
    """Information about a file to be reviewed."""
    
    path: str = Field(..., description="File path relative to repo root")
    language: Optional[str] = Field(None, description="Detected programming language")
    size_bytes: int = Field(default=0, description="File size in bytes")
    lines_count: int = Field(default=0, description="Number of lines")
    
    # For PR reviews
    status: Optional[str] = Field(None, description="File status (added/modified/deleted)")
    additions: int = Field(default=0, description="Lines added")
    deletions: int = Field(default=0, description="Lines deleted")
    patch: Optional[str] = Field(None, description="Git diff patch")
    
    # Content
    content: Optional[str] = Field(None, description="File content")
    
    @property
    def extension(self) -> str:
        """Get file extension."""
        if "." in self.path:
            return "." + self.path.rsplit(".", 1)[-1].lower()
        return ""
    
    @property
    def filename(self) -> str:
        """Get filename without path."""
        return self.path.rsplit("/", 1)[-1] if "/" in self.path else self.path


class RepositoryInfo(BaseModel):
    """Information about the repository."""
    
    name: str = Field(..., description="Repository name")
    owner: str = Field(default="", description="Repository owner")
    full_name: str = Field(default="", description="Full repository name (owner/repo)")
    
    url: Optional[str] = Field(None, description="Repository URL")
    clone_url: Optional[str] = Field(None, description="Clone URL")
    local_path: Optional[str] = Field(None, description="Local path if cloned")
    
    default_branch: str = Field(default="main", description="Default branch")
    languages: dict[str, int] = Field(default_factory=dict, description="Languages and byte counts")
    
    # Analysis metadata
    total_files: int = Field(default=0)
    analyzed_files: int = Field(default=0)
    skipped_files: int = Field(default=0)


class PullRequestInfo(BaseModel):
    """Information about a pull request."""
    
    number: int = Field(..., description="PR number")
    title: str = Field(default="", description="PR title")
    description: Optional[str] = Field(None, description="PR description/body")
    
    state: str = Field(default="open", description="PR state")
    author: str = Field(default="", description="PR author username")
    
    base_branch: str = Field(default="main", description="Target branch")
    head_branch: str = Field(default="", description="Source branch")
    base_sha: str = Field(default="", description="Base commit SHA")
    head_sha: str = Field(default="", description="Head commit SHA")
    
    url: Optional[str] = Field(None, description="PR URL")
    diff_url: Optional[str] = Field(None, description="Diff URL")
    
    files_changed: int = Field(default=0)
    additions: int = Field(default=0)
    deletions: int = Field(default=0)
    commits: int = Field(default=0)
    
    labels: list[str] = Field(default_factory=list)
    reviewers: list[str] = Field(default_factory=list)


class ReviewScores(BaseModel):
    """Scoring breakdown for a review."""
    
    # Category scores (0-100)
    security_score: float = Field(default=100.0, ge=0, le=100)
    quality_score: float = Field(default=100.0, ge=0, le=100)
    maintainability_score: float = Field(default=100.0, ge=0, le=100)
    best_practices_score: float = Field(default=100.0, ge=0, le=100)
    
    # Final weighted score
    overall_score: float = Field(default=100.0, ge=0, le=100)
    
    # Weights used
    weights: dict[str, float] = Field(default_factory=lambda: {
        "security": 0.40,
        "quality": 0.25,
        "maintainability": 0.20,
        "best_practices": 0.15,
    })
    
    def calculate_overall(self) -> float:
        """Calculate overall weighted score."""
        self.overall_score = (
            self.security_score * self.weights["security"] +
            self.quality_score * self.weights["quality"] +
            self.maintainability_score * self.weights["maintainability"] +
            self.best_practices_score * self.weights["best_practices"]
        )
        return self.overall_score
    
    @property
    def grade(self) -> str:
        """Return letter grade based on score."""
        if self.overall_score >= 90:
            return "A"
        elif self.overall_score >= 80:
            return "B"
        elif self.overall_score >= 70:
            return "C"
        elif self.overall_score >= 60:
            return "D"
        else:
            return "F"
    
    @property
    def is_passing(self) -> bool:
        """Check if review passes minimum threshold."""
        return self.overall_score >= 60 and self.security_score >= 50


class Review(BaseModel):
    """Represents a complete code review request."""
    
    id: str = Field(..., description="Unique review ID")
    type: ReviewType = Field(..., description="Type of review")
    status: ReviewStatus = Field(default=ReviewStatus.PENDING)
    
    # Source information
    repository: Optional[RepositoryInfo] = Field(None)
    pull_request: Optional[PullRequestInfo] = Field(None)
    
    # Files to review
    files: list[FileInfo] = Field(default_factory=list)
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = Field(None)
    completed_at: Optional[datetime] = Field(None)
    
    # Configuration
    config: dict[str, Any] = Field(default_factory=dict)
    
    @property
    def duration_seconds(self) -> Optional[float]:
        """Calculate review duration in seconds."""
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None


class ReviewResult(BaseModel):
    """Results of a completed review."""
    
    review_id: str = Field(..., description="ID of the review")
    status: ReviewStatus = Field(default=ReviewStatus.COMPLETED)
    
    # Findings
    issues: list[Issue] = Field(default_factory=list)
    summary: Optional[IssueSummary] = Field(None)
    
    # Scores
    scores: ReviewScores = Field(default_factory=ReviewScores)
    
    # AI Analysis
    ai_summary: Optional[str] = Field(None, description="AI-generated summary")
    ai_recommendations: list[str] = Field(default_factory=list)
    
    # Metadata
    files_analyzed: int = Field(default=0)
    files_skipped: int = Field(default=0)
    errors: list[str] = Field(default_factory=list)
    
    # Timestamps
    completed_at: datetime = Field(default_factory=datetime.utcnow)
    
    def calculate_summary(self) -> IssueSummary:
        """Calculate and set issue summary."""
        self.summary = IssueSummary.from_issues(self.issues)
        return self.summary
    
    @property
    def has_blocking_issues(self) -> bool:
        """Check if there are blocking issues (critical severity)."""
        return any(
            issue.severity.value == "CRITICAL" 
            for issue in self.issues
        )
    
    @property
    def approval_status(self) -> str:
        """Determine approval status."""
        if self.has_blocking_issues:
            return "REQUEST_CHANGES"
        elif self.scores.overall_score >= 80:
            return "APPROVE"
        else:
            return "COMMENT"
