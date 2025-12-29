"""
Business Rules Engine
Deterministic logic applied BEFORE LLM call
Handles constraints, budgets, SME size rules, and Sri Lankan market specifics
"""

from typing import Dict, List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class BusinessRulesEngine:
    """
    Applies deterministic business logic based on SME profile
    No LLM calls - pure rule-based decisions
    """
    
    # Sri Lankan Rupee thresholds
    BUDGET_MICRO = 50000      # < 50k LKR/month
    BUDGET_SMALL = 200000     # 50k - 200k LKR/month
    BUDGET_MEDIUM = 500000    # 200k - 500k LKR/month
    BUDGET_LARGE = 500000     # > 500k LKR/month
    
    # Platform recommendations by business size
    PLATFORM_PRIORITIES = {
        "micro": ["Facebook", "Instagram", "WhatsApp"],
        "small": ["Facebook", "Instagram", "Google My Business"],
        "medium": ["Instagram", "Facebook", "LinkedIn", "Google Ads"],
        "large": ["Instagram", "Facebook", "LinkedIn", "YouTube", "Google Ads"]
    }
    
    # Industry-specific platform weights
    INDUSTRY_PLATFORM_WEIGHTS = {
        "Food & Beverage": {"Instagram": 40, "Facebook": 35, "TikTok": 15, "Google My Business": 10},
        "Retail": {"Instagram": 35, "Facebook": 30, "TikTok": 20, "WhatsApp": 15},
        "Technology": {"LinkedIn": 35, "Twitter": 25, "Facebook": 20, "YouTube": 20},
        "Healthcare": {"Facebook": 40, "Google My Business": 30, "Instagram": 20, "LinkedIn": 10},
        "Education": {"Facebook": 35, "Instagram": 25, "YouTube": 25, "LinkedIn": 15},
        "Hospitality": {"Instagram": 40, "Facebook": 30, "Google My Business": 20, "TripAdvisor": 10},
        "Services": {"Facebook": 35, "LinkedIn": 25, "Google My Business": 25, "Instagram": 15},
    }
    
    @staticmethod
    def classify_budget(monthly_budget: float) -> str:
        """Classify budget into tiers"""
        if monthly_budget < BusinessRulesEngine.BUDGET_MICRO:
            return "micro"
        elif monthly_budget < BusinessRulesEngine.BUDGET_SMALL:
            return "small"
        elif monthly_budget < BusinessRulesEngine.BUDGET_MEDIUM:
            return "medium"
        else:
            return "large"
    
    @staticmethod
    def calculate_budget_split(
        monthly_budget: float,
        business_size: str,
        platform_preferences: List[str]
    ) -> Dict[str, float]:
        """
        Calculate budget allocation based on size and budget
        Returns percentages that sum to 100
        """
        budget_tier = BusinessRulesEngine.classify_budget(monthly_budget)
        
        # Base allocations by budget tier
        if budget_tier == "micro":
            # Minimal budget - focus on organic content
            return {
                "paid_ads": 10.0,
                "content_creation": 60.0,
                "influencers": 5.0,
                "tools": 25.0
            }
        elif budget_tier == "small":
            # Small budget - balanced approach
            return {
                "paid_ads": 25.0,
                "content_creation": 45.0,
                "influencers": 15.0,
                "tools": 15.0
            }
        elif budget_tier == "medium":
            # Medium budget - more paid ads
            return {
                "paid_ads": 35.0,
                "content_creation": 35.0,
                "influencers": 20.0,
                "tools": 10.0
            }
        else:
            # Large budget - aggressive paid strategy
            return {
                "paid_ads": 45.0,
                "content_creation": 25.0,
                "influencers": 20.0,
                "tools": 10.0
            }
    
    @staticmethod
    def determine_ads_vs_organic_ratio(monthly_budget: float, business_size: str) -> Tuple[str, str]:
        """
        Determine organic:paid content ratio
        Returns (ratio_string, reason)
        """
        budget_tier = BusinessRulesEngine.classify_budget(monthly_budget)
        
        if budget_tier == "micro":
            return (
                "90:10",
                "Very limited budget requires heavy organic content with minimal paid boosts"
            )
        elif budget_tier == "small":
            return (
                "70:30",
                "Small budget balanced between organic growth and targeted paid campaigns"
            )
        elif budget_tier == "medium":
            return (
                "60:40",
                "Medium budget allows consistent paid advertising while maintaining organic presence"
            )
        else:
            return (
                "50:50",
                "Larger budget enables balanced paid and organic strategy for maximum reach"
            )
    
    @staticmethod
    def determine_language_mix(location: str, target_audience: Dict) -> str:
        """
        Determine language mix based on location and audience
        Sri Lankan market considerations
        """
        location_lower = location.lower()
        
        # Colombo and major cities - more English
        if any(city in location_lower for city in ["colombo", "kandy", "galle", "negombo"]):
            # Check audience age - younger audiences prefer English
            age_range = target_audience.get("age_range", "")
            if "18-25" in age_range or "25-35" in age_range or "25-40" in age_range:
                return "mixed_english_primary"
            else:
                return "balanced"
        
        # Rural or regional areas - more Sinhala
        else:
            return "mixed_sinhala_primary"
    
    @staticmethod
    def determine_tone(industry: str, target_audience: Dict, business_stage: str) -> str:
        """
        Determine copywriting tone based on industry and audience
        """
        # Industry-based baseline
        industry_tones = {
            "Food & Beverage": "friendly",
            "Retail": "casual",
            "Technology": "professional",
            "Healthcare": "professional",
            "Education": "educational",
            "Hospitality": "friendly",
            "Services": "professional",
            "Entertainment": "playful",
        }
        
        base_tone = industry_tones.get(industry, "friendly")
        
        # Age-based adjustment
        age_range = target_audience.get("age_range", "")
        if "18-25" in age_range or "18-30" in age_range:
            # Younger audience - more casual/playful
            if base_tone == "professional":
                return "friendly"
            elif base_tone == "friendly":
                return "casual"
        
        # Business stage adjustment
        if business_stage == "new" or business_stage == "startup":
            # New businesses need to establish credibility
            if base_tone in ["casual", "playful"]:
                return "friendly"
        
        return base_tone
    
    @staticmethod
    def select_platforms(
        platform_preferences: List[str],
        industry: str,
        business_size: str,
        monthly_budget: float
    ) -> List[str]:
        """
        Select optimal platforms based on preferences, industry, and budget
        """
        budget_tier = BusinessRulesEngine.classify_budget(monthly_budget)
        
        # Get platform priorities for this business size
        size_platforms = BusinessRulesEngine.PLATFORM_PRIORITIES.get(business_size, [])
        
        # Get industry weights
        industry_weights = BusinessRulesEngine.INDUSTRY_PLATFORM_WEIGHTS.get(
            industry, 
            {"Facebook": 35, "Instagram": 35, "LinkedIn": 15, "Google My Business": 15}
        )
        
        # Prioritize user preferences
        selected = []
        for pref in platform_preferences:
            if pref in industry_weights:
                selected.append(pref)
        
        # Add industry-recommended platforms not in preferences
        for platform, weight in sorted(industry_weights.items(), key=lambda x: x[1], reverse=True):
            if platform not in selected and len(selected) < 4:
                selected.append(platform)
        
        # Budget constraints - limit platforms for small budgets
        if budget_tier == "micro":
            selected = selected[:2]  # Max 2 platforms
        elif budget_tier == "small":
            selected = selected[:3]  # Max 3 platforms
        else:
            selected = selected[:4]  # Max 4 platforms
        
        return selected if selected else ["Facebook", "Instagram"]
    
    @staticmethod
    def filter_relevant_trends(
        trend_data: Dict,
        relevance_threshold: float = 60.0,
        max_trends: int = 10
    ) -> List[Dict]:
        """
        Filter and sort trends by relevance score
        Only keep high-relevance signals
        """
        signals = trend_data.get("signals", [])
        
        # Filter by threshold
        relevant = [
            signal for signal in signals 
            if signal.get("relevance_score", 0) >= relevance_threshold
        ]
        
        # Sort by score (descending)
        relevant.sort(key=lambda x: x.get("relevance_score", 0), reverse=True)
        
        # Limit count
        return relevant[:max_trends]
    
    @staticmethod
    def derive_pillar_count(business_size: str, goals: List[str]) -> int:
        """
        Determine optimal number of marketing pillars
        """
        # Base on business size
        size_pillars = {
            "micro": 2,
            "small": 2,
            "medium": 3,
            "large": 4
        }
        
        base_count = size_pillars.get(business_size, 2)
        
        # Adjust based on number of goals
        goal_count = len(goals) if goals else 1
        
        if goal_count >= 4:
            return min(base_count + 1, 4)
        elif goal_count <= 1:
            return max(base_count - 1, 2)
        
        return base_count
    
    @staticmethod
    def determine_content_category_count(business_size: str, platforms: List[str]) -> int:
        """
        Determine how many content categories to recommend
        """
        platform_count = len(platforms)
        
        if business_size in ["micro", "small"]:
            return min(3 + platform_count, 6)
        elif business_size == "medium":
            return min(4 + platform_count, 7)
        else:
            return min(5 + platform_count, 8)
    
    @staticmethod
    def apply_sri_lankan_market_rules(sme_profile: Dict) -> Dict[str, any]:
        """
        Apply Sri Lanka-specific market considerations
        Returns additional constraints/recommendations
        """
        rules = {
            "prefer_local_influencers": True,
            "consider_multilingual": True,
            "mobile_first": True,  # Sri Lanka has high mobile usage
            "whatsapp_important": True,  # Very popular in SL
            "cash_on_delivery": sme_profile.get("industry") in ["Retail", "Food & Beverage"],
            "festival_marketing": True,  # Important in SL culture
        }
        
        # Location-specific rules
        location = sme_profile.get("location", "").lower()
        
        if "colombo" in location:
            rules["competition_level"] = "high"
            rules["digital_literacy"] = "high"
        else:
            rules["competition_level"] = "medium"
            rules["digital_literacy"] = "medium"
        
        return rules
    
    @staticmethod
    def generate_constraints(sme_profile: Dict) -> Dict[str, any]:
        """
        Generate complete constraint set for strategy generation
        This is passed to the LLM as hard constraints
        """
        monthly_budget = sme_profile.get("monthly_budget", 0)
        business_size = sme_profile.get("business_size", "small")
        industry = sme_profile.get("industry", "Services")
        location = sme_profile.get("location", "Colombo")
        goals = sme_profile.get("goals", [])
        target_audience = sme_profile.get("target_audience", {})
        platform_preferences = sme_profile.get("platform_preferences", [])
        business_stage = sme_profile.get("business_stage", "growing")
        
        budget_tier = BusinessRulesEngine.classify_budget(monthly_budget)
        budget_split = BusinessRulesEngine.calculate_budget_split(
            monthly_budget, business_size, platform_preferences
        )
        ads_ratio, ads_reason = BusinessRulesEngine.determine_ads_vs_organic_ratio(
            monthly_budget, business_size
        )
        language_mix = BusinessRulesEngine.determine_language_mix(location, target_audience)
        tone = BusinessRulesEngine.determine_tone(industry, target_audience, business_stage)
        selected_platforms = BusinessRulesEngine.select_platforms(
            platform_preferences, industry, business_size, monthly_budget
        )
        pillar_count = BusinessRulesEngine.derive_pillar_count(business_size, goals)
        content_count = BusinessRulesEngine.determine_content_category_count(
            business_size, selected_platforms
        )
        market_rules = BusinessRulesEngine.apply_sri_lankan_market_rules(sme_profile)
        
        constraints = {
            "budget_tier": budget_tier,
            "budget_split": budget_split,
            "ads_vs_organic_ratio": ads_ratio,
            "ads_vs_organic_reason": ads_reason,
            "language_mix": language_mix,
            "tone": tone,
            "selected_platforms": selected_platforms,
            "pillar_count": pillar_count,
            "content_category_count": content_count,
            "market_rules": market_rules,
            "max_pillars": 4,
            "min_pillars": 2,
            "max_content_categories": 8,
            "min_content_categories": 3
        }
        
        logger.info(f"Generated constraints: budget_tier={budget_tier}, platforms={selected_platforms}")
        
        return constraints
