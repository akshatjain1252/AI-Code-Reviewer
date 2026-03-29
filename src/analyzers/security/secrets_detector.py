"""
Secret detection module.
"""

import re
from typing import Optional
from dataclasses import dataclass

from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class SecretMatch:
    """A detected secret."""
    type: str
    pattern_name: str
    line: int
    column: int
    value_masked: str
    confidence: float


class SecretsDetector:
    """Detects hardcoded secrets in source code."""
    
    # Secret patterns
    PATTERNS = [
        {
            "name": "aws_access_key",
            "pattern": r"AKIA[0-9A-Z]{16}",
            "type": "AWS Access Key",
            "confidence": 0.95,
        },
        {
            "name": "github_token",
            "pattern": r"ghp_[a-zA-Z0-9]{36}",
            "type": "GitHub Token",
            "confidence": 0.95,
        },
        {
            "name": "generic_secret",
            "pattern": r"(?:password|secret|api_?key|token)\s*[=:]\s*['\"][^'\"]{8,}['\"]",
            "type": "Generic Secret",
            "confidence": 0.7,
        },
        {
            "name": "private_key",
            "pattern": r"-----BEGIN (?:RSA |EC |DSA )?PRIVATE KEY-----",
            "type": "Private Key",
            "confidence": 0.99,
        },
        {
            "name": "jwt",
            "pattern": r"eyJ[a-zA-Z0-9_-]*\.[a-zA-Z0-9_-]*\.[a-zA-Z0-9_-]*",
            "type": "JWT Token",
            "confidence": 0.85,
        },
    ]
    
    def __init__(self):
        self.logger = get_logger(__name__)
    
    def scan(self, content: str, file_path: str) -> list[SecretMatch]:
        """
        Scan content for secrets.
        
        Args:
            content: File content
            file_path: Path to file
            
        Returns:
            List of detected secrets
        """
        secrets = []
        lines = content.splitlines()
        
        for pattern_info in self.PATTERNS:
            pattern = pattern_info["pattern"]
            
            for line_num, line in enumerate(lines, 1):
                # Skip comments
                if line.strip().startswith(('#', '//', '/*', '*')):
                    continue
                
                matches = re.finditer(pattern, line, re.IGNORECASE)
                
                for match in matches:
                    value = match.group(0)
                    masked = self._mask_value(value)
                    
                    secrets.append(SecretMatch(
                        type=pattern_info["type"],
                        pattern_name=pattern_info["name"],
                        line=line_num,
                        column=match.start(),
                        value_masked=masked,
                        confidence=pattern_info["confidence"],
                    ))
        
        return secrets
    
    def _mask_value(self, value: str) -> str:
        """Mask a secret value for safe display."""
        if len(value) <= 8:
            return "****"
        return value[:4] + "****" + value[-4:]
