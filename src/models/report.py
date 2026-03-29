"""
Report data models for generating structured review reports.
"""

from datetime import datetime
from enum import Enum
from typing import Optional, Any
from pydantic import BaseModel, Field

from .issue import Issue, IssueSummary, IssueSeverity, IssueCategory
from .review import ReviewResult, ReviewScores


class ReportFormat(str, Enum):
    """Output format for reports."""
    MARKDOWN = "markdown"
    JSON = "json"
    HTML = "html"


class ReportSection(BaseModel):
    """A section within a report."""
    
    id: str = Field(..., description="Section identifier")
    title: str = Field(..., description="Section title")
    content: str = Field(default="", description="Section content")
    order: int = Field(default=0, description="Display order")
    
    # Optional sub-sections
    subsections: list["ReportSection"] = Field(default_factory=list)
    
    # Data attachment
    data: Optional[dict[str, Any]] = Field(None)


class ScoreBreakdown(BaseModel):
    """Detailed score breakdown for reporting."""
    
    category: str
    score: float
    weight: float
    weighted_score: float
    issue_count: int
    details: list[str] = Field(default_factory=list)


class Report(BaseModel):
    """Complete review report."""
    
    # Metadata
    id: str = Field(..., description="Report ID")
    title: str = Field(default="Code Review Report")
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Review reference
    review_id: str = Field(..., description="Associated review ID")
    repository_name: str = Field(default="")
    pr_number: Optional[int] = Field(None)
    pr_title: Optional[str] = Field(None)
    
    # Summary
    executive_summary: str = Field(default="")
    overall_score: float = Field(default=100.0)
    grade: str = Field(default="A")
    recommendation: str = Field(default="")
    
    # Detailed breakdown
    scores: ReviewScores = Field(default_factory=ReviewScores)
    score_breakdown: list[ScoreBreakdown] = Field(default_factory=list)
    
    # Issues
    issue_summary: Optional[IssueSummary] = Field(None)
    critical_issues: list[Issue] = Field(default_factory=list)
    high_issues: list[Issue] = Field(default_factory=list)
    medium_issues: list[Issue] = Field(default_factory=list)
    low_issues: list[Issue] = Field(default_factory=list)
    
    # Sections
    sections: list[ReportSection] = Field(default_factory=list)
    
    # AI Insights
    ai_analysis: Optional[str] = Field(None)
    ai_recommendations: list[str] = Field(default_factory=list)
    
    @classmethod
    def from_review_result(cls, result: ReviewResult, review_id: str, **kwargs) -> "Report":
        """Create report from review result."""
        # Categorize issues by severity
        critical = [i for i in result.issues if i.severity == IssueSeverity.CRITICAL]
        high = [i for i in result.issues if i.severity == IssueSeverity.HIGH]
        medium = [i for i in result.issues if i.severity == IssueSeverity.MEDIUM]
        low = [i for i in result.issues if i.severity == IssueSeverity.LOW]
        
        # Create score breakdown
        breakdown = [
            ScoreBreakdown(
                category="Security",
                score=result.scores.security_score,
                weight=result.scores.weights["security"],
                weighted_score=result.scores.security_score * result.scores.weights["security"],
                issue_count=len([i for i in result.issues if i.category == IssueCategory.SECURITY]),
            ),
            ScoreBreakdown(
                category="Quality",
                score=result.scores.quality_score,
                weight=result.scores.weights["quality"],
                weighted_score=result.scores.quality_score * result.scores.weights["quality"],
                issue_count=len([i for i in result.issues if i.category == IssueCategory.QUALITY]),
            ),
            ScoreBreakdown(
                category="Maintainability",
                score=result.scores.maintainability_score,
                weight=result.scores.weights["maintainability"],
                weighted_score=result.scores.maintainability_score * result.scores.weights["maintainability"],
                issue_count=len([i for i in result.issues if i.category == IssueCategory.MAINTAINABILITY]),
            ),
            ScoreBreakdown(
                category="Best Practices",
                score=result.scores.best_practices_score,
                weight=result.scores.weights["best_practices"],
                weighted_score=result.scores.best_practices_score * result.scores.weights["best_practices"],
                issue_count=len([i for i in result.issues if i.category == IssueCategory.BEST_PRACTICES]),
            ),
        ]
        
        # Generate recommendation
        if result.has_blocking_issues:
            recommendation = "⛔ CHANGES REQUIRED: Critical security issues found that must be addressed before merge."
        elif result.scores.overall_score >= 80:
            recommendation = "✅ APPROVED: Code meets quality standards with minor suggestions."
        elif result.scores.overall_score >= 60:
            recommendation = "⚠️ NEEDS REVIEW: Several issues found that should be addressed."
        else:
            recommendation = "❌ NOT RECOMMENDED: Significant issues found. Major refactoring needed."
        
        return cls(
            id=f"report-{review_id}",
            review_id=review_id,
            overall_score=result.scores.overall_score,
            grade=result.scores.grade,
            recommendation=recommendation,
            scores=result.scores,
            score_breakdown=breakdown,
            issue_summary=result.summary,
            critical_issues=critical,
            high_issues=high,
            medium_issues=medium,
            low_issues=low,
            ai_analysis=result.ai_summary,
            ai_recommendations=result.ai_recommendations,
            **kwargs
        )
    
    def to_markdown(self) -> str:
        """Generate markdown report."""
        lines = [
            f"# {self.title}",
            "",
            f"**Generated:** {self.generated_at.strftime('%Y-%m-%d %H:%M:%S UTC')}",
        ]
        
        if self.repository_name:
            lines.append(f"**Repository:** {self.repository_name}")
        if self.pr_number:
            lines.append(f"**PR:** #{self.pr_number} - {self.pr_title or ''}")
        
        # Executive Summary
        lines.extend([
            "",
            "---",
            "",
            "## Executive Summary",
            "",
            f"**Overall Score:** {self.overall_score:.1f}/100 (Grade: {self.grade})",
            "",
            self.recommendation,
            "",
        ])
        
        # Score Breakdown
        lines.extend([
            "## Score Breakdown",
            "",
            "| Category | Score | Weight | Weighted | Issues |",
            "|----------|-------|--------|----------|--------|",
        ])
        
        for sb in self.score_breakdown:
            lines.append(
                f"| {sb.category} | {sb.score:.1f} | {sb.weight:.0%} | "
                f"{sb.weighted_score:.1f} | {sb.issue_count} |"
            )
        
        # Issue Summary
        if self.issue_summary:
            lines.extend([
                "",
                "## Issues Summary",
                "",
                f"- 🔴 **Critical:** {self.issue_summary.critical_count}",
                f"- 🟠 **High:** {self.issue_summary.high_count}",
                f"- 🟡 **Medium:** {self.issue_summary.medium_count}",
                f"- 🔵 **Low:** {self.issue_summary.low_count}",
                f"- **Total:** {self.issue_summary.total_count}",
                "",
            ])
        
        # Critical Issues
        if self.critical_issues:
            lines.extend([
                "## 🔴 Critical Issues",
                "",
            ])
            for issue in self.critical_issues:
                lines.extend([
                    f"### {issue.title}",
                    f"**File:** `{issue.location.file_path}` ({issue.location.line_range})",
                    "",
                    issue.description,
                    "",
                ])
                if issue.suggested_fix:
                    lines.extend([f"**Fix:** {issue.suggested_fix}", ""])
        
        # High Issues
        if self.high_issues:
            lines.extend([
                "## 🟠 High Priority Issues",
                "",
            ])
            for issue in self.high_issues:
                lines.append(
                    f"- **{issue.title}** - `{issue.location.file_path}:{issue.location.start_line}` - {issue.description[:100]}..."
                )
            lines.append("")
        
        # Medium Issues
        if self.medium_issues:
            lines.extend([
                "## 🟡 Medium Priority Issues",
                "",
            ])
            for issue in self.medium_issues:
                lines.append(
                    f"- **{issue.title}** - `{issue.location.file_path}:{issue.location.start_line}`"
                )
            lines.append("")
        
        # AI Analysis
        if self.ai_analysis:
            lines.extend([
                "## AI Analysis",
                "",
                self.ai_analysis,
                "",
            ])
        
        # AI Recommendations
        if self.ai_recommendations:
            lines.extend([
                "## Recommendations",
                "",
            ])
            for rec in self.ai_recommendations:
                lines.append(f"- {rec}")
            lines.append("")
        
        lines.extend([
            "---",
            "",
            "*Generated by AI PR Reviewer*",
        ])
        
        return "\n".join(lines)
    
    def to_github_summary(self) -> str:
        """Generate concise summary for GitHub PR comment."""
        emoji = "✅" if self.overall_score >= 80 else "⚠️" if self.overall_score >= 60 else "❌"
        
        lines = [
            f"## {emoji} AI Code Review - Score: {self.overall_score:.0f}/100 ({self.grade})",
            "",
            self.recommendation,
            "",
        ]
        
        if self.issue_summary and self.issue_summary.total_count > 0:
            lines.extend([
                "### Issues Found",
                "",
                f"| 🔴 Critical | 🟠 High | 🟡 Medium | 🔵 Low |",
                f"|-------------|---------|-----------|--------|",
                f"| {self.issue_summary.critical_count} | {self.issue_summary.high_count} | "
                f"{self.issue_summary.medium_count} | {self.issue_summary.low_count} |",
                "",
            ])
        
        if self.critical_issues:
            lines.append("### ⛔ Critical Issues to Address:")
            for issue in self.critical_issues[:5]:  # Limit to top 5
                lines.append(f"- `{issue.location.file_path}:{issue.location.start_line}` - {issue.title}")
            lines.append("")
        
        if self.ai_recommendations:
            lines.append("### 💡 Key Recommendations:")
            for rec in self.ai_recommendations[:3]:  # Top 3
                lines.append(f"- {rec}")
        
        lines.extend([
            "",
            "<details>",
            "<summary>View Full Report</summary>",
            "",
            self.to_markdown(),
            "",
            "</details>",
        ])
        
        return "\n".join(lines)


# Update forward reference
ReportSection.model_rebuild()
