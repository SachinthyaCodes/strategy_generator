"""
Configuration Management
Loads settings from environment variables
"""

import os
from typing import Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Application configuration"""
    
    # LLM Configuration
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "")  # Empty = auto-detect
    
    # Azure OpenAI
    AZURE_ENDPOINT: Optional[str] = os.getenv("AZURE_ENDPOINT")
    AZURE_DEPLOYMENT_NAME: str = os.getenv("AZURE_DEPLOYMENT_NAME", "gpt-4")
    LLM_API_KEY: Optional[str] = os.getenv("LLM_API_KEY")  # Azure API key
    
    # OpenAI
    OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4-turbo-preview")
    
    # Anthropic
    ANTHROPIC_API_KEY: Optional[str] = os.getenv("ANTHROPIC_API_KEY")
    ANTHROPIC_MODEL: str = os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20241022")
    
    # Service URLs
    BACKEND_URL: str = os.getenv("BACKEND_URL", "http://localhost:8000")
    TREND_AGENT_URL: str = os.getenv("TREND_AGENT_URL", "http://localhost:8001")
    
    # Strategy Generation Settings
    RELEVANCE_THRESHOLD: float = float(os.getenv("RELEVANCE_THRESHOLD", "60.0"))
    MAX_LLM_RETRIES: int = int(os.getenv("MAX_LLM_RETRIES", "3"))
    LLM_TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE", "0.3"))
    
    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    
    @classmethod
    def validate(cls) -> bool:
        """Validate configuration"""
        issues = []
        
        # Check LLM provider if not using mock
        if cls.LLM_PROVIDER and cls.LLM_PROVIDER != "mock":
            if cls.LLM_PROVIDER == "azure":
                if not cls.LLM_API_KEY:
                    issues.append("LLM_API_KEY (Azure) not set")
                if not cls.AZURE_ENDPOINT:
                    issues.append("AZURE_ENDPOINT not set")
            elif cls.LLM_PROVIDER == "openai" and not cls.OPENAI_API_KEY:
                issues.append("OPENAI_API_KEY not set")
            elif cls.LLM_PROVIDER == "anthropic" and not cls.ANTHROPIC_API_KEY:
                issues.append("ANTHROPIC_API_KEY not set")
        
        if issues:
            print(f"⚠️  Configuration issues: {', '.join(issues)}")
            print("   Falling back to mock LLM client for testing")
        
        return len(issues) == 0


# Global config instance
config = Config()
