"""
LangGraph Workflow Definition for AI PR Reviewer.
Defines the 10-step review workflow using LangGraph.
"""

from typing import Literal, TypedDict
from datetime import datetime

from langgraph.graph import StateGraph, END, START
from langgraph.checkpoint.memory import MemorySaver

from src.graph.state import ReviewState, WorkflowStep
from src.models.review import ReviewStatus
from src.utils.logger import get_logger

# Import all nodes
from src.graph.nodes.repo_analyzer import repo_analyzer_node
from src.graph.nodes.language_detector import language_detector_node
from src.graph.nodes.rule_engine import rule_engine_node
from src.graph.nodes.code_parser import code_parser_node
from src.graph.nodes.security_scanner import security_scanner_node
from src.graph.nodes.quality_analyzer import quality_analyzer_node
from src.graph.nodes.ai_reviewer import ai_reviewer_node
from src.graph.nodes.scoring_engine import scoring_engine_node
from src.graph.nodes.report_generator import report_generator_node
from src.graph.nodes.github_publisher import github_publisher_node

logger = get_logger(__name__)


def should_continue(state: ReviewState) -> Literal["continue", "end"]:
    """
    Determine if workflow should continue or end.
    
    Returns "end" if:
    - Status is FAILED
    - There are critical errors
    - No files to review
    """
    if state.status == ReviewStatus.FAILED:
        return "end"
    
    if len(state.errors) > 0 and any("critical" in e.lower() for e in state.errors):
        return "end"
    
    return "continue"


def should_publish_to_github(state: ReviewState) -> Literal["publish", "skip"]:
    """
    Determine if we should publish results to GitHub.
    
    Publishes if:
    - GitHub token is available
    - This is a PR review
    - PR info is available
    """
    logger.debug("should_publish_to_github check",
        has_token=bool(state.github_token),
        pr_number=state.pr_number,
    )
    if not state.github_token:
        logger.warning("Skipping GitHub publish: no github_token")
        return "skip"
    
    if not state.pr_number:
        logger.warning("Skipping GitHub publish: no pr_number")
        return "skip"
    
    return "publish"


def handle_error(state: ReviewState) -> ReviewState:
    """Handle workflow errors and set failure state."""
    state.status = ReviewStatus.FAILED
    state.current_step = WorkflowStep.FAILED
    state.completed_at = datetime.utcnow()
    logger.error(
        "Workflow failed",
        review_id=state.review_id,
        errors=state.errors
    )
    return state


def finalize_workflow(state: ReviewState) -> ReviewState:
    """Finalize the workflow without GitHub publishing."""
    state.status = ReviewStatus.COMPLETED
    state.current_step = WorkflowStep.COMPLETED
    state.completed_at = datetime.utcnow()
    logger.info(
        "Workflow completed (local only)",
        review_id=state.review_id,
        issues_found=len(state.all_issues),
        score=state.scores.overall_score
    )
    return state


def create_review_workflow(
    with_checkpointing: bool = False,
) -> StateGraph:
    """
    Create the LangGraph workflow for code review.
    
    The workflow consists of 10 steps:
    1. Repository Analysis - Fetch and analyze repo structure
    2. Language Detection - Detect programming languages
    3. Rule Engine Setup - Load appropriate rules
    4. Code Parsing - Parse files and extract AST
    5. Security Scanning - Check for vulnerabilities
    6. Quality Analysis - Analyze code quality
    7. AI Review - LLM-powered deep analysis
    8. Scoring - Calculate scores
    9. Report Generation - Generate structured report
    10. GitHub Publishing - Post results to PR
    
    Args:
        with_checkpointing: Enable state checkpointing
        
    Returns:
        Compiled LangGraph StateGraph
    """
    
    # Create the graph
    workflow = StateGraph(ReviewState)
    
    # Add all nodes
    workflow.add_node("repo_analyzer", repo_analyzer_node)
    workflow.add_node("language_detector", language_detector_node)
    workflow.add_node("rule_engine", rule_engine_node)
    workflow.add_node("code_parser", code_parser_node)
    workflow.add_node("security_scanner", security_scanner_node)
    workflow.add_node("quality_analyzer", quality_analyzer_node)
    workflow.add_node("ai_reviewer", ai_reviewer_node)
    workflow.add_node("scoring_engine", scoring_engine_node)
    workflow.add_node("report_generator", report_generator_node)
    workflow.add_node("github_publisher", github_publisher_node)
    workflow.add_node("handle_error", handle_error)
    workflow.add_node("finalize", finalize_workflow)
    
    # Define the edges (workflow flow)
    
    # Start -> Repo Analysis
    workflow.add_edge(START, "repo_analyzer")
    
    # Repo Analysis -> Language Detection (with error check)
    workflow.add_conditional_edges(
        "repo_analyzer",
        should_continue,
        {
            "continue": "language_detector",
            "end": "handle_error"
        }
    )
    
    # Language Detection -> Rule Engine
    workflow.add_conditional_edges(
        "language_detector",
        should_continue,
        {
            "continue": "rule_engine",
            "end": "handle_error"
        }
    )
    
    # Rule Engine -> Code Parser
    workflow.add_conditional_edges(
        "rule_engine",
        should_continue,
        {
            "continue": "code_parser",
            "end": "handle_error"
        }
    )
    
    # Code Parser -> Security Scanner
    workflow.add_conditional_edges(
        "code_parser",
        should_continue,
        {
            "continue": "security_scanner",
            "end": "handle_error"
        }
    )
    
    # Security Scanner -> Quality Analyzer
    workflow.add_edge("security_scanner", "quality_analyzer")
    
    # Quality Analyzer -> AI Reviewer
    workflow.add_edge("quality_analyzer", "ai_reviewer")
    
    # AI Reviewer -> Scoring Engine
    workflow.add_edge("ai_reviewer", "scoring_engine")
    
    # Scoring Engine -> Report Generator
    workflow.add_edge("scoring_engine", "report_generator")
    
    # Report Generator -> Conditional GitHub Publish
    workflow.add_conditional_edges(
        "report_generator",
        should_publish_to_github,
        {
            "publish": "github_publisher",
            "skip": "finalize"
        }
    )
    
    # GitHub Publisher -> End
    workflow.add_edge("github_publisher", END)
    
    # Error handler -> End
    workflow.add_edge("handle_error", END)
    
    # Finalize -> End
    workflow.add_edge("finalize", END)
    
    # Compile the graph
    if with_checkpointing:
        memory = MemorySaver()
        return workflow.compile(checkpointer=memory)
    
    return workflow.compile()


async def run_review(
    state: ReviewState,
    workflow: StateGraph = None,
) -> ReviewState:
    """
    Run the complete review workflow.
    
    Args:
        state: Initial review state
        workflow: Optional pre-compiled workflow
        
    Returns:
        Final review state with results
    """
    if workflow is None:
        workflow = create_review_workflow()
    
    logger.info(
        "Starting review workflow",
        review_id=state.review_id,
        review_type=state.review_type.value
    )
    
    state.status = ReviewStatus.IN_PROGRESS
    
    try:
        # Run the workflow
        final_state = await workflow.ainvoke(state)
        return final_state
    except Exception as e:
        logger.error("Workflow execution failed", error=str(e))
        state.add_error(f"Workflow execution failed: {str(e)}")
        state.status = ReviewStatus.FAILED
        state.current_step = WorkflowStep.FAILED
        return state


def run_review_sync(
    state: ReviewState,
    workflow: StateGraph = None,
) -> ReviewState:
    """
    Run the complete review workflow synchronously.
    
    Args:
        state: Initial review state
        workflow: Optional pre-compiled workflow
        
    Returns:
        Final review state with results
    """
    if workflow is None:
        workflow = create_review_workflow()
    
    logger.info(
        "Starting review workflow (sync)",
        review_id=state.review_id,
        review_type=state.review_type.value
    )
    
    state.status = ReviewStatus.IN_PROGRESS
    
    try:
        # Run the workflow synchronously
        final_state = workflow.invoke(state)
        # LangGraph returns a dict; convert back to ReviewState if needed
        if isinstance(final_state, dict):
            for key, value in final_state.items():
                if hasattr(state, key):
                    setattr(state, key, value)
            return state
        return final_state
    except Exception as e:
        logger.error("Workflow execution failed", error=str(e))
        state.add_error(f"Workflow execution failed: {str(e)}")
        state.status = ReviewStatus.FAILED
        state.current_step = WorkflowStep.FAILED
        return state


# Visualization helper
def visualize_workflow() -> str:
    """
    Generate a Mermaid diagram of the workflow.
    
    Returns:
        Mermaid diagram string
    """
    return """
```mermaid
graph TD
    START((Start)) --> A[1. Repo Analyzer]
    A --> |success| B[2. Language Detector]
    A --> |error| ERR[Handle Error]
    
    B --> |success| C[3. Rule Engine]
    B --> |error| ERR
    
    C --> |success| D[4. Code Parser]
    C --> |error| ERR
    
    D --> |success| E[5. Security Scanner]
    D --> |error| ERR
    
    E --> F[6. Quality Analyzer]
    F --> G[7. AI Reviewer]
    G --> H[8. Scoring Engine]
    H --> I[9. Report Generator]
    
    I --> |has GitHub token| J[10. GitHub Publisher]
    I --> |no token| FIN[Finalize]
    
    J --> END((End))
    FIN --> END
    ERR --> END
    
    style A fill:#e1f5fe
    style B fill:#e1f5fe
    style C fill:#e1f5fe
    style D fill:#e1f5fe
    style E fill:#ffebee
    style F fill:#fff3e0
    style G fill:#f3e5f5
    style H fill:#e8f5e9
    style I fill:#e8f5e9
    style J fill:#e3f2fd
    style ERR fill:#ffcdd2
```
"""
