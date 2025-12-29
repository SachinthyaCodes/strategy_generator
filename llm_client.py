"""
LLM Client
Supports multiple LLM providers (OpenAI, Anthropic, local models)
Configured for low temperature and JSON output
"""

import os
import logging
from typing import Optional, Dict
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


class BaseLLMClient(ABC):
    """Abstract base class for LLM providers"""
    
    @abstractmethod
    async def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Generate completion from LLM"""
        pass


class OpenAIClient(BaseLLMClient):
    """OpenAI API client (GPT-4, GPT-3.5)"""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4-turbo-preview"):
        try:
            from openai import AsyncOpenAI
        except ImportError:
            raise ImportError("openai package not installed. Run: pip install openai")
        
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OpenAI API key not provided")
        
        self.client = AsyncOpenAI(api_key=self.api_key)
        self.model = model
        self.temperature = 0.3  # Low temperature for consistent JSON output
    
    async def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Generate completion using OpenAI API"""
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=self.temperature,
                response_format={"type": "json_object"}  # Force JSON output
            )
            
            content = response.choices[0].message.content
            logger.info(f"OpenAI response received ({len(content)} chars)")
            return content
        
        except Exception as e:
            logger.error(f"OpenAI API error: {str(e)}")
            raise


class AzureOpenAIClient(BaseLLMClient):
    """Azure OpenAI API client"""
    
    def __init__(self, api_key: Optional[str] = None, endpoint: Optional[str] = None, deployment: Optional[str] = None):
        try:
            from openai import AsyncAzureOpenAI
        except ImportError:
            raise ImportError("openai package not installed. Run: pip install openai")
        
        self.api_key = api_key or os.getenv("LLM_API_KEY") or os.getenv("AZURE_API_KEY")
        self.endpoint = endpoint or os.getenv("AZURE_ENDPOINT")
        self.deployment = deployment or os.getenv("AZURE_DEPLOYMENT_NAME") or "gpt-4"
        
        if not self.api_key:
            raise ValueError("Azure OpenAI API key not provided")
        if not self.endpoint:
            raise ValueError("Azure OpenAI endpoint not provided")
        
        self.client = AsyncAzureOpenAI(
            api_key=self.api_key,
            azure_endpoint=self.endpoint,
            api_version="2024-02-15-preview"
        )
        self.model = self.deployment
        self.temperature = 0.3
    
    async def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Generate completion using Azure OpenAI API"""
        try:
            response = await self.client.chat.completions.create(
                model=self.deployment,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=self.temperature,
                response_format={"type": "json_object"}
            )
            
            content = response.choices[0].message.content
            logger.info(f"Azure OpenAI response received ({len(content)} chars)")
            return content
        
        except Exception as e:
            logger.error(f"Azure OpenAI API error: {str(e)}")
            raise


class AnthropicClient(BaseLLMClient):
    """Anthropic Claude API client"""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "claude-3-5-sonnet-20241022"):
        try:
            from anthropic import AsyncAnthropic
        except ImportError:
            raise ImportError("anthropic package not installed. Run: pip install anthropic")
        
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("Anthropic API key not provided")
        
        self.client = AsyncAnthropic(api_key=self.api_key)
        self.model = model
        self.temperature = 0.3
    
    async def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Generate completion using Anthropic API"""
        try:
            response = await self.client.messages.create(
                model=self.model,
                max_tokens=4000,
                temperature=self.temperature,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": user_prompt}
                ]
            )
            
            content = response.content[0].text
            logger.info(f"Anthropic response received ({len(content)} chars)")
            return content
        
        except Exception as e:
            logger.error(f"Anthropic API error: {str(e)}")
            raise


class MockLLMClient(BaseLLMClient):
    """Mock LLM client for testing (returns valid strategy JSON)"""
    
    def __init__(self):
        self.model = "mock"
        logger.info("Using MockLLMClient (for testing only)")
    
    async def generate(self, system_prompt: str, user_prompt: str) -> str:
        """Return mock strategy JSON"""
        import asyncio
        await asyncio.sleep(0.5)  # Simulate API delay
        
        mock_strategy = {
            "marketing_pillars": [
                {
                    "name": "Local Community Engagement",
                    "goal": "Build strong neighborhood presence through partnerships and events"
                },
                {
                    "name": "Visual Content Excellence",
                    "goal": "Showcase product quality through compelling photography and videos"
                }
            ],
            "content_categories": [
                {
                    "category": "Product Showcase",
                    "examples": [
                        "Signature drink features with ingredients",
                        "New menu item announcements",
                        "Behind-the-bar preparation videos"
                    ]
                },
                {
                    "category": "Customer Stories",
                    "examples": [
                        "Customer testimonial videos",
                        "Regular customer spotlights",
                        "Community member features"
                    ]
                },
                {
                    "category": "Educational Content",
                    "examples": [
                        "Coffee brewing tips and techniques",
                        "Origin stories of coffee beans",
                        "Sustainability practices explained"
                    ]
                }
            ],
            "platform_strategy": {
                "Instagram": "Focus on high-quality visual content with Reels for recipes and behind-the-scenes. Use Stories for daily specials and engagement. Post 5-7 times per week.",
                "Facebook": "Community building through event promotion, customer reviews, and local partnerships. Create Facebook Events for special occasions. Post 3-4 times per week."
            },
            "budget_split": {
                "paid_ads": 25.0,
                "content_creation": 45.0,
                "influencers": 15.0,
                "tools": 15.0
            },
            "copywriting_style": {
                "tone": "friendly",
                "language_mix": "mixed_english_primary"
            },
            "ads_vs_organic": {
                "recommended_ratio": "70:30",
                "reason": "Small budget requires organic content foundation with targeted paid campaigns for special promotions"
            }
        }
        
        import json
        return json.dumps(mock_strategy, indent=2)


class LLMClient:
    """
    Unified LLM client that auto-selects provider based on available API keys
    Falls back to mock client for testing
    """
    
    def __init__(
        self,
        provider: Optional[str] = None,
        api_key: Optional[str] = None,
        model: Optional[str] = None
    ):
        """
        Initialize LLM client
        
        Args:
            provider: "openai", "azure", "anthropic", or "mock" (auto-detect if None)
            api_key: API key for the provider
            model: Specific model to use
        """
        self.provider = provider or self._detect_provider()
        
        if self.provider == "azure":
            self.client = AzureOpenAIClient(
                api_key=api_key,
                endpoint=os.getenv("AZURE_ENDPOINT"),
                deployment=model or os.getenv("AZURE_DEPLOYMENT_NAME") or "gpt-4"
            )
            self.model = self.client.model
        
        elif self.provider == "openai":
            self.client = OpenAIClient(
                api_key=api_key,
                model=model or "gpt-4-turbo-preview"
            )
            self.model = self.client.model
        
        elif self.provider == "anthropic":
            self.client = AnthropicClient(
                api_key=api_key,
                model=model or "claude-3-5-sonnet-20241022"
            )
            self.model = self.client.model
        
        elif self.provider == "mock":
            self.client = MockLLMClient()
            self.model = "mock"
        
        else:
            raise ValueError(f"Unknown provider: {self.provider}")
        
        logger.info(f"LLM Client initialized: provider={self.provider}, model={self.model}")
    
    def _detect_provider(self) -> str:
        """Auto-detect available LLM provider based on environment variables"""
        # Check for Azure OpenAI first (since it's configured)
        if os.getenv("AZURE_ENDPOINT") and (os.getenv("LLM_API_KEY") or os.getenv("AZURE_API_KEY")):
            logger.info("Detected Azure OpenAI configuration")
            return "azure"
        
        elif os.getenv("OPENAI_API_KEY"):
            logger.info("Detected OpenAI API key")
            return "openai"
        
        elif os.getenv("ANTHROPIC_API_KEY"):
            logger.info("Detected Anthropic API key")
            return "anthropic"
        
        else:
            logger.warning("No LLM API keys found, using MockLLMClient")
            return "mock"
    
    async def generate(self, system_prompt: str, user_prompt: str) -> str:
        """
        Generate completion from configured LLM
        
        Args:
            system_prompt: System instructions
            user_prompt: User input
        
        Returns:
            LLM response text
        """
        return await self.client.generate(system_prompt, user_prompt)


# Convenience function for quick testing
async def test_llm_client():
    """Test LLM client with a simple prompt"""
    client = LLMClient()
    
    system_prompt = "You are a helpful assistant. Output only valid JSON."
    user_prompt = 'Output this JSON: {"test": "success", "status": "ok"}'
    
    response = await client.generate(system_prompt, user_prompt)
    print(f"Provider: {client.provider}")
    print(f"Model: {client.model}")
    print(f"Response: {response}")


if __name__ == "__main__":
    import asyncio
    asyncio.run(test_llm_client())
