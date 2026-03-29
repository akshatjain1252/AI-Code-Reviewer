"""
Node 3: Rule Engine Setup
Loads and configures review rules based on detected languages.
"""

from pathlib import Path
from typing import Optional
import yaml

from src.graph.state import ReviewState, WorkflowStep, RuleSet
from src.utils.logger import get_logger
from src.config.settings import get_settings

logger = get_logger(__name__)

# Path to rules directory
RULES_DIR = Path(__file__).parent.parent.parent / "config" / "rules"


def rule_engine_node(state: ReviewState) -> ReviewState:
    """
    Step 3: Rule Engine Setup
    
    This node:
    - Loads language-specific rules
    - Loads security rules
    - Merges custom rules if provided
    - Prepares rule sets for analysis
    
    Args:
        state: Current workflow state
        
    Returns:
        Updated state with active rules
    """
    logger.info(
        "Setting up rule engine",
        review_id=state.review_id,
        languages=list(state.detected_languages.keys())
    )
    
    state.current_step = WorkflowStep.RULE_ENGINE_SETUP
    settings = get_settings()
    
    try:
        active_rules = {}
        
        # Load security rules (always included)
        security_rules = _load_rules_file("security_rules.yaml")
        
        # Load language-specific rules
        for language in state.detected_languages.keys():
            rule_file = f"{language}_rules.yaml"
            rules = _load_rules_file(rule_file)
            
            if rules:
                ruleset = RuleSet(
                    language=language,
                    security_rules=rules.get("security", []) + security_rules.get("secrets", []),
                    quality_rules=rules.get("quality", []),
                    best_practice_rules=rules.get("best_practices", []),
                    maintainability_rules=rules.get("maintainability", []),
                )
                active_rules[language] = ruleset
                logger.info(
                    "Loaded rules for language",
                    language=language,
                    security_count=len(ruleset.security_rules),
                    quality_count=len(ruleset.quality_rules),
                )
            else:
                # Create minimal ruleset with just security rules
                ruleset = RuleSet(
                    language=language,
                    security_rules=security_rules.get("secrets", []) + security_rules.get("owasp", []),
                )
                active_rules[language] = ruleset
                logger.warning(
                    "No specific rules for language, using security only",
                    language=language
                )
        
        # Apply configuration filters
        if not settings.enable_security_scan:
            for ruleset in active_rules.values():
                ruleset.security_rules = []
                
        if not settings.enable_quality_scan:
            for ruleset in active_rules.values():
                ruleset.quality_rules = []
                ruleset.maintainability_rules = []
        
        # Add any custom rules from state
        if state.custom_rules:
            _merge_custom_rules(active_rules, state.custom_rules)
        
        state.active_rules = active_rules
        
        # Store OWASP rules separately for reference
        state.metadata["owasp_rules"] = security_rules.get("owasp", [])
        state.metadata["dangerous_functions"] = security_rules.get("dangerous_functions", {})
        
        # Summary
        total_rules = sum(
            len(r.security_rules) + len(r.quality_rules) + 
            len(r.best_practice_rules) + len(r.maintainability_rules)
            for r in active_rules.values()
        )
        
        logger.info(
            "Rule engine setup complete",
            languages_configured=len(active_rules),
            total_rules=total_rules
        )
        
        state.mark_step_complete(WorkflowStep.RULE_ENGINE_SETUP)
        
    except Exception as e:
        logger.error("Rule engine setup failed", error=str(e))
        state.add_error(f"Rule engine setup failed: {str(e)}", WorkflowStep.RULE_ENGINE_SETUP)
    
    return state


def _load_rules_file(filename: str) -> dict:
    """Load rules from YAML file."""
    
    rules_path = RULES_DIR / filename
    
    if not rules_path.exists():
        logger.debug("Rules file not found", file=filename)
        return {}
    
    try:
        with open(rules_path, "r", encoding="utf-8") as f:
            rules = yaml.safe_load(f)
            return rules or {}
    except yaml.YAMLError as e:
        logger.error("Failed to parse rules file", file=filename, error=str(e))
        return {}


def _merge_custom_rules(active_rules: dict[str, RuleSet], custom_rules: list[dict]) -> None:
    """Merge custom rules into active rulesets."""
    
    for rule in custom_rules:
        language = rule.get("language", "all")
        category = rule.get("category", "quality")
        
        if language == "all":
            # Apply to all languages
            targets = list(active_rules.values())
        elif language in active_rules:
            targets = [active_rules[language]]
        else:
            # Create new ruleset for this language
            active_rules[language] = RuleSet(language=language)
            targets = [active_rules[language]]
        
        for ruleset in targets:
            if category == "security":
                ruleset.security_rules.append(rule)
            elif category == "quality":
                ruleset.quality_rules.append(rule)
            elif category == "best_practices":
                ruleset.best_practice_rules.append(rule)
            elif category == "maintainability":
                ruleset.maintainability_rules.append(rule)


def get_rules_summary(state: ReviewState) -> dict:
    """Get a summary of configured rules."""
    
    summary = {
        "languages": [],
        "total_security_rules": 0,
        "total_quality_rules": 0,
        "total_best_practice_rules": 0,
        "total_maintainability_rules": 0,
    }
    
    for language, ruleset in state.active_rules.items():
        summary["languages"].append(language)
        summary["total_security_rules"] += len(ruleset.security_rules)
        summary["total_quality_rules"] += len(ruleset.quality_rules)
        summary["total_best_practice_rules"] += len(ruleset.best_practice_rules)
        summary["total_maintainability_rules"] += len(ruleset.maintainability_rules)
    
    return summary
