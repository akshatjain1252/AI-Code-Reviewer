"""
Node 9: Report Generator
Generates structured reports in multiple formats.
"""

from datetime import datetime
from typing import Optional

from src.graph.state import ReviewState, WorkflowStep
from src.models.report import Report
from src.models.issue import IssueSeverity
from src.utils.logger import get_logger

logger = get_logger(__name__)


def report_generator_node(state: ReviewState) -> ReviewState:
    """
    Step 9: Report Generator
    
    This node:
    - Generates comprehensive review report
    - Creates markdown and JSON outputs
    - Prepares GitHub comment format
    
    Args:
        state: Current workflow state
        
    Returns:
        Updated state with generated report
    """
    logger.info(
        "Starting report generation",
        review_id=state.review_id
    )
    
    state.current_step = WorkflowStep.REPORT_GENERATION
    
    try:
        # Create the report
        result = state.to_result()
        
        report = Report.from_review_result(
            result=result,
            review_id=state.review_id,
            repository_name=state.repository.full_name if state.repository else "",
            pr_number=state.pr_number,
            pr_title=state.pr_info.title if state.pr_info else None,
        )
        
        # Generate executive summary
        report.executive_summary = _generate_executive_summary(state, report)
        
        # Add custom sections
        report.sections = _generate_report_sections(state)
        
        state.report = report
        
        # Store formatted outputs in metadata
        state.metadata["report_markdown"] = report.to_markdown()
        state.metadata["report_github"] = report.to_github_summary()
        
        logger.info(
            "Report generation complete",
            overall_score=report.overall_score,
            grade=report.grade,
            total_issues=len(state.all_issues)
        )
        
        state.mark_step_complete(WorkflowStep.REPORT_GENERATION)
        
    except Exception as e:
        logger.error("Report generation failed", error=str(e))
        state.add_error(f"Report generation failed: {str(e)}", WorkflowStep.REPORT_GENERATION)
    
    return state


def _generate_executive_summary(state: ReviewState, report: Report) -> str:
    """Generate executive summary for the report."""
    
    files_analyzed = len(state.parsed_files)
    total_issues = len(state.all_issues)
    critical_issues = report.issue_summary.critical_count if report.issue_summary else 0
    
    # Determine overall assessment
    if report.overall_score >= 90:
        assessment = "excellent"
        emoji = "✅"
    elif report.overall_score >= 80:
        assessment = "good"
        emoji = "👍"
    elif report.overall_score >= 70:
        assessment = "acceptable with improvements needed"
        emoji = "⚠️"
    elif report.overall_score >= 60:
        assessment = "needs significant improvements"
        emoji = "⚠️"
    else:
        assessment = "requires major refactoring"
        emoji = "❌"
    
    summary = f"""
{emoji} **Overall Assessment:** The codebase quality is **{assessment}** with a score of **{report.overall_score:.0f}/100** (Grade: {report.grade}).

**Analysis Overview:**
- Files analyzed: {files_analyzed}
- Total issues found: {total_issues}
- Critical issues: {critical_issues}
- Primary language: {state.primary_language or 'Unknown'}
"""
    
    if critical_issues > 0:
        summary += f"\n⛔ **Action Required:** {critical_issues} critical issue(s) must be addressed before merge.\n"
    
    if state.ai_summary:
        summary += f"\n**AI Insights:**\n{state.ai_summary[:500]}{'...' if len(state.ai_summary) > 500 else ''}\n"
    
    return summary.strip()


def _generate_report_sections(state: ReviewState) -> list:
    """Generate report sections."""
    
    from src.models.report import ReportSection
    
    sections = []
    
    # Files Analyzed Section
    files_section = ReportSection(
        id="files",
        title="Files Analyzed",
        order=1,
        content=_generate_files_section(state),
        data={
            "total": len(state.parsed_files),
            "skipped": len(state.skipped_files),
            "by_language": state.detected_languages,
        }
    )
    sections.append(files_section)
    
    # Security Section
    if state.security_issues:
        security_section = ReportSection(
            id="security",
            title="Security Analysis",
            order=2,
            content=_generate_security_section(state),
            data={"count": len(state.security_issues)},
        )
        sections.append(security_section)
    
    # Quality Section
    if state.quality_issues:
        quality_section = ReportSection(
            id="quality",
            title="Code Quality",
            order=3,
            content=_generate_quality_section(state),
            data={"count": len(state.quality_issues)},
        )
        sections.append(quality_section)
    
    # Complexity Section
    if state.complexity_metrics:
        complexity_section = ReportSection(
            id="complexity",
            title="Complexity Analysis",
            order=4,
            content=_generate_complexity_section(state),
            data=state.complexity_metrics,
        )
        sections.append(complexity_section)
    
    # Recommendations Section
    if state.ai_recommendations:
        recs_section = ReportSection(
            id="recommendations",
            title="Recommendations",
            order=5,
            content=_generate_recommendations_section(state),
        )
        sections.append(recs_section)
    
    return sections


def _generate_files_section(state: ReviewState) -> str:
    """Generate files analysis section content."""
    
    lines = [
        f"### Files Summary",
        f"- **Total files analyzed:** {len(state.parsed_files)}",
        f"- **Files skipped:** {len(state.skipped_files)}",
        "",
        "### Language Distribution",
    ]
    
    total = sum(state.detected_languages.values())
    for lang, count in sorted(state.detected_languages.items(), key=lambda x: -x[1]):
        pct = (count / total * 100) if total > 0 else 0
        lines.append(f"- {lang}: {count} files ({pct:.1f}%)")
    
    if state.frameworks_detected:
        lines.extend([
            "",
            "### Frameworks/Tools Detected",
        ])
        for fw in state.frameworks_detected:
            lines.append(f"- {fw}")
    
    return "\n".join(lines)


def _generate_security_section(state: ReviewState) -> str:
    """Generate security section content."""
    
    lines = [
        f"Found **{len(state.security_issues)}** security issues.",
        "",
    ]
    
    # Group by severity
    by_severity = {}
    for issue in state.security_issues:
        sev = issue.severity.value
        if sev not in by_severity:
            by_severity[sev] = []
        by_severity[sev].append(issue)
    
    for severity in ["CRITICAL", "HIGH", "MEDIUM", "LOW"]:
        if severity in by_severity:
            issues = by_severity[severity]
            emoji = IssueSeverity[severity].emoji
            lines.append(f"### {emoji} {severity} ({len(issues)})")
            lines.append("")
            for issue in issues[:5]:  # Limit display
                lines.append(f"- **{issue.title}** - `{issue.location.file_path}:{issue.location.start_line}`")
            if len(issues) > 5:
                lines.append(f"- _...and {len(issues) - 5} more_")
            lines.append("")
    
    return "\n".join(lines)


def _generate_quality_section(state: ReviewState) -> str:
    """Generate quality section content."""
    
    lines = [
        f"Found **{len(state.quality_issues)}** quality issues.",
        "",
    ]
    
    # Group by category
    by_category = {}
    for issue in state.quality_issues:
        cat = issue.category.value
        if cat not in by_category:
            by_category[cat] = []
        by_category[cat].append(issue)
    
    for category, issues in by_category.items():
        lines.append(f"### {category.replace('_', ' ').title()} ({len(issues)})")
        lines.append("")
        for issue in issues[:5]:
            lines.append(f"- {issue.title} - `{issue.location.file_path}:{issue.location.start_line}`")
        if len(issues) > 5:
            lines.append(f"- _...and {len(issues) - 5} more_")
        lines.append("")
    
    return "\n".join(lines)


def _generate_complexity_section(state: ReviewState) -> str:
    """Generate complexity section content."""
    
    lines = ["### File Complexity Metrics", ""]
    
    # Sort by complexity
    sorted_files = sorted(
        state.complexity_metrics.items(),
        key=lambda x: x[1].get("cyclomatic_complexity", 0),
        reverse=True
    )[:10]
    
    if sorted_files:
        lines.append("| File | Lines | Functions | Complexity |")
        lines.append("|------|-------|-----------|------------|")
        
        for file_path, metrics in sorted_files:
            short_path = file_path.split("/")[-1] if "/" in file_path else file_path
            lines.append(
                f"| {short_path} | {metrics.get('total_lines', 0)} | "
                f"{metrics.get('functions_count', 0)} | "
                f"{metrics.get('cyclomatic_complexity', 'N/A')} |"
            )
    
    return "\n".join(lines)


def _generate_recommendations_section(state: ReviewState) -> str:
    """Generate recommendations section content."""
    
    lines = ["Based on the analysis, here are the top recommendations:", ""]
    
    for i, rec in enumerate(state.ai_recommendations[:5], 1):
        lines.append(f"{i}. {rec}")
    
    return "\n".join(lines)
