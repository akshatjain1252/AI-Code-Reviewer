"""
LLM Client for AI PR Reviewer.
Provides unified interface for different LLM providers.
"""

from typing import Optional, Any
from abc import ABC, abstractmethod

from src.utils.logger import get_logger
from src.config.settings import get_settings

logger = get_logger(__name__)


class BaseLLMClient(ABC):
    """Base class for LLM clients."""
    
    @abstractmethod
    def generate(
        self,
        prompt: str,
        max_tokens: int = 2000,
        temperature: float = 0.3,
    ) -> str:
        """Generate text from prompt."""
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if the client is available."""
        pass


class AnthropicClient(BaseLLMClient):
    """Anthropic Claude client."""
    
    def __init__(self, api_key: str, model: str = "claude-3-5-sonnet-20241022"):
        self.api_key = api_key
        self.model = model
        self._client = None
    
    def _get_client(self):
        if self._client is None:
            from anthropic import Anthropic
            self._client = Anthropic(api_key=self.api_key)
        return self._client
    
    def generate(
        self,
        prompt: str,
        max_tokens: int = 2000,
        temperature: float = 0.3,
    ) -> str:
        client = self._get_client()
        
        response = client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            temperature=temperature,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )
        
        return response.content[0].text
    
    def is_available(self) -> bool:
        try:
            self._get_client()
            return True
        except Exception:
            return False


class BedrockClient(BaseLLMClient):
    """AWS Bedrock client."""
    
    def __init__(
        self,
        model_id: str,
        region: str = "us-east-1",
        access_key: Optional[str] = None,
        secret_key: Optional[str] = None,
    ):
        self.model_id = model_id
        self.region = region
        self.access_key = access_key
        self.secret_key = secret_key
        self._client = None
    
    def _get_client(self):
        if self._client is None:
            import boto3
            
            kwargs = {"region_name": self.region}
            if self.access_key and self.secret_key:
                kwargs["aws_access_key_id"] = self.access_key
                kwargs["aws_secret_access_key"] = self.secret_key
            
            self._client = boto3.client("bedrock-runtime", **kwargs)
        return self._client
    
    def generate(
        self,
        prompt: str,
        max_tokens: int = 2000,
        temperature: float = 0.3,
    ) -> str:
        import json
        
        client = self._get_client()
        
        body = json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": [
                {"role": "user", "content": prompt}
            ]
        })
        
        response = client.invoke_model(
            modelId=self.model_id,
            body=body,
        )
        
        response_body = json.loads(response["body"].read())
        return response_body["content"][0]["text"]
    
    def is_available(self) -> bool:
        try:
            self._get_client()
            return True
        except Exception:
            return False


class LLMClient:
    """
    Unified LLM client that automatically selects the best available provider.
    """
    
    def __init__(self):
        self.settings = get_settings()
        self._client: Optional[BaseLLMClient] = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize the appropriate LLM client."""
        
        # Try Anthropic first (if not using Bedrock)
        if not self.settings.use_bedrock and self.settings.anthropic_api_key:
            try:
                client = AnthropicClient(
                    api_key=self.settings.anthropic_api_key,
                    model=self.settings.llm_model,
                )
                if client.is_available():
                    self._client = client
                    logger.info("Initialized Anthropic client")
                    return
            except ImportError:
                logger.warning("Anthropic package not installed")
            except Exception as e:
                logger.warning("Failed to initialize Anthropic", error=str(e))
        
        # Try Bedrock
        if self.settings.use_bedrock or (not self._client and self.settings.aws_access_key_id):
            try:
                client = BedrockClient(
                    model_id=self.settings.bedrock_model_id,
                    region=self.settings.aws_region,
                    access_key=self.settings.aws_access_key_id,
                    secret_key=self.settings.aws_secret_access_key,
                )
                if client.is_available():
                    self._client = client
                    logger.info("Initialized Bedrock client")
                    return
            except ImportError:
                logger.warning("boto3 package not installed")
            except Exception as e:
                logger.warning("Failed to initialize Bedrock", error=str(e))
        
        logger.warning("No LLM client available")
    
    @property
    def is_available(self) -> bool:
        """Check if an LLM client is available."""
        return self._client is not None
    
    def generate(
        self,
        prompt: str,
        max_tokens: int = 2000,
        temperature: float = 0.3,
    ) -> str:
        """
        Generate text from prompt.
        
        Args:
            prompt: The prompt to send to the LLM
            max_tokens: Maximum tokens in response
            temperature: Temperature for sampling
            
        Returns:
            Generated text
            
        Raises:
            RuntimeError: If no LLM client is available
        """
        if not self._client:
            raise RuntimeError("No LLM client available")
        
        logger.debug("Calling LLM", prompt_length=len(prompt))
        
        response = self._client.generate(
            prompt=prompt,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        
        logger.debug("LLM response received", response_length=len(response))
        
        return response
    
    def analyze_code(
        self,
        code: str,
        language: str,
        context: Optional[str] = None,
    ) -> str:
        """
        Analyze code and provide review feedback.
        
        Args:
            code: Source code to analyze
            language: Programming language
            context: Additional context about the code
            
        Returns:
            Analysis result
        """
        prompt = f"""Analyze this {language} code and identify any issues:

```{language}
{code}
```

{f"Context: {context}" if context else ""}

Provide a detailed analysis covering:
1. Potential bugs or errors
2. Security vulnerabilities
3. Performance issues
4. Code quality and maintainability
5. Suggested improvements

Format each issue as:
- SEVERITY: (CRITICAL/HIGH/MEDIUM/LOW)
- ISSUE: Description
- LINE: Approximate line number
- FIX: Suggested fix
"""
        
        return self.generate(prompt)
    
    def generate_summary(
        self,
        issues: list[dict],
        files_count: int,
        languages: list[str],
    ) -> str:
        """
        Generate a summary of the review findings.
        
        Args:
            issues: List of issues found
            files_count: Number of files analyzed
            languages: Languages detected
            
        Returns:
            Summary text
        """
        issues_text = "\n".join(
            f"- {i.get('severity', 'UNKNOWN')}: {i.get('title', 'Unknown')}"
            for i in issues[:20]  # Limit to 20 issues
        )
        
        prompt = f"""Based on this code review analysis, provide a concise summary:

Files analyzed: {files_count}
Languages: {", ".join(languages)}

Issues found:
{issues_text}

Provide:
1. A 2-3 sentence executive summary
2. The top 3 most important findings
3. 5 actionable recommendations

Be concise and focus on actionable insights.
"""
        
        return self.generate(prompt, max_tokens=1000)
