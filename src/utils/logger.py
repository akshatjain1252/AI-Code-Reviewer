"""
Logging configuration for AI PR Reviewer.
Uses structlog for structured logging.
"""

import logging
import sys
from typing import Optional

import structlog
from structlog.types import Processor

from src.config.settings import get_settings


def setup_logger(
    level: Optional[str] = None,
    format_type: Optional[str] = None,
) -> None:
    """
    Configure structured logging for the application.
    
    Args:
        level: Log level (DEBUG, INFO, WARNING, ERROR)
        format_type: Output format (json, console)
    """
    settings = get_settings()
    log_level = level or settings.log_level
    log_format = format_type or settings.log_format
    
    # Configure standard logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, log_level.upper()),
    )
    
    # Define processors based on format
    shared_processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.UnicodeDecoder(),
    ]
    
    if log_format == "json":
        # JSON format for production
        processors: list[Processor] = shared_processors + [
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ]
    else:
        # Console format for development
        processors = shared_processors + [
            structlog.dev.ConsoleRenderer(
                colors=True,
                exception_formatter=structlog.dev.plain_traceback,
            ),
        ]
    
    structlog.configure(
        processors=processors,
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, log_level.upper())
        ),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: Optional[str] = None) -> structlog.BoundLogger:
    """
    Get a logger instance.
    
    Args:
        name: Logger name (usually module name)
        
    Returns:
        Configured structlog logger
    """
    logger = structlog.get_logger(name)
    return logger


class LogContext:
    """Context manager for adding temporary context to logs."""
    
    def __init__(self, **kwargs):
        self.context = kwargs
        self._token = None
    
    def __enter__(self):
        self._token = structlog.contextvars.bind_contextvars(**self.context)
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._token:
            structlog.contextvars.unbind_contextvars(*self.context.keys())
        return False


def log_operation(operation: str, **kwargs):
    """
    Decorator to log function entry/exit with timing.
    
    Usage:
        @log_operation("analyze_file")
        def analyze_file(path: str):
            ...
    """
    import functools
    import time
    
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kw):
            logger = get_logger(func.__module__)
            start = time.time()
            
            logger.info(
                f"Starting {operation}",
                operation=operation,
                **kwargs
            )
            
            try:
                result = func(*args, **kw)
                duration = time.time() - start
                logger.info(
                    f"Completed {operation}",
                    operation=operation,
                    duration_ms=round(duration * 1000, 2),
                    **kwargs
                )
                return result
            except Exception as e:
                duration = time.time() - start
                logger.error(
                    f"Failed {operation}",
                    operation=operation,
                    duration_ms=round(duration * 1000, 2),
                    error=str(e),
                    **kwargs
                )
                raise
        
        return wrapper
    return decorator
