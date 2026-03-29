"""
Node 8: Scoring Engine
Calculates quality scores based on issues found.
"""

from src.graph.state import ReviewState, WorkflowStep
from src.models.review import ReviewScores
from src.models.issue import Issue, IssueSeverity, IssueCategory, IssueSummary
from src.utils.logger import get_logger
from src.config.settings import get_settings

logger = get_logger(__name__)


def scoring_engine_node(state: ReviewState) -> ReviewState:
    """
    Step 8: Scoring Engine
    
    This node:
    - Calculates category scores based on issues
    - Applies severity weights
    - Computes overall weighted score
    - Determines pass/fail status
    
    Args:
        state: Current workflow state
        
    Returns:
        Updated state with scores
    """
    logger.info(
        "Starting scoring calculation",
        review_id=state.review_id,
        total_issues=len(state.all_issues)
    )
    
    state.current_step = WorkflowStep.SCORING
    settings = get_settings()
    
    try:
        # Calculate issue summary
        state.issue_summary = IssueSummary.from_issues(state.all_issues)
        
        # Initialize scores
        scores = ReviewScores(
            weights={
                "security": settings.security_weight,
                "quality": settings.quality_weight,
                "maintainability": settings.maintainability_weight,
                "best_practices": settings.best_practices_weight,
            }
        )
        
        # Calculate category scores
        scores.security_score = _calculate_category_score(
            state.all_issues,
            [IssueCategory.SECURITY],
            len(state.parsed_files)
        )
        
        scores.quality_score = _calculate_category_score(
            state.all_issues,
            [IssueCategory.QUALITY, IssueCategory.BUG],
            len(state.parsed_files)
        )
        
        scores.maintainability_score = _calculate_category_score(
            state.all_issues,
            [IssueCategory.MAINTAINABILITY],
            len(state.parsed_files)
        )
        
        scores.best_practices_score = _calculate_category_score(
            state.all_issues,
            [IssueCategory.BEST_PRACTICES, IssueCategory.DOCUMENTATION, IssueCategory.STYLE],
            len(state.parsed_files)
        )
        
        # Calculate overall score
        scores.calculate_overall()
        
        state.scores = scores
        
        # Log results
        logger.info(
            "Scoring complete",
            security=scores.security_score,
            quality=scores.quality_score,
            maintainability=scores.maintainability_score,
            best_practices=scores.best_practices_score,
            overall=scores.overall_score,
            grade=scores.grade
        )
        
        state.mark_step_complete(WorkflowStep.SCORING)
        
    except Exception as e:
        logger.error("Scoring calculation failed", error=str(e))
        state.add_error(f"Scoring failed: {str(e)}", WorkflowStep.SCORING)
    
    return state


def _calculate_category_score(
    issues: list[Issue],
    categories: list[IssueCategory],
    files_count: int,
) -> float:
    """
    Calculate score for a category based on issues.
    
    Scoring formula:
    - Start with 100 points
    - Deduct points based on issue severity:
      - CRITICAL: -25 points each
      - HIGH: -15 points each
      - MEDIUM: -10 points each
      - LOW: -5 points each
    - Minimum score is 0
    - Normalize by file count to some degree
    """
    
    # Filter issues by category
    category_issues = [
        issue for issue in issues 
        if issue.category in categories
    ]
    
    if not category_issues:
        return 100.0
    
    # Calculate deductions
    total_deduction = 0
    
    for issue in category_issues:
        total_deduction += issue.severity.score_penalty
    
    # Normalize deduction by file count (more files = more lenient)
    # This prevents small repos from being penalized too heavily
    if files_count > 1:
        normalization_factor = min(1.0, 5 / files_count)
        total_deduction *= normalization_factor
    
    # Calculate final score
    score = max(0, 100 - total_deduction)
    
    return round(score, 1)


def calculate_issue_impact(issue: Issue) -> dict:
    """Calculate the impact metrics for a single issue."""
    
    impact = {
        "severity_weight": issue.severity.score_penalty,
        "category": issue.category.value,
        "is_blocking": issue.severity in [IssueSeverity.CRITICAL],
        "requires_attention": issue.severity in [IssueSeverity.CRITICAL, IssueSeverity.HIGH],
    }
    
    return impact


def get_score_breakdown(state: ReviewState) -> dict:
    """Get detailed score breakdown for reporting."""
    
    breakdown = {
        "scores": {
            "security": {
                "score": state.scores.security_score,
                "weight": state.scores.weights["security"],
                "weighted": state.scores.security_score * state.scores.weights["security"],
                "issues": len(state.security_issues),
            },
            "quality": {
                "score": state.scores.quality_score,
                "weight": state.scores.weights["quality"],
                "weighted": state.scores.quality_score * state.scores.weights["quality"],
                "issues": len(state.quality_issues),
            },
            "maintainability": {
                "score": state.scores.maintainability_score,
                "weight": state.scores.weights["maintainability"],
                "weighted": state.scores.maintainability_score * state.scores.weights["maintainability"],
                "issues": len([i for i in state.all_issues if i.category == IssueCategory.MAINTAINABILITY]),
            },
            "best_practices": {
                "score": state.scores.best_practices_score,
                "weight": state.scores.weights["best_practices"],
                "weighted": state.scores.best_practices_score * state.scores.weights["best_practices"],
                "issues": len([i for i in state.all_issues if i.category in [IssueCategory.BEST_PRACTICES, IssueCategory.DOCUMENTATION]]),
            },
        },
        "overall": {
            "score": state.scores.overall_score,
            "grade": state.scores.grade,
            "is_passing": state.scores.is_passing,
        },
        "summary": {
            "total_issues": len(state.all_issues),
            "critical": state.issue_summary.critical_count if state.issue_summary else 0,
            "high": state.issue_summary.high_count if state.issue_summary else 0,
            "medium": state.issue_summary.medium_count if state.issue_summary else 0,
            "low": state.issue_summary.low_count if state.issue_summary else 0,
        }
    }
    
    return breakdown
