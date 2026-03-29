"""
Node 7: AI Reviewer
Uses LLM (Claude) for deep code analysis and intelligent review.
"""

from typing import Optional
from uuid import uuid4

from src.graph.state import ReviewState, WorkflowStep, ParsedFile
from src.models.issue import Issue, IssueSeverity, IssueCategory, IssueLocation
from src.utils.logger import get_logger
from src.config.settings import get_settings

logger = get_logger(__name__)

# AI Review prompt template
REVIEW_PROMPT = """You are an expert code reviewer. Analyze the following code and provide a detailed review.

**File:** {file_path}
**Language:** {language}

**Code:**
```{language}
{code}
```

**Context:**
- Functions in this file: {functions}
- Classes in this file: {classes}
- Imports: {imports}

**Your Task:**
1. Identify any bugs or potential issues
2. Find logic errors or edge cases not handled
3. Suggest improvements for readability and maintainability
4. Check for security concerns not caught by static analysis
5. Evaluate error handling and edge cases
6. Assess overall code quality

**Output Format:**
For each issue found, provide:
- SEVERITY: CRITICAL / HIGH / MEDIUM / LOW
- CATEGORY: BUG / SECURITY / QUALITY / PERFORMANCE / MAINTAINABILITY
- LINE: approximate line number
- TITLE: short title
- DESCRIPTION: detailed explanation
- SUGGESTION: how to fix it

If the code looks good, mention positive aspects and any minor suggestions.

Begin your review:
"""

SUMMARY_PROMPT = """Based on your review of the codebase, provide:

1. **Executive Summary** (2-3 sentences): Overall assessment of the code quality
2. **Key Strengths** (bullet points): What the code does well
3. **Critical Issues** (if any): Issues that must be fixed
4. **Top 5 Recommendations**: Actionable suggestions for improvement

Files reviewed: {files_count}
Total issues found: {issues_count}
Languages: {languages}

Be concise and actionable.
"""


def ai_reviewer_node(state: ReviewState) -> ReviewState:
    """
    Step 7: AI Reviewer
    
    This node:
    - Sends code to LLM for intelligent analysis
    - Extracts issues from AI response
    - Generates summary and recommendations
    
    Args:
        state: Current workflow state
        
    Returns:
        Updated state with AI review results
    """
    logger.info(
        "Starting AI review",
        review_id=state.review_id,
        files_count=len(state.parsed_files)
    )
    
    state.current_step = WorkflowStep.AI_REVIEW
    settings = get_settings()
    
    if not settings.enable_ai_review:
        logger.info("AI review disabled, skipping")
        state.mark_step_complete(WorkflowStep.AI_REVIEW)
        return state
    
    ai_issues = []
    
    try:
        # Initialize LLM client
        llm_client = _get_llm_client(settings)
        
        if llm_client is None:
            logger.warning("No LLM client available, using fallback analysis")
            _fallback_analysis(state)
            state.mark_step_complete(WorkflowStep.AI_REVIEW)
            return state
        
        # Review each file (limit to avoid token limits)
        files_to_review = state.parsed_files[:10]  # Limit files

        # If no parsed files, build synthetic ParsedFile objects from PR patch content
        if not files_to_review and state.files_to_review:
            for fi in state.files_to_review[:10]:
                content = fi.content or ""
                if not content and fi.patch:
                    content = "\n".join(
                        line[1:] for line in fi.patch.splitlines()
                        if line.startswith("+") and not line.startswith("+++")
                    )
                if content:
                    from src.graph.state import ParsedFile
                    pf = ParsedFile(
                        path=fi.path,
                        language=fi.language or "python",
                        content=content,
                        functions=[],
                        classes=[],
                        imports=[],
                    )
                    files_to_review.append(pf)
        
        for parsed_file in files_to_review:
            try:
                issues = _review_file_with_ai(parsed_file, llm_client)
                ai_issues.extend(issues)
            except Exception as e:
                logger.warning(
                    "AI review failed for file",
                    file=parsed_file.path,
                    error=str(e)
                )
        
        # Generate overall summary
        summary, recommendations = _generate_summary(
            state,
            llm_client,
            ai_issues
        )
        
        state.ai_issues = ai_issues.copy()  # Use copy to prevent loop issues
        state.ai_summary = summary
        state.ai_recommendations = recommendations
        
        # Add AI issues to all issues (direct append to avoid infinite loop)
        for issue in list(ai_issues):
            issue.is_ai_generated = True
            state.all_issues.append(issue)
        
        logger.info(
            "AI review complete",
            issues_found=len(ai_issues),
            has_summary=bool(summary)
        )
        
        state.mark_step_complete(WorkflowStep.AI_REVIEW)
        
    except Exception as e:
        logger.error("AI review failed", error=str(e))
        state.add_warning(f"AI review partially failed: {str(e)}")
        _fallback_analysis(state)
        state.mark_step_complete(WorkflowStep.AI_REVIEW)
    
    return state


def _get_llm_client(settings):
    """Get configured LLM client."""
    
    # Try Anthropic first
    if settings.anthropic_api_key:
        try:
            from anthropic import Anthropic
            return Anthropic(api_key=settings.anthropic_api_key)
        except ImportError:
            logger.warning("Anthropic package not installed")
        except Exception as e:
            logger.warning("Failed to initialize Anthropic client", error=str(e))
    
    # Try AWS Bedrock
    if settings.use_bedrock and settings.aws_access_key_id:
        try:
            import boto3
            return boto3.client(
                "bedrock-runtime",
                region_name=settings.aws_region,
                aws_access_key_id=settings.aws_access_key_id,
                aws_secret_access_key=settings.aws_secret_access_key,
            )
        except ImportError:
            logger.warning("boto3 package not installed")
        except Exception as e:
            logger.warning("Failed to initialize Bedrock client", error=str(e))
    
    return None


def _review_file_with_ai(parsed_file: ParsedFile, llm_client) -> list[Issue]:
    """Review a single file with AI."""
    
    issues = []
    
    # Prepare context
    functions = ", ".join(
        f.get("name", "unknown") if isinstance(f, dict) else str(f)
        for f in parsed_file.functions[:10]
    ) or "None"
    
    classes = ", ".join(
        c.get("name", "unknown") if isinstance(c, dict) else str(c)
        for c in parsed_file.classes[:10]
    ) or "None"
    
    imports = ", ".join(parsed_file.imports[:20]) or "None"
    
    # Truncate code if too long (limit to ~4000 chars for token management)
    code = parsed_file.content
    if len(code) > 4000:
        code = code[:4000] + "\n... (truncated)"
    
    prompt = REVIEW_PROMPT.format(
        file_path=parsed_file.path,
        language=parsed_file.language or "unknown",
        code=code,
        functions=functions,
        classes=classes,
        imports=imports,
    )
    
    # Call LLM
    try:
        response = _call_llm(llm_client, prompt)
        issues = _parse_ai_response(response, parsed_file.path)
    except Exception as e:
        logger.warning("LLM call failed", error=str(e))
    
    return issues


def _call_llm(client, prompt: str) -> str:
    """Call the LLM and get response."""
    
    settings = get_settings()
    
    # Check client type
    if hasattr(client, "messages"):
        # Anthropic client
        response = client.messages.create(
            model=settings.llm_model,
            max_tokens=2000,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )
        return response.content[0].text
    
    elif hasattr(client, "invoke_model"):
        # Bedrock client
        import json
        
        body = json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 2000,
            "messages": [
                {"role": "user", "content": prompt}
            ]
        })
        
        response = client.invoke_model(
            modelId=settings.bedrock_model_id,
            body=body,
        )
        
        response_body = json.loads(response["body"].read())
        return response_body["content"][0]["text"]
    
    raise ValueError("Unknown LLM client type")


def _parse_ai_response(response: str, file_path: str) -> list[Issue]:
    """Parse AI response to extract issues."""
    
    issues = []
    
    # Parse response (simplified - in production use structured output)
    lines = response.split("\n")
    current_issue = {}
    
    for line in lines:
        line = line.strip()
        
        if line.startswith("SEVERITY:"):
            if current_issue.get("title"):
                issues.append(_create_issue_from_parsed(current_issue, file_path))
            current_issue = {"severity": line.split(":", 1)[1].strip()}
        elif line.startswith("CATEGORY:"):
            current_issue["category"] = line.split(":", 1)[1].strip()
        elif line.startswith("LINE:"):
            try:
                current_issue["line"] = int(line.split(":", 1)[1].strip())
            except ValueError:
                current_issue["line"] = 1
        elif line.startswith("TITLE:"):
            current_issue["title"] = line.split(":", 1)[1].strip()
        elif line.startswith("DESCRIPTION:"):
            current_issue["description"] = line.split(":", 1)[1].strip()
        elif line.startswith("SUGGESTION:"):
            current_issue["suggestion"] = line.split(":", 1)[1].strip()
    
    # Don't forget last issue
    if current_issue.get("title"):
        issues.append(_create_issue_from_parsed(current_issue, file_path))
    
    return issues


def _create_issue_from_parsed(parsed: dict, file_path: str) -> Issue:
    """Create Issue object from parsed AI response."""
    
    # Map severity
    severity_map = {
        "CRITICAL": IssueSeverity.CRITICAL,
        "HIGH": IssueSeverity.HIGH,
        "MEDIUM": IssueSeverity.MEDIUM,
        "LOW": IssueSeverity.LOW,
    }
    severity = severity_map.get(
        parsed.get("severity", "").upper(),
        IssueSeverity.MEDIUM
    )
    
    # Map category
    category_map = {
        "BUG": IssueCategory.BUG,
        "SECURITY": IssueCategory.SECURITY,
        "QUALITY": IssueCategory.QUALITY,
        "PERFORMANCE": IssueCategory.PERFORMANCE,
        "MAINTAINABILITY": IssueCategory.MAINTAINABILITY,
    }
    category = category_map.get(
        parsed.get("category", "").upper(),
        IssueCategory.QUALITY
    )
    
    return Issue(
        id=f"AI-{uuid4().hex[:8]}",
        rule_id="AI_REVIEW",
        title=parsed.get("title", "AI-detected issue"),
        description=parsed.get("description", ""),
        severity=severity,
        category=category,
        location=IssueLocation(
            file_path=file_path,
            start_line=parsed.get("line", 1),
        ),
        suggested_fix=parsed.get("suggestion"),
        is_ai_generated=True,
        confidence=0.8,  # AI confidence score
    )


def _generate_summary(
    state: ReviewState,
    llm_client,
    ai_issues: list[Issue]
) -> tuple[Optional[str], list[str]]:
    """Generate overall summary using AI."""
    
    try:
        prompt = SUMMARY_PROMPT.format(
            files_count=len(state.parsed_files),
            issues_count=len(state.all_issues) + len(ai_issues),
            languages=", ".join(state.detected_languages.keys()),
        )
        
        response = _call_llm(llm_client, prompt)
        
        # Extract summary and recommendations
        summary = response.split("**Top 5 Recommendations**")[0].strip()
        
        # Extract recommendations
        recommendations = []
        if "Recommendation" in response or "1." in response:
            for line in response.split("\n"):
                line = line.strip()
                if line and (line[0].isdigit() or line.startswith("-")):
                    rec = line.lstrip("0123456789.-) ").strip()
                    if rec:
                        recommendations.append(rec)
        
        return summary, recommendations[:5]
        
    except Exception as e:
        logger.warning("Failed to generate summary", error=str(e))
        return None, []


def _fallback_analysis(state: ReviewState) -> None:
    """Fallback when AI is not available."""
    
    # Generate basic summary from existing analysis
    total_issues = len(state.security_issues) + len(state.quality_issues)
    critical = len([i for i in state.all_issues if i.severity == IssueSeverity.CRITICAL])
    
    state.ai_summary = f"""
## Code Review Summary

Analyzed {len(state.parsed_files)} files across {len(state.detected_languages)} languages.

**Issues Found:** {total_issues}
- Critical: {critical}
- Security: {len(state.security_issues)}
- Quality: {len(state.quality_issues)}

*Note: AI-powered deep analysis was not available. Results are from static analysis only.*
"""
    
    state.ai_recommendations = [
        "Review and address all critical security issues before merging",
        "Consider adding more inline documentation",
        "Ensure adequate test coverage for new code",
        "Review complexity metrics and refactor where needed",
        "Follow consistent coding standards across the codebase",
    ]
