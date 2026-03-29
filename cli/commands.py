"""
CLI Commands for AI PR Reviewer.
Provides command-line interface for running reviews.
"""

import sys
import json
from pathlib import Path
from typing import Optional

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from src.config.settings import get_settings, Settings
from src.utils.logger import setup_logger, get_logger
from src.graph.state import create_initial_state
from src.graph.workflow import create_review_workflow, run_review_sync, visualize_workflow
from src.models.review import ReviewType

console = Console()
logger = get_logger(__name__)


@click.group()
@click.option("--debug", is_flag=True, help="Enable debug logging")
@click.pass_context
def cli(ctx, debug: bool):
    """AI PR Reviewer - Automated Code Review System"""
    ctx.ensure_object(dict)
    ctx.obj["debug"] = debug
    
    # Setup logging
    log_level = "DEBUG" if debug else "INFO"
    setup_logger(level=log_level, format_type="console")


@cli.command()
@click.argument("path", type=click.Path(exists=True))
@click.option("--output", "-o", type=click.Path(), help="Output file for report")
@click.option("--format", "output_format", type=click.Choice(["markdown", "json"]), default="markdown")
@click.pass_context
def analyze(ctx, path: str, output: Optional[str], output_format: str):
    """
    Analyze a local repository or directory.
    
    PATH: Path to the repository or directory to analyze.
    """
    console.print(f"\n[bold blue]AI PR Reviewer[/bold blue] - Analyzing: {path}\n")
    
    # Resolve path
    repo_path = Path(path).resolve()
    
    if not repo_path.exists():
        console.print(f"[red]Error:[/red] Path does not exist: {path}")
        sys.exit(1)
    
    # Create review state
    state = create_initial_state(
        review_type=ReviewType.REPOSITORY,
        repo_local_path=str(repo_path),
    )
    
    # Run review with progress
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Running analysis...", total=None)
        
        try:
            result = run_review_sync(state)
            progress.update(task, completed=True)
        except Exception as e:
            progress.stop()
            console.print(f"[red]Error:[/red] Analysis failed: {e}")
            sys.exit(1)
    
    # Display results
    _display_results(result, output, output_format)


@cli.command()
@click.argument("repo")
@click.argument("pr_number", type=int)
@click.option("--token", envvar="GITHUB_TOKEN", help="GitHub token")
@click.option("--output", "-o", type=click.Path(), help="Output file for report")
@click.pass_context
def review_pr(ctx, repo: str, pr_number: int, token: Optional[str], output: Optional[str]):
    """
    Review a GitHub pull request.
    
    REPO: Repository name (owner/repo)
    PR_NUMBER: Pull request number
    """
    if not token:
        console.print("[red]Error:[/red] GitHub token required. Set GITHUB_TOKEN or use --token")
        sys.exit(1)
    
    console.print(f"\n[bold blue]AI PR Reviewer[/bold blue] - PR #{pr_number} in {repo}\n")
    
    # Create review state
    state = create_initial_state(
        review_type=ReviewType.PULL_REQUEST,
        repo_url=f"https://github.com/{repo}",
        pr_number=pr_number,
        github_token=token,
    )
    
    # Run review with progress
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Reviewing PR...", total=None)
        
        try:
            result = run_review_sync(state)
            progress.update(task, completed=True)
        except Exception as e:
            progress.stop()
            console.print(f"[red]Error:[/red] Review failed: {e}")
            sys.exit(1)
    
    # Display results
    _display_results(result, output, "markdown")


@cli.command()
@click.option("--host", default="0.0.0.0", help="Server host")
@click.option("--port", default=5000, type=int, help="Server port")
@click.pass_context
def server(ctx, host: str, port: int):
    """Start the webhook server for automated PR reviews."""
    
    console.print(f"\n[bold blue]AI PR Reviewer[/bold blue] - Webhook Server\n")
    console.print(f"Starting server on {host}:{port}")
    console.print("Press Ctrl+C to stop\n")
    
    from src.integrations.webhook_server import run_server
    
    try:
        run_server(host=host, port=port, debug=ctx.obj.get("debug", False))
    except KeyboardInterrupt:
        console.print("\n[yellow]Server stopped[/yellow]")


@cli.command()
def workflow():
    """Display the review workflow diagram."""
    
    console.print("\n[bold blue]AI PR Reviewer[/bold blue] - Workflow\n")
    
    diagram = visualize_workflow()
    console.print(diagram)
    
    console.print("\n[bold]Workflow Steps:[/bold]")
    steps = [
        ("1", "Repository Analyzer", "Fetch and analyze repo structure"),
        ("2", "Language Detector", "Detect programming languages"),
        ("3", "Rule Engine Setup", "Load review rules"),
        ("4", "Code Parser", "Parse files and extract AST"),
        ("5", "Security Scanner", "Check for vulnerabilities"),
        ("6", "Quality Analyzer", "Analyze code quality"),
        ("7", "AI Reviewer", "LLM-powered deep analysis"),
        ("8", "Scoring Engine", "Calculate scores"),
        ("9", "Report Generator", "Generate structured report"),
        ("10", "GitHub Publisher", "Post results to PR"),
    ]
    
    table = Table(show_header=True)
    table.add_column("Step", style="cyan")
    table.add_column("Name", style="green")
    table.add_column("Description")
    
    for step, name, desc in steps:
        table.add_row(step, name, desc)
    
    console.print(table)


@cli.command()
@click.pass_context
def config(ctx):
    """Display current configuration."""
    
    settings = get_settings()
    
    console.print("\n[bold blue]AI PR Reviewer[/bold blue] - Configuration\n")
    
    table = Table(show_header=True)
    table.add_column("Setting", style="cyan")
    table.add_column("Value")
    
    # Display settings (hide sensitive values)
    safe_settings = {
        "GitHub Token": "***" if settings.github_token else "Not set",
        "Anthropic API Key": "***" if settings.anthropic_api_key else "Not set",
        "AWS Bedrock": "Enabled" if settings.use_bedrock else "Disabled",
        "LLM Model": settings.llm_model,
        "Webhook Port": str(settings.webhook_port),
        "Min Lines for Review": str(settings.min_lines_for_review),
        "Max Files per PR": str(settings.max_files_per_pr),
        "Security Scan": "Enabled" if settings.enable_security_scan else "Disabled",
        "Quality Scan": "Enabled" if settings.enable_quality_scan else "Disabled",
        "AI Review": "Enabled" if settings.enable_ai_review else "Disabled",
        "Blocking Severity": settings.blocking_severity,
    }
    
    for key, value in safe_settings.items():
        table.add_row(key, value)
    
    console.print(table)


def _display_results(state, output: Optional[str], output_format: str):
    """Display review results."""
    
    # Handle dict result from LangGraph
    if isinstance(state, dict):
        scores = state.get('scores')
        parsed_files = state.get('parsed_files', [])
        all_issues = state.get('all_issues', [])
        issue_summary = state.get('issue_summary')
        report = state.get('report')
        errors = state.get('errors', [])
    else:
        scores = state.scores
        parsed_files = state.parsed_files
        all_issues = state.all_issues
        issue_summary = state.issue_summary
        report = state.report
        errors = state.errors
    
    # Results summary
    score = scores.overall_score if scores else 0
    grade = scores.grade if scores else "N/A"
    
    # Color based on score
    if score >= 80:
        score_color = "green"
    elif score >= 60:
        score_color = "yellow"
    else:
        score_color = "red"
    
    # Summary panel
    summary = f"""
[bold]Score:[/bold] [{score_color}]{score:.0f}/100[/{score_color}] (Grade: {grade})
[bold]Files Analyzed:[/bold] {len(parsed_files)}
[bold]Issues Found:[/bold] {len(all_issues)}
"""
    
    if issue_summary:
        summary += f"""
  • Critical: {issue_summary.critical_count}
  • High: {issue_summary.high_count}
  • Medium: {issue_summary.medium_count}
  • Low: {issue_summary.low_count}
"""
    
    console.print(Panel(summary, title="Review Results", border_style="blue"))
    
    # Issues table
    if all_issues:
        table = Table(show_header=True, title="Issues Found")
        table.add_column("Severity", style="bold")
        table.add_column("Category")
        table.add_column("File")
        table.add_column("Title")
        
        for issue in all_issues[:20]:  # Limit display
            sev_color = {
                "CRITICAL": "red",
                "HIGH": "orange1",
                "MEDIUM": "yellow",
                "LOW": "blue",
            }.get(issue.severity.value, "white")
            
            table.add_row(
                f"[{sev_color}]{issue.severity.value}[/{sev_color}]",
                issue.category.value,
                f"{issue.location.file_path}:{issue.location.start_line}",
                issue.title[:50] + "..." if len(issue.title) > 50 else issue.title,
            )
        
        console.print(table)
        
        if len(all_issues) > 20:
            console.print(f"[dim]...and {len(all_issues) - 20} more issues[/dim]")
    
    # Output to file
    if output:
        output_path = Path(output)
        
        # Get additional fields from state (dict or object)
        if isinstance(state, dict):
            review_id = state.get('review_id', '')
            metadata = state.get('metadata', {})
            ai_recommendations = state.get('ai_recommendations', [])
        else:
            review_id = state.review_id
            metadata = state.metadata
            ai_recommendations = state.ai_recommendations
        
        if output_format == "json":
            result_dict = {
                "review_id": review_id,
                "score": score,
                "grade": grade,
                "files_analyzed": len(parsed_files),
                "issues": [
                    {
                        "id": i.id,
                        "severity": i.severity.value,
                        "category": i.category.value,
                        "title": i.title,
                        "file": i.location.file_path,
                        "line": i.location.start_line,
                    }
                    for i in all_issues
                ],
            }
            output_path.write_text(json.dumps(result_dict, indent=2))
        else:
            if report:
                output_path.write_text(report.to_markdown())
            else:
                output_path.write_text(metadata.get("report_markdown", "No report generated"))
        
        console.print(f"\n[green]Report saved to:[/green] {output}")
    else:
        # Get recommendations without file output
        if isinstance(state, dict):
            ai_recommendations = state.get('ai_recommendations', [])
        else:
            ai_recommendations = state.ai_recommendations
    
    # Recommendations
    if ai_recommendations:
        console.print("\n[bold]Recommendations:[/bold]")
        for i, rec in enumerate(ai_recommendations[:5], 1):
            console.print(f"  {i}. {rec}")


if __name__ == "__main__":
    cli()
