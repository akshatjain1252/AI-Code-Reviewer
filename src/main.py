"""
AI PR Reviewer - Main Entry Point
Automated Code Review System using LangGraph and LLM.
"""

import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from src.utils.logger import setup_logger, get_logger
from src.config.settings import get_settings
from src.graph.state import create_initial_state
from src.graph.workflow import create_review_workflow, run_review_sync
from src.models.review import ReviewType


def main():
    """Main entry point for CLI."""
    from cli.commands import cli
    cli()


def analyze_repository(repo_path: str) -> dict:
    """
    Analyze a local repository.
    
    Args:
        repo_path: Path to the repository
        
    Returns:
        Dictionary with analysis results
    """
    setup_logger()
    logger = get_logger(__name__)
    
    logger.info("Starting repository analysis", path=repo_path)
    
    # Create initial state
    state = create_initial_state(
        review_type=ReviewType.REPOSITORY,
        repo_local_path=repo_path,
    )
    
    # Run the workflow
    result = run_review_sync(state)
    
    # Return results
    return {
        "review_id": result.review_id,
        "status": result.status.value,
        "score": result.scores.overall_score if result.scores else None,
        "grade": result.scores.grade if result.scores else None,
        "issues_count": len(result.all_issues),
        "files_analyzed": len(result.parsed_files),
        "languages": list(result.detected_languages.keys()),
        "summary": result.ai_summary,
        "report": result.report.to_markdown() if result.report else None,
    }


def review_pull_request(
    repo: str,
    pr_number: int,
    github_token: str,
    publish: bool = True,
) -> dict:
    """
    Review a GitHub pull request.
    
    Args:
        repo: Repository name (owner/repo)
        pr_number: Pull request number
        github_token: GitHub personal access token
        publish: Whether to publish results to GitHub
        
    Returns:
        Dictionary with review results
    """
    setup_logger()
    logger = get_logger(__name__)
    
    logger.info(
        "Starting PR review",
        repo=repo,
        pr=pr_number
    )
    
    # Create initial state
    state = create_initial_state(
        review_type=ReviewType.PULL_REQUEST,
        repo_url=f"https://github.com/{repo}",
        pr_number=pr_number,
        github_token=github_token if publish else None,
    )
    
    # Run the workflow
    result = run_review_sync(state)
    
    # Return results
    return {
        "review_id": result.review_id,
        "status": result.status.value,
        "score": result.scores.overall_score if result.scores else None,
        "grade": result.scores.grade if result.scores else None,
        "issues_count": len(result.all_issues),
        "critical_issues": sum(
            1 for i in result.all_issues
            if i.severity.value == "CRITICAL"
        ),
        "recommendation": result.report.recommendation if result.report else None,
        "published": result.github_comment_id is not None,
        "report": result.report.to_markdown() if result.report else None,
    }


def start_webhook_server(host: str = "0.0.0.0", port: int = 5000):
    """
    Start the webhook server for automated PR reviews.
    
    Args:
        host: Server host
        port: Server port
    """
    from src.integrations.webhook_server import run_server
    run_server(host=host, port=port)


if __name__ == "__main__":
    main()
