"""
Configuration settings for AI PR Reviewer.
Uses Pydantic Settings for environment variable management.
"""

from functools import lru_cache
from typing import Literal
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )
    
    # GitHub Configuration
    github_token: str = Field(default="", description="GitHub Personal Access Token")
    github_webhook_secret: str = Field(default="", description="Webhook secret for validation")
    
    # LLM Configuration
    anthropic_api_key: str = Field(default="", description="Anthropic API Key")
    llm_model: str = Field(default="claude-3-5-sonnet-20241022", description="LLM model to use")
    
    # AWS Bedrock Configuration (optional)
    aws_access_key_id: str = Field(default="", description="AWS Access Key")
    aws_secret_access_key: str = Field(default="", description="AWS Secret Key")
    aws_region: str = Field(default="us-east-1", description="AWS Region")
    bedrock_model_id: str = Field(
        default="anthropic.claude-3-5-sonnet-20241022-v2:0",
        description="Bedrock model ID"
    )
    use_bedrock: bool = Field(default=False, description="Use AWS Bedrock instead of Anthropic")
    
    # Server Configuration
    webhook_host: str = Field(default="0.0.0.0", description="Webhook server host")
    webhook_port: int = Field(default=5000, description="Webhook server port")
    debug_mode: bool = Field(default=False, description="Enable debug mode")
    
    # Review Configuration
    min_lines_for_review: int = Field(default=5, description="Minimum lines changed to trigger review")
    max_files_per_pr: int = Field(default=50, description="Maximum files to analyze per PR")
    enable_security_scan: bool = Field(default=True, description="Enable security scanning")
    enable_quality_scan: bool = Field(default=True, description="Enable quality scanning")
    enable_ai_review: bool = Field(default=True, description="Enable AI-powered review")
    blocking_severity: Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"] = Field(
        default="CRITICAL",
        description="Minimum severity to block PR"
    )
    
    # Logging Configuration
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = Field(
        default="INFO",
        description="Logging level"
    )
    log_format: Literal["json", "console"] = Field(
        default="json",
        description="Log output format"
    )
    
    # Cache Configuration
    enable_cache: bool = Field(default=True, description="Enable caching")
    cache_ttl_seconds: int = Field(default=3600, description="Cache TTL in seconds")
    
    # Scoring Weights
    security_weight: float = Field(default=0.40, description="Security score weight")
    quality_weight: float = Field(default=0.25, description="Quality score weight")
    maintainability_weight: float = Field(default=0.20, description="Maintainability score weight")
    best_practices_weight: float = Field(default=0.15, description="Best practices score weight")


class RulesConfig:
    """Configuration for code review rules."""
    
    # File extensions to analyze by language
    LANGUAGE_EXTENSIONS: dict[str, list[str]] = {
        "python": [".py", ".pyw", ".pyi"],
        "javascript": [".js", ".jsx", ".mjs"],
        "typescript": [".ts", ".tsx"],
        "java": [".java"],
        "csharp": [".cs"],
        "go": [".go"],
        "rust": [".rs"],
        "cpp": [".cpp", ".cc", ".cxx", ".hpp", ".h"],
        "ruby": [".rb"],
        "php": [".php"],
    }
    
    # Files/directories to ignore
    IGNORE_PATTERNS: list[str] = [
        "**/node_modules/**",
        "**/.git/**",
        "**/venv/**",
        "**/__pycache__/**",
        "**/.pytest_cache/**",
        "**/dist/**",
        "**/build/**",
        "**/*.min.js",
        "**/*.min.css",
        "**/vendor/**",
        "**/.vscode/**",
        "**/.idea/**",
    ]
    
    # Maximum file size to analyze (in bytes)
    MAX_FILE_SIZE: int = 500_000  # 500KB
    
    # Complexity thresholds
    COMPLEXITY_THRESHOLDS: dict[str, int] = {
        "low": 5,
        "medium": 10,
        "high": 20,
        "very_high": 30,
    }
    
    # Maximum function/method length (lines)
    MAX_FUNCTION_LENGTH: int = 50
    
    # Maximum file length (lines)
    MAX_FILE_LENGTH: int = 500
    
    # Maximum nesting depth
    MAX_NESTING_DEPTH: int = 4


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


def get_rules_config() -> RulesConfig:
    """Get rules configuration."""
    return RulesConfig()
