"""
Quick Azure OpenAI Test
Tests the Strategy Generator with Azure OpenAI
"""

import asyncio
from dotenv import load_dotenv

# Load environment
load_dotenv()

from strategy_agent import StrategyGeneratorAgent

async def main():
    print("\n" + "="*70)
    print("  AZURE OPENAI INTEGRATION TEST")
    print("="*70 + "\n")
    
    # Initialize agent
    print("Initializing Strategy Generator with Azure OpenAI...")
    agent = StrategyGeneratorAgent()
    print(f"✅ Provider: {agent.llm_client.provider}")
    print(f"✅ Model: {agent.llm_client.model}\n")
    
    # Example data
    sme_profile = {
        "business_name": "Green Leaf Café",
        "industry": "Food & Beverage",
        "business_size": "small",
        "location": "Colombo",
        "monthly_budget": 150000,
        "goals": ["increase foot traffic", "brand awareness"],
        "target_audience": {
            "age_range": "25-40",
            "interests": ["coffee", "healthy eating"]
        },
        "platform_preferences": ["Instagram", "Facebook"]
    }
    
    trend_data = {
        "signals": [
            {
                "title": "Eco-friendly cafes trending",
                "relevance_score": 82
            }
        ]
    }
    
    print("Generating strategy...")
    result = await agent.generate_strategy(sme_profile, trend_data)
    
    if result.success:
        print("\n✅ Strategy Generated Successfully!\n")
        print(f"Generation Time: {result.metadata.get('generation_time_ms')}ms")
        print(f"Provider: {result.metadata.get('llm_provider')}")
        print(f"Model: {result.metadata.get('model')}")
        print(f"\nMarketing Pillars: {len(result.strategy.marketing_pillars)}")
        for i, pillar in enumerate(result.strategy.marketing_pillars, 1):
            print(f"  {i}. {pillar.name}")
    else:
        print(f"\n❌ Generation Failed: {result.error}")

if __name__ == "__main__":
    asyncio.run(main())
