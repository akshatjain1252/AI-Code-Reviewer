"""
File utilities for reading and analyzing files.
"""

import os
import fnmatch
from pathlib import Path
from typing import Optional, Generator
from dataclasses import dataclass

from src.config.settings import RulesConfig
from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class FileMetadata:
    """Metadata about a file."""
    path: str
    absolute_path: str
    extension: str
    size_bytes: int
    lines_count: int
    language: Optional[str]
    is_binary: bool
    encoding: str


class FileUtils:
    """Utility class for file operations."""
    
    # Binary file signatures
    BINARY_SIGNATURES = [
        b'\x89PNG',      # PNG
        b'\xff\xd8\xff',  # JPEG
        b'GIF8',         # GIF
        b'PK\x03\x04',   # ZIP
        b'\x7fELF',      # ELF
        b'MZ',           # EXE
        b'\x00\x00\x01\x00',  # ICO
    ]
    
    def __init__(self, base_path: Optional[str] = None):
        """
        Initialize FileUtils.
        
        Args:
            base_path: Base directory path
        """
        self.base_path = Path(base_path) if base_path else Path.cwd()
        self.rules_config = RulesConfig()
    
    def is_binary(self, file_path: str) -> bool:
        """
        Check if a file is binary.
        
        Args:
            file_path: Path to file
            
        Returns:
            True if file is binary
        """
        full_path = self.base_path / file_path
        
        try:
            with open(full_path, "rb") as f:
                header = f.read(32)
                
                # Check for binary signatures
                for sig in self.BINARY_SIGNATURES:
                    if header.startswith(sig):
                        return True
                
                # Check for null bytes
                chunk = f.read(8192)
                if b'\x00' in chunk:
                    return True
                    
            return False
        except Exception:
            return True
    
    def read_file(
        self,
        file_path: str,
        encoding: str = "utf-8",
    ) -> Optional[str]:
        """
        Read file content.
        
        Args:
            file_path: Path to file
            encoding: File encoding
            
        Returns:
            File content or None if unreadable
        """
        full_path = self.base_path / file_path
        
        try:
            # Check file size
            if full_path.stat().st_size > self.rules_config.MAX_FILE_SIZE:
                logger.warning(
                    "File too large, skipping",
                    file=file_path,
                    size=full_path.stat().st_size
                )
                return None
            
            # Check if binary
            if self.is_binary(file_path):
                logger.debug("Skipping binary file", file=file_path)
                return None
            
            return full_path.read_text(encoding=encoding)
            
        except UnicodeDecodeError:
            # Try with different encodings
            for enc in ["latin-1", "cp1252", "iso-8859-1"]:
                try:
                    return full_path.read_text(encoding=enc)
                except UnicodeDecodeError:
                    continue
            logger.warning("Could not decode file", file=file_path)
            return None
        except Exception as e:
            logger.error("Error reading file", file=file_path, error=str(e))
            return None
    
    def get_file_metadata(self, file_path: str) -> Optional[FileMetadata]:
        """
        Get metadata about a file.
        
        Args:
            file_path: Path to file
            
        Returns:
            FileMetadata or None
        """
        full_path = self.base_path / file_path
        
        if not full_path.exists():
            return None
        
        try:
            stat = full_path.stat()
            extension = full_path.suffix.lower()
            is_binary = self.is_binary(file_path)
            
            lines_count = 0
            encoding = "utf-8"
            
            if not is_binary:
                content = self.read_file(file_path)
                if content:
                    lines_count = len(content.splitlines())
            
            language = self.detect_language(file_path)
            
            return FileMetadata(
                path=file_path,
                absolute_path=str(full_path.absolute()),
                extension=extension,
                size_bytes=stat.st_size,
                lines_count=lines_count,
                language=language,
                is_binary=is_binary,
                encoding=encoding,
            )
        except Exception as e:
            logger.error("Error getting file metadata", file=file_path, error=str(e))
            return None
    
    def detect_language(self, file_path: str) -> Optional[str]:
        """
        Detect programming language from file path.
        
        Args:
            file_path: Path to file
            
        Returns:
            Language name or None
        """
        extension = Path(file_path).suffix.lower()
        
        for language, extensions in self.rules_config.LANGUAGE_EXTENSIONS.items():
            if extension in extensions:
                return language
        
        # Special filenames
        filename = Path(file_path).name.lower()
        special_files = {
            "dockerfile": "docker",
            "makefile": "make",
            "jenkinsfile": "groovy",
            "cmakelists.txt": "cmake",
            ".gitignore": "gitignore",
            "requirements.txt": "pip",
            "package.json": "npm",
            "cargo.toml": "rust",
            "go.mod": "go",
        }
        
        return special_files.get(filename)
    
    def should_ignore(self, file_path: str) -> bool:
        """
        Check if file should be ignored.
        
        Args:
            file_path: Path to file
            
        Returns:
            True if file should be ignored
        """
        for pattern in self.rules_config.IGNORE_PATTERNS:
            if fnmatch.fnmatch(file_path, pattern):
                return True
            # Also check without **/ prefix
            if pattern.startswith("**/"):
                simple_pattern = pattern[3:]
                if fnmatch.fnmatch(file_path, simple_pattern):
                    return True
                if fnmatch.fnmatch(file_path, f"*/{simple_pattern}"):
                    return True
        return False
    
    def list_files(
        self,
        extensions: Optional[list[str]] = None,
        include_ignored: bool = False,
    ) -> Generator[str, None, None]:
        """
        List files in the base directory.
        
        Args:
            extensions: Filter by extensions
            include_ignored: Include ignored files
            
        Yields:
            File paths relative to base_path
        """
        for root, dirs, files in os.walk(self.base_path):
            # Skip hidden directories
            dirs[:] = [d for d in dirs if not d.startswith(".")]
            
            for filename in files:
                full_path = Path(root) / filename
                rel_path = str(full_path.relative_to(self.base_path))
                
                # Normalize path separators
                rel_path = rel_path.replace("\\", "/")
                
                # Check ignore patterns
                if not include_ignored and self.should_ignore(rel_path):
                    continue
                
                # Check extensions
                if extensions:
                    ext = Path(filename).suffix.lower()
                    if ext not in extensions:
                        continue
                
                yield rel_path
    
    def count_lines(self, content: str) -> dict:
        """
        Count different types of lines in content.
        
        Args:
            content: File content
            
        Returns:
            Dict with line counts
        """
        lines = content.splitlines()
        total = len(lines)
        blank = sum(1 for line in lines if not line.strip())
        comment = 0
        code = 0
        
        in_multiline_comment = False
        
        for line in lines:
            stripped = line.strip()
            
            if not stripped:
                continue
            
            # Python/Shell comments
            if stripped.startswith("#"):
                comment += 1
                continue
            
            # C-style single line comments
            if stripped.startswith("//"):
                comment += 1
                continue
            
            # C-style multi-line comments
            if "/*" in stripped:
                in_multiline_comment = True
            
            if in_multiline_comment:
                comment += 1
                if "*/" in stripped:
                    in_multiline_comment = False
                continue
            
            # Python docstrings (simplified)
            if stripped.startswith('"""') or stripped.startswith("'''"):
                comment += 1
                continue
            
            code += 1
        
        return {
            "total": total,
            "code": code,
            "comment": comment,
            "blank": blank,
        }
    
    def get_file_hash(self, file_path: str) -> Optional[str]:
        """
        Get SHA256 hash of file content.
        
        Args:
            file_path: Path to file
            
        Returns:
            Hex digest of hash
        """
        import hashlib
        
        full_path = self.base_path / file_path
        
        try:
            sha256 = hashlib.sha256()
            with open(full_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    sha256.update(chunk)
            return sha256.hexdigest()
        except Exception:
            return None
