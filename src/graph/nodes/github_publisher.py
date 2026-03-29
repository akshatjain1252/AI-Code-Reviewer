"""
Node 10: GitHub Publisher
Publishes review results to GitHub PR.
"""

import os
from typing import Optional

from src.graph.state import ReviewState, WorkflowStep
from src.models.review import ReviewStatus
from src.models.issue import IssueSeverity
from src.utils.logger import get_logger

logger = get_logger(__name__)


def github_publisher_node(state: ReviewState) -> ReviewState:
    """
    Step 10: GitHub Publisher
    
    This node:
    - Posts review summary as PR comment
    - Adds inline comments on specific lines
    - Sets review status (approve/request changes)
    
    Args:
        state: Current workflow state
        
    Returns:
        Updated state with GitHub publishing results
    """
    logger.info(
        "Starting GitHub publishing",
        review_id=state.review_id,
        pr_number=state.pr_number
    )
    
    state.current_step = WorkflowStep.GITHUB_PUBLISH
    
    if not state.github_token:
        logger.warning("No GitHub token provided, skipping publishing")
        state.status = ReviewStatus.COMPLETED
        state.mark_step_complete(WorkflowStep.GITHUB_PUBLISH)
        return state
    
    if not state.pr_number or not state.repository:
        logger.warning("Missing PR info, skipping publishing")
        state.status = ReviewStatus.COMPLETED
        state.mark_step_complete(WorkflowStep.GITHUB_PUBLISH)
        return state
    
    try:
        from src.integrations.github_client import GitHubClient
        
        # Initialize GitHub client (supports GitHub Enterprise via GITHUB_BASE_URL env var)
        enterprise_url = os.environ.get("GITHUB_BASE_URL", "")
        base_url = f"{enterprise_url}/api/v3" if enterprise_url and enterprise_url in (state.repository.url or "") else None
        client = GitHubClient(state.github_token, base_url=base_url)
        repo_name = state.repository.full_name
        
        # Get report content
        report_content = state.metadata.get("report_github", "")
        if not report_content and state.report:
            report_content = state.report.to_github_summary()
        
        # Post main review comment
        if report_content:
            comment_id = client.create_pr_comment(
                repo=repo_name,
                pr_number=state.pr_number,
                body=report_content,
            )
            state.github_comment_id = comment_id
            logger.info("Posted review comment", comment_id=comment_id)
        
        # Post inline comments for critical/high/medium issues
        inline_comments = []
        for issue in state.all_issues:
            if issue.severity in [IssueSeverity.CRITICAL, IssueSeverity.HIGH, IssueSeverity.MEDIUM]:
                comment = issue.to_inline_comment()
                inline_comments.append(comment)
        
        # Limit inline comments to avoid spam
        if inline_comments:
            inline_comments = inline_comments[:20]  # Max 20 inline comments
            
            # Create review with inline comments
            review_event = _determine_review_event(state)
            
            review_id = client.create_review(
                repo=repo_name,
                pr_number=state.pr_number,
                body=_generate_review_body(state),
                event=review_event,
                comments=inline_comments,
            )
            
            state.github_review_id = review_id
            state.published_comments = inline_comments
            
            logger.info(
                "Created PR review",
                review_id=review_id,
                review_event=review_event,
                inline_comments=len(inline_comments)
            )
        
        state.status = ReviewStatus.COMPLETED
        state.mark_step_complete(WorkflowStep.GITHUB_PUBLISH)
        
        logger.info("GitHub publishing complete")
        
    except ImportError:
        logger.error("GitHub client not available")
        state.add_error("GitHub integration not available", WorkflowStep.GITHUB_PUBLISH)
        state.status = ReviewStatus.COMPLETED
    except Exception as e:
        logger.error("GitHub publishing failed", error=str(e))
        state.add_error(f"GitHub publishing failed: {str(e)}", WorkflowStep.GITHUB_PUBLISH)
        state.status = ReviewStatus.COMPLETED
    
    return state


def _determine_review_event(state: ReviewState) -> str:
    """Determine the GitHub review event type."""
    
    # Check for blocking issues
    has_critical = any(
        issue.severity == IssueSeverity.CRITICAL
        for issue in state.all_issues
    )
    
    if has_critical:
        return "REQUEST_CHANGES"
    
    # Check overall score
    if state.scores.overall_score >= 80:
        return "APPROVE"
    elif state.scores.overall_score >= 60:
        return "COMMENT"
    else:
        return "REQUEST_CHANGES"


def _generate_review_body(state: ReviewState) -> str:
    """Generate the review body text."""
    
    score = state.scores.overall_score
    grade = state.scores.grade
    
    if score >= 80:
        emoji = "✅"
        status = "Looks good!"
    elif score >= 60:
        emoji = "⚠️"
        status = "Needs some improvements"
    else:
        emoji = "❌"
        status = "Significant issues found"
    
    body = f"""
{emoji} **AI Code Review - Score: {score:.0f}/100 (Grade: {grade})**

{status}

**Summary:**
- Security Issues: {len(state.security_issues)}
- Quality Issues: {len(state.quality_issues)}
- Total Issues: {len(state.all_issues)}

See the detailed report comment above for more information.
"""
    
    if state.ai_recommendations:
        body += "\n**Top Recommendations:**\n"
        for rec in state.ai_recommendations[:3]:
            body += f"- {rec}\n"
    
    return body.strip()
