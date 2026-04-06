"""Configuration management for the web scraper."""

import os
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()


@dataclass
class Config:
    """Main configuration class for the web scraper."""

    # Project paths
    project_root: Path = field(default_factory=lambda: Path(__file__).parent.parent.parent)
    data_dir: Path = field(init=False)
    logs_dir: Path = field(init=False)

    # HTTP Settings
    timeout: int = 30
    max_retries: int = 3
    retry_delay: float = 1.0
    user_agent: str = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"

    # Rate Limiting
    requests_per_minute: int = 30
    delay_between_requests: float = 2.0

    # Browser Settings
    headless: bool = True
    page_load_timeout: int = 30
    chrome_driver_path: Optional[str] = None

    # Database
    database_url: Optional[str] = None
    redis_url: Optional[str] = None
    mongodb_uri: Optional[str] = None

    # Logging
    log_level: str = "INFO"
    log_file: str = "logs/scraper.log"

    # Export
    export_path: str = "data/exports"
    export_format: str = "json"

    def __post_init__(self):
        """Initialize derived paths."""
        self.data_dir = self.project_root / "data"
        self.logs_dir = self.project_root / "logs"

        # Ensure directories exist
        self.data_dir.mkdir(exist_ok=True)
        self.logs_dir.mkdir(exist_ok=True)
        (self.data_dir / "exports").mkdir(exist_ok=True)

        # Load from environment
        self.database_url = os.getenv("DATABASE_URL", self.database_url)
        self.redis_url = os.getenv("REDIS_URL", self.redis_url)
        self.mongodb_uri = os.getenv("MONGODB_URI", self.mongodb_uri)
        self.chrome_driver_path = os.getenv("CHROME_DRIVER_PATH", self.chrome_driver_path)

    @classmethod
    def from_env(cls) -> "Config":
        """Create Config from environment variables."""
        return cls(
            timeout=int(os.getenv("TIMEOUT", 30)),
            max_retries=int(os.getenv("MAX_RETRIES", 3)),
            requests_per_minute=int(os.getenv("MAX_REQUESTS_PER_MINUTE", 30)),
            headless=os.getenv("HEADLESS_MODE", "true").lower() == "true",
            log_level=os.getenv("LOG_LEVEL", "INFO"),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert config to dictionary."""
        return {
            "timeout": self.timeout,
            "max_retries": self.max_retries,
            "requests_per_minute": self.requests_per_minute,
            "headless": self.headless,
            "log_level": self.log_level,
        }


# Global config instance
config = Config.from_env()