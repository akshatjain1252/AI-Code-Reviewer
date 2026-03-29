"""
Tests for the AI PR Reviewer workflow.
"""

import pytest
from pathlib import Path

from src.graph.state import create_initial_state, ReviewState, ParsedFile, RuleSet
from src.graph.workflow import create_review_workflow
from src.models.review import ReviewType
from src.models.issue import Issue, IssueSeverity, IssueCategory, IssueLocation


class TestReviewState:
    """Tests for ReviewState dataclass."""
    
    def test_create_initial_state_repository(self):
        """Test creating initial state for repository review."""
        state = create_initial_state(
            ReviewType.REPOSITORY,
            repo_local_path="."
        )
        
        assert state.review_type == ReviewType.REPOSITORY
        assert state.repo_local_path == "."
        assert state.review_id is not None
        assert len(state.review_id) > 0
    
    def test_create_initial_state_pr(self):
        """Test creating initial state for PR review."""
        state = create_initial_state(
            ReviewType.PULL_REQUEST,
            repo_url="https://github.com/test/repo",
            pr_number=123
        )
        
        assert state.review_type == ReviewType.PULL_REQUEST
        assert state.repo_url == "https://github.com/test/repo"
        assert state.pr_number == 123
    
    def test_add_issue(self):
        """Test adding issues to state."""
        state = create_initial_state(ReviewType.REPOSITORY, repo_local_path=".")
        
        issue = Issue(
            id="TEST-001",
            rule_id="TEST",
            title="Test Issue",
            description="Test description",
            severity=IssueSeverity.HIGH,
            category=IssueCategory.SECURITY,
            location=IssueLocation(file_path="test.py", start_line=1),
        )
        
        state.all_issues.append(issue)
        assert len(state.all_issues) == 1
        assert state.all_issues[0].id == "TEST-001"


class TestParsedFile:
    """Tests for ParsedFile dataclass."""
    
    def test_create_parsed_file(self):
        """Test creating a parsed file."""
        pf = ParsedFile(
            path="test.py",
            language="python",
            content="print('hello')"
        )
        
        assert pf.path == "test.py"
        assert pf.language == "python"
        assert pf.content == "print('hello')"
        assert pf.functions == []
        assert pf.classes == []


class TestRuleSet:
    """Tests for RuleSet dataclass."""
    
    def test_create_ruleset(self):
        """Test creating a ruleset."""
        rs = RuleSet(
            language="python",
            security_rules=[{"id": "SEC001", "name": "test"}],
            quality_rules=[{"id": "QA001", "name": "test"}]
        )
        
        assert rs.language == "python"
        assert len(rs.security_rules) == 1
        assert len(rs.quality_rules) == 1


class TestWorkflow:
    """Integration tests for the workflow."""
    
    def test_create_workflow(self):
        """Test workflow creation."""
        workflow = create_review_workflow()
        assert workflow is not None
    
    def test_workflow_execution(self):
        """Test full workflow execution on current directory."""
        workflow = create_review_workflow()
        initial_state = create_initial_state(
            ReviewType.REPOSITORY,
            repo_local_path="."
        )
        
        result = workflow.invoke(initial_state)
        
        # Result should be a dict
        assert isinstance(result, dict)
        
        # Check required fields exist
        assert "review_id" in result
        assert "all_issues" in result
        assert "scores" in result
        assert "report" in result
        
        # Check scores
        scores = result.get("scores")
        assert scores is not None
        assert hasattr(scores, "overall_score")
        assert 0 <= scores.overall_score <= 100
        assert hasattr(scores, "grade")
        assert scores.grade in ["A+", "A", "B+", "B", "C+", "C", "D", "F"]


class TestNodes:
    """Tests for individual workflow nodes."""
    
    def test_repo_analyzer_node(self):
        """Test repository analyzer node."""
        from src.graph.nodes.repo_analyzer import repo_analyzer_node
        from src.models.review import FileInfo
        
        state = create_initial_state(
            ReviewType.REPOSITORY,
            repo_local_path="."
        )
        
        result = repo_analyzer_node(state)
        
        assert len(result.files_to_review) > 0
        # Files are FileInfo objects
        assert all(isinstance(f, FileInfo) for f in result.files_to_review)
    
    def test_language_detector_node(self):
        """Test language detector node."""
        from src.graph.nodes.repo_analyzer import repo_analyzer_node
        from src.graph.nodes.language_detector import language_detector_node
        
        state = create_initial_state(
            ReviewType.REPOSITORY,
            repo_local_path="."
        )
        state = repo_analyzer_node(state)
        result = language_detector_node(state)
        
        assert result.primary_language is not None
        assert result.detected_languages is not None
        assert len(result.detected_languages) > 0
    
    def test_security_scanner_node(self):
        """Test security scanner node."""
        from src.graph.nodes.repo_analyzer import repo_analyzer_node
        from src.graph.nodes.language_detector import language_detector_node
        from src.graph.nodes.rule_engine import rule_engine_node
        from src.graph.nodes.code_parser import code_parser_node
        from src.graph.nodes.security_scanner import security_scanner_node
        
        state = create_initial_state(
            ReviewType.REPOSITORY,
            repo_local_path="."
        )
        state = repo_analyzer_node(state)
        state = language_detector_node(state)
        state = rule_engine_node(state)
        state = code_parser_node(state)
        result = security_scanner_node(state)
        
        assert isinstance(result.security_issues, list)
        # May or may not find issues depending on codebase
    
    def test_scoring_engine_node(self):
        """Test scoring engine node."""
        from src.graph.nodes.repo_analyzer import repo_analyzer_node
        from src.graph.nodes.language_detector import language_detector_node
        from src.graph.nodes.rule_engine import rule_engine_node
        from src.graph.nodes.code_parser import code_parser_node
        from src.graph.nodes.security_scanner import security_scanner_node
        from src.graph.nodes.quality_analyzer import quality_analyzer_node
        from src.graph.nodes.scoring_engine import scoring_engine_node
        
        state = create_initial_state(
            ReviewType.REPOSITORY,
            repo_local_path="."
        )
        state = repo_analyzer_node(state)
        state = language_detector_node(state)
        state = rule_engine_node(state)
        state = code_parser_node(state)
        state = security_scanner_node(state)
        state = quality_analyzer_node(state)
        result = scoring_engine_node(state)
        
        assert result.scores is not None
        assert 0 <= result.scores.overall_score <= 100


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
