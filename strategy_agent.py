"""
Strategy Generator Agent
Main orchestrator for marketing strategy generation
Coordinates business rules, LLM calls, and validation
"""

import asyncio
import time
import logging
from typing import Dict, Optional
from pydantic import ValidationError

# Import internal modules
from business_rules import BusinessRulesEngine
from prompt_builder import PromptBuilder
from output_schema import MarketingStrategy, StrategyGenerationResponse
from llm_client import LLMClient

logger = logging.getLogger(__name__)


class StrategyGeneratorAgent:
    """
    Main agent for generating marketing strategies
    Orchestrates: Business Rules → LLM → Validation → Output
    """
    
    def __init__(self, llm_client: Optional[LLMClient] = None):
        """
        Initialize the strategy generator
        
        Args:
            llm_client: Optional LLM client (if None, will create default)
        """
        self.llm_client = llm_client or LLMClient()
        self.business_rules = BusinessRulesEngine()
        self.prompt_builder = PromptBuilder()
        self.max_retries = 3
    
    async def generate_strategy(
        self,
        sme_profile: Dict,
        trend_data: Dict,
        relevance_threshold: float = 60.0
    ) -> StrategyGenerationResponse:
        """
        Generate a complete marketing strategy
        
        Args:
            sme_profile: Structured SME profile dictionary
            trend_data: Trend signals with relevance scores
            relevance_threshold: Minimum relevance score for trends (default: 60)
        
        Returns:
            StrategyGenerationResponse with strategy or error
        """
        start_time = time.time()
        
        try:
            logger.info("Starting strategy generation")
            
            # STEP 1: Apply business rules (deterministic)
            logger.info("Applying business rules...")
            constraints = self.business_rules.generate_constraints(sme_profile)
            
            # STEP 2: Filter relevant trends
            logger.info(f"Filtering trends with threshold {relevance_threshold}...")
            filtered_trends = self.business_rules.filter_relevant_trends(
                trend_data,
                relevance_threshold=relevance_threshold
            )
            logger.info(f"Filtered to {len(filtered_trends)} relevant trends")
            
            # STEP 3: Build LLM prompt
            logger.info("Building LLM prompt...")
            system_prompt = self.prompt_builder.SYSTEM_PROMPT
            user_prompt = self.prompt_builder.build_user_prompt(
                sme_profile,
                filtered_trends,
                constraints
            )
            
            # STEP 4: Call LLM with retries
            logger.info("Calling LLM for strategy generation...")
            strategy = await self._call_llm_with_retries(
                system_prompt,
                user_prompt,
                max_retries=self.max_retries
            )
            
            if strategy is None:
                raise Exception("Failed to generate valid strategy after retries")
            
            # STEP 5: Calculate metadata
            generation_time = int((time.time() - start_time) * 1000)
            
            metadata = {
                "generation_time_ms": generation_time,
                "llm_provider": self.llm_client.provider,
                "model": self.llm_client.model,
                "trends_considered": len(filtered_trends),
                "relevance_threshold": relevance_threshold,
                "budget_tier": constraints.get("budget_tier"),
                "platforms": constraints.get("selected_platforms"),
            }
            
            logger.info(f"Strategy generated successfully in {generation_time}ms")
            
            return StrategyGenerationResponse(
                success=True,
                strategy=strategy,
                error=None,
                metadata=metadata
            )
        
        except Exception as e:
            logger.error(f"Strategy generation failed: {str(e)}", exc_info=True)
            
            generation_time = int((time.time() - start_time) * 1000)
            
            return StrategyGenerationResponse(
                success=False,
                strategy=None,
                error=str(e),
                metadata={
                    "generation_time_ms": generation_time,
                    "error_type": type(e).__name__
                }
            )
    
    async def _call_llm_with_retries(
        self,
        system_prompt: str,
        user_prompt: str,
        max_retries: int = 3
    ) -> Optional[MarketingStrategy]:
        """
        Call LLM with retry logic for validation failures
        
        Args:
            system_prompt: System instructions
            user_prompt: User input with context
            max_retries: Maximum retry attempts
        
        Returns:
            Validated MarketingStrategy or None if all retries fail
        """
        last_error = None
        last_response = None
        
        for attempt in range(max_retries):
            try:
                logger.info(f"LLM call attempt {attempt + 1}/{max_retries}")
                
                # Call LLM
                response = await self.llm_client.generate(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt
                )
                
                last_response = response
                
                # Extract JSON from response
                logger.debug("Extracting JSON from response...")
                strategy_dict = self.prompt_builder.extract_json_from_response(response)
                
                # Fix budget split if close to 100
                strategy_dict = self.prompt_builder.validate_and_fix_budget_split(strategy_dict)
                
                # Validate with Pydantic
                logger.debug("Validating strategy structure...")
                strategy = MarketingStrategy(**strategy_dict)
                
                logger.info("Strategy validated successfully")
                return strategy
            
            except ValidationError as e:
                last_error = str(e)
                logger.warning(f"Validation error on attempt {attempt + 1}: {last_error}")
                
                # If not last attempt, build retry prompt
                if attempt < max_retries - 1:
                    logger.info("Building retry prompt...")
                    user_prompt = self.prompt_builder.build_retry_prompt(
                        last_response or "",
                        last_error
                    )
                    # Add small delay before retry
                    await asyncio.sleep(1)
            
            except Exception as e:
                last_error = str(e)
                logger.error(f"Error on attempt {attempt + 1}: {last_error}")
                
                if attempt < max_retries - 1:
                    await asyncio.sleep(1)
        
        logger.error(f"All {max_retries} attempts failed. Last error: {last_error}")
        return None
    
    async def generate_strategy_from_submission_id(
        self,
        submission_id: str,
        backend_url: str = "http://localhost:8000",
        trend_agent_url: str = "http://localhost:8001"
    ) -> StrategyGenerationResponse:
        """
        Generate strategy by fetching data from backend and trend agent
        
        Args:
            submission_id: ID of the form submission
            backend_url: Backend API URL
            trend_agent_url: Trend Agent API URL
        
        Returns:
            StrategyGenerationResponse
        """
        import aiohttp
        
        try:
            logger.info(f"Fetching submission {submission_id} from backend...")
            
            async with aiohttp.ClientSession() as session:
                # Fetch submission from backend
                async with session.get(
                    f"{backend_url}/api/v1/forms/submissions/{submission_id}"
                ) as resp:
                    if resp.status != 200:
                        raise Exception(f"Failed to fetch submission: {resp.status}")
                    
                    submission = await resp.json()
                    sme_profile = submission.get("form_data", {})
                
                logger.info("Fetching trends from trend agent...")
                
                # Fetch trends from trend agent
                industry = sme_profile.get("industry", "technology")
                async with session.get(
                    f"{trend_agent_url}/trends",
                    params={"industry": industry, "use_cache": True}
                ) as resp:
                    if resp.status != 200:
                        raise Exception(f"Failed to fetch trends: {resp.status}")
                    
                    trend_data = await resp.json()
            
            # Generate strategy
            return await self.generate_strategy(sme_profile, trend_data)
        
        except Exception as e:
            logger.error(f"Failed to generate strategy from submission: {str(e)}")
            return StrategyGenerationResponse(
                success=False,
                strategy=None,
                error=f"Failed to fetch data: {str(e)}",
                metadata={"submission_id": submission_id}
            )


async def main():
    """
    Example usage of StrategyGeneratorAgent
    """
    # Example SME profile
    sme_profile = {
        "business_name": "Green Leaf Café",
        "industry": "Food & Beverage",
        "business_size": "small",
        "business_stage": "growing",
        "location": "Colombo",
        "monthly_budget": 150000,
        "goals": ["increase foot traffic", "brand awareness", "customer retention"],
        "target_audience": {
            "age_range": "25-40",
            "gender": ["all"],
            "interests": ["coffee", "healthy eating", "social meetups"],
            "buying_frequency": "weekly"
        },
        "platform_preferences": ["Instagram", "Facebook"],
        "challenges": ["low weekday sales", "limited marketing expertise"],
        "unique_selling_proposition": "Organic coffee beans from local farms"
    }
    
    # Example trend data (simplified)
    trend_data = {
        "signals": [
            {
                "title": "Eco-friendly cafes trending in Colombo",
                "category": "industry_trend",
                "relevance_score": 82,
                "summary": "Consumers seeking sustainable dining options"
            },
            {
                "title": "Rainy season affecting foot traffic",
                "category": "weather",
                "relevance_score": 71,
                "summary": "Delivery and online ordering becoming important"
            },
            {
                "title": "Instagram Reels engagement up 40%",
                "category": "platform_trend",
                "relevance_score": 78,
                "summary": "Short-form video content driving engagement"
            }
        ]
    }
    
    # Generate strategy
    agent = StrategyGeneratorAgent()
    result = await agent.generate_strategy(sme_profile, trend_data)
    
    if result.success:
        print("✅ Strategy generated successfully!")
        print(f"Generation time: {result.metadata.get('generation_time_ms')}ms")
        print(f"Pillars: {len(result.strategy.marketing_pillars)}")
        print(f"Platforms: {list(result.strategy.platform_strategy.keys())}")
    else:
        print(f"❌ Generation failed: {result.error}")


if __name__ == "__main__":
    asyncio.run(main())
