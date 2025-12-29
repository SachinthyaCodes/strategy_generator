"""
Test Script for Strategy Generator
Run various tests to verify functionality
"""

import asyncio
import sys
import json
from typing import Dict

# Add parent directory to path
sys.path.insert(0, ".")

from strategy_agent import StrategyGeneratorAgent
from llm_client import LLMClient
from business_rules import BusinessRulesEngine
from output_schema import MarketingStrategy


def print_section(title: str):
    """Print section header"""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70 + "\n")


def print_success(message: str):
    """Print success message"""
    print(f"✅ {message}")


def print_error(message: str):
    """Print error message"""
    print(f"❌ {message}")


def print_info(message: str):
    """Print info message"""
    print(f"ℹ️  {message}")


# Test data
EXAMPLE_SME_PROFILE = {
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

EXAMPLE_TREND_DATA = {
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


async def test_business_rules():
    """Test business rules engine"""
    print_section("Test 1: Business Rules Engine")
    
    try:
        rules = BusinessRulesEngine()
        
        # Test budget classification
        print_info("Testing budget classification...")
        assert rules.classify_budget(30000) == "micro"
        assert rules.classify_budget(100000) == "small"
        assert rules.classify_budget(300000) == "medium"
        assert rules.classify_budget(600000) == "large"
        print_success("Budget classification working")
        
        # Test budget split
        print_info("Testing budget split calculation...")
        split = rules.calculate_budget_split(150000, "small", ["Instagram", "Facebook"])
        total = sum(split.values())
        assert abs(total - 100.0) < 0.01, f"Budget split doesn't sum to 100: {total}"
        print_success(f"Budget split valid: {split}")
        
        # Test constraints generation
        print_info("Testing constraints generation...")
        constraints = rules.generate_constraints(EXAMPLE_SME_PROFILE)
        assert "budget_tier" in constraints
        assert "selected_platforms" in constraints
        assert "pillar_count" in constraints
        print_success(f"Constraints generated: {len(constraints)} rules")
        
        # Test trend filtering
        print_info("Testing trend filtering...")
        filtered = rules.filter_relevant_trends(EXAMPLE_TREND_DATA, relevance_threshold=70)
        assert len(filtered) == 3, f"Expected 3 trends, got {len(filtered)}"
        print_success(f"Trend filtering working: {len(filtered)} trends above threshold")
        
        print_success("All business rules tests passed!\n")
        return True
    
    except Exception as e:
        print_error(f"Business rules test failed: {str(e)}\n")
        return False


async def test_llm_client():
    """Test LLM client initialization"""
    print_section("Test 2: LLM Client")
    
    try:
        print_info("Initializing LLM client...")
        client = LLMClient()
        
        print_success(f"LLM Client initialized: {client.provider}/{client.model}")
        
        # Test simple generation
        print_info("Testing LLM generation...")
        response = await client.generate(
            system_prompt="You are a helpful assistant. Output only valid JSON.",
            user_prompt='Output this JSON: {"test": "success", "number": 42}'
        )
        
        print_info(f"Response received ({len(response)} chars)")
        
        # Try to parse as JSON
        try:
            data = json.loads(response)
            print_success(f"Valid JSON response: {data}")
        except:
            print_info("Response not direct JSON (may need extraction)")
        
        print_success("LLM client test passed!\n")
        return True
    
    except Exception as e:
        print_error(f"LLM client test failed: {str(e)}\n")
        return False


async def test_strategy_generation():
    """Test full strategy generation"""
    print_section("Test 3: Full Strategy Generation")
    
    try:
        print_info("Initializing Strategy Generator Agent...")
        agent = StrategyGeneratorAgent()
        
        print_info("Generating strategy from example data...")
        result = await agent.generate_strategy(
            sme_profile=EXAMPLE_SME_PROFILE,
            trend_data=EXAMPLE_TREND_DATA,
            relevance_threshold=60.0
        )
        
        if not result.success:
            print_error(f"Generation failed: {result.error}")
            return False
        
        print_success("Strategy generated successfully!")
        
        # Validate structure
        strategy = result.strategy
        print_info(f"Marketing Pillars: {len(strategy.marketing_pillars)}")
        for i, pillar in enumerate(strategy.marketing_pillars, 1):
            print(f"   {i}. {pillar.name}")
        
        print_info(f"Content Categories: {len(strategy.content_categories)}")
        for i, cat in enumerate(strategy.content_categories, 1):
            print(f"   {i}. {cat.category} ({len(cat.examples)} examples)")
        
        print_info(f"Platforms: {list(strategy.platform_strategy.keys())}")
        
        print_info(f"Budget Split:")
        print(f"   Paid Ads: {strategy.budget_split.paid_ads}%")
        print(f"   Content: {strategy.budget_split.content_creation}%")
        print(f"   Influencers: {strategy.budget_split.influencers}%")
        print(f"   Tools: {strategy.budget_split.tools}%")
        
        print_info(f"Style: {strategy.copywriting_style.tone} / {strategy.copywriting_style.language_mix}")
        print_info(f"Organic:Paid Ratio: {strategy.ads_vs_organic.recommended_ratio}")
        
        # Metadata
        print_info(f"Generation Time: {result.metadata.get('generation_time_ms')}ms")
        print_info(f"LLM: {result.metadata.get('llm_provider')}/{result.metadata.get('model')}")
        
        print_success("Strategy structure validation passed!\n")
        return True
    
    except Exception as e:
        print_error(f"Strategy generation test failed: {str(e)}\n")
        import traceback
        traceback.print_exc()
        return False


async def test_validation():
    """Test output validation"""
    print_section("Test 4: Output Validation")
    
    try:
        print_info("Testing valid strategy schema...")
        
        valid_strategy = {
            "marketing_pillars": [
                {"name": "Test Pillar 1", "goal": "Achieve test goal number one"},
                {"name": "Test Pillar 2", "goal": "Achieve test goal number two"}
            ],
            "content_categories": [
                {"category": "Test Category 1", "examples": ["Example 1", "Example 2"]},
                {"category": "Test Category 2", "examples": ["Example 3", "Example 4"]},
                {"category": "Test Category 3", "examples": ["Example 5", "Example 6"]}
            ],
            "platform_strategy": {
                "Instagram": "Test strategy for Instagram platform",
                "Facebook": "Test strategy for Facebook platform"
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
                "reason": "Small budget requires organic content foundation"
            }
        }
        
        strategy = MarketingStrategy(**valid_strategy)
        print_success("Valid strategy accepted")
        
        # Test invalid budget (doesn't sum to 100)
        print_info("Testing invalid budget split...")
        try:
            invalid_strategy = valid_strategy.copy()
            invalid_strategy["budget_split"] = {
                "paid_ads": 30.0,
                "content_creation": 40.0,
                "influencers": 20.0,
                "tools": 20.0  # Sum = 110
            }
            MarketingStrategy(**invalid_strategy)
            print_error("Invalid budget was accepted (should have failed)")
            return False
        except Exception:
            print_success("Invalid budget correctly rejected")
        
        # Test invalid ratio
        print_info("Testing invalid ads:organic ratio...")
        try:
            invalid_strategy = valid_strategy.copy()
            invalid_strategy["ads_vs_organic"]["recommended_ratio"] = "80:30"  # Sum = 110
            MarketingStrategy(**invalid_strategy)
            print_error("Invalid ratio was accepted (should have failed)")
            return False
        except Exception:
            print_success("Invalid ratio correctly rejected")
        
        print_success("All validation tests passed!\n")
        return True
    
    except Exception as e:
        print_error(f"Validation test failed: {str(e)}\n")
        return False


async def main():
    """Run all tests"""
    print("\n" + "=" * 70)
    print("  STRATEGY GENERATOR TEST SUITE")
    print("=" * 70)
    
    results = []
    
    # Run tests
    results.append(await test_business_rules())
    results.append(await test_llm_client())
    results.append(await test_validation())
    results.append(await test_strategy_generation())
    
    # Summary
    print_section("Test Summary")
    passed = sum(results)
    total = len(results)
    
    if passed == total:
        print_success(f"All {total} tests passed! 🎉")
        print("\n✨ Strategy Generator is ready to use!")
        print("   Run: python main.py")
        print("   Or: uvicorn main:app --reload --port 8002\n")
    else:
        print_error(f"{passed}/{total} tests passed")
        print("\nSome tests failed. Please check the errors above.\n")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
