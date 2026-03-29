"""
LangGraph State Management for AI PR Reviewer.
Defines the shared state that flows through the review workflow.
"""

from typing import Optional, Any, Annotated
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum

from langgraph.graph import add_messages

from src.models.review import (
    Review,
    ReviewResult,
    ReviewStatus,
    ReviewType,
    FileInfo,
    RepositoryInfo,
    PullRequestInfo,
    ReviewScores,
)
from src.models.issue import Issue, IssueSummary
from src.models.report import Report


class WorkflowStep(str, Enum):
    """Enumeration of workflow steps."""
    INIT = "init"
    REPO_ANALYSIS = "repo_analysis"
    LANGUAGE_DETECTION = "language_detection"
    RULE_ENGINE_SETUP = "rule_engine_setup"
    CODE_PARSING = "code_parsing"
    SECURITY_SCAN = "security_scan"
    QUALITY_ANALYSIS = "quality_analysis"
    AI_REVIEW = "ai_review"
    SCORING = "scoring"
    REPORT_GENERATION = "report_generation"
    GITHUB_PUBLISH = "github_publish"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class ParsedFile:
    """A parsed source file with AST information."""
    path: str
    language: str
    content: str
    ast: Optional[Any] = None
    functions: list[dict] = field(default_factory=list)
    classes: list[dict] = field(default_factory=list)
    imports: list[str] = field(default_factory=list)
    complexity: Optional[dict] = None
    lines_info: Optional[dict] = None


@dataclass
class RuleSet:
    """Collection of rules for a specific language."""
    language: str
    security_rules: list[dict] = field(default_factory=list)
    quality_rules: list[dict] = field(default_factory=list)
    best_practice_rules: list[dict] = field(default_factory=list)
    maintainability_rules: list[dict] = field(default_factory=list)


@dataclass 
class ReviewState:
    """
    Complete state for the review workflow.
    This state is passed through all nodes in the LangGraph.
    """
    
    # === Core Identifiers ===
    review_id: str = ""
    review_type: ReviewType = ReviewType.PULL_REQUEST
    
    # === Input Configuration ===
    # Repository information
    repo_url: Optional[str] = None
    repo_local_path: Optional[str] = None
    repository: Optional[RepositoryInfo] = None
    
    # Pull Request information (for PR reviews)
    pr_number: Optional[int] = None
    pr_info: Optional[PullRequestInfo] = None
    
    # GitHub authentication
    github_token: Optional[str] = None
    
    # === Workflow State ===
    current_step: WorkflowStep = WorkflowStep.INIT
    status: ReviewStatus = ReviewStatus.PENDING
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    # === Repository Analysis (Step 1) ===
    repo_structure: dict = field(default_factory=dict)
    total_files: int = 0
    file_tree: list[str] = field(default_factory=list)
    
    # === Language Detection (Step 2) ===
    detected_languages: dict[str, int] = field(default_factory=dict)  # language -> file count
    primary_language: Optional[str] = None
    frameworks_detected: list[str] = field(default_factory=list)
    
    # === Rule Engine (Step 3) ===
    active_rules: dict[str, RuleSet] = field(default_factory=dict)  # language -> ruleset
    custom_rules: list[dict] = field(default_factory=list)
    
    # === Files to Review (Step 4) ===
    files_to_review: list[FileInfo] = field(default_factory=list)
    parsed_files: list[ParsedFile] = field(default_factory=list)
    skipped_files: list[str] = field(default_factory=list)
    
    # === Security Scan Results (Step 5) ===
    security_issues: list[Issue] = field(default_factory=list)
    secrets_found: list[dict] = field(default_factory=list)
    vulnerabilities: list[dict] = field(default_factory=list)
    
    # === Quality Analysis Results (Step 6) ===
    quality_issues: list[Issue] = field(default_factory=list)
    complexity_metrics: dict[str, Any] = field(default_factory=dict)
    code_smells: list[dict] = field(default_factory=list)
    
    # === AI Review Results (Step 7) ===
    ai_issues: list[Issue] = field(default_factory=list)
    ai_summary: Optional[str] = None
    ai_recommendations: list[str] = field(default_factory=list)
    llm_messages: list[Any] = field(default_factory=list)
    
    # === Final Results (Steps 8-10) ===
    all_issues: list[Issue] = field(default_factory=list)
    issue_summary: Optional[IssueSummary] = None
    scores: ReviewScores = field(default_factory=ReviewScores)
    report: Optional[Report] = None
    
    # === GitHub Publishing ===
    github_comment_id: Optional[int] = None
    github_review_id: Optional[int] = None
    published_comments: list[dict] = field(default_factory=list)
    
    # === Error Handling ===
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    
    # === Metadata ===
    config: dict = field(default_factory=dict)
    metadata: dict = field(default_factory=dict)
    
    def add_issue(self, issue: Issue) -> None:
        """Add an issue to the appropriate list and all_issues."""
        self.all_issues.append(issue)
        
        if issue.category.value == "security":
            self.security_issues.append(issue)
        elif issue.category.value == "quality":
            self.quality_issues.append(issue)
        elif issue.is_ai_generated:
            self.ai_issues.append(issue)
    
    def add_error(self, error: str, step: Optional[WorkflowStep] = None) -> None:
        """Add an error message."""
        prefix = f"[{step.value}] " if step else ""
        self.errors.append(f"{prefix}{error}")
    
    def add_warning(self, warning: str) -> None:
        """Add a warning message."""
        self.warnings.append(warning)
    
    def mark_step_complete(self, step: WorkflowStep) -> None:
        """Mark a step as complete and move to next."""
        self.current_step = step
        
    def to_review(self) -> Review:
        """Convert state to Review model."""
        return Review(
            id=self.review_id,
            type=self.review_type,
            status=self.status,
            repository=self.repository,
            pull_request=self.pr_info,
            files=self.files_to_review,
            created_at=self.started_at or datetime.utcnow(),
            started_at=self.started_at,
            completed_at=self.completed_at,
            config=self.config,
        )
    
    def to_result(self) -> ReviewResult:
        """Convert state to ReviewResult model."""
        return ReviewResult(
            review_id=self.review_id,
            status=self.status,
            issues=self.all_issues,
            summary=self.issue_summary,
            scores=self.scores,
            ai_summary=self.ai_summary,
            ai_recommendations=self.ai_recommendations,
            files_analyzed=len(self.parsed_files),
            files_skipped=len(self.skipped_files),
            errors=self.errors,
            completed_at=self.completed_at or datetime.utcnow(),
        )


def create_initial_state(
    review_type: ReviewType,
    repo_url: Optional[str] = None,
    repo_local_path: Optional[str] = None,
    pr_number: Optional[int] = None,
    github_token: Optional[str] = None,
    config: Optional[dict] = None,
) -> ReviewState:
    """
    Create initial state for a new review.
    
    Args:
        review_type: Type of review to perform
        repo_url: GitHub repository URL
        repo_local_path: Local path to repository
        pr_number: PR number (for PR reviews)
        github_token: GitHub PAT
        config: Additional configuration
        
    Returns:
        Initialized ReviewState
    """
    import uuid
    
    return ReviewState(
        review_id=str(uuid.uuid4())[:8],
        review_type=review_type,
        repo_url=repo_url,
        repo_local_path=repo_local_path,
        pr_number=pr_number,
        github_token=github_token,
        status=ReviewStatus.PENDING,
        started_at=datetime.utcnow(),
        config=config or {},
    )
