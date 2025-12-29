"""
Output Schema Definitions
Pydantic models for Strategy Generator output validation
Ensures strict JSON structure compliance
"""

from pydantic import BaseModel, Field, field_validator, model_validator
from pydantic import ConfigDict as PydanticConfigDict
from typing import List, Dict, Optional
from enum import Enum


class Tone(str, Enum):
    """Copywriting tone options"""
    PROFESSIONAL = "professional"
    FRIENDLY = "friendly"
    CASUAL = "casual"
    ASPIRATIONAL = "aspirational"
    EDUCATIONAL = "educational"
    PLAYFUL = "playful"


class LanguageMix(str, Enum):
    """Language distribution options"""
    ENGLISH_ONLY = "english_only"
    SINHALA_ONLY = "sinhala_only"
    MIXED_ENGLISH_PRIMARY = "mixed_english_primary"
    MIXED_SINHALA_PRIMARY = "mixed_sinhala_primary"
    BALANCED = "balanced"


class MarketingPillar(BaseModel):
    """Single marketing pillar"""
    model_config = PydanticConfigDict(json_schema_extra={
        "example": {
            "name": "Local Community Engagement",
            "goal": "Increase foot traffic by 30% through neighborhood partnerships"
        }
    })
    
    name: str = Field(..., min_length=3, max_length=100, description="Pillar name")
    goal: str = Field(..., min_length=10, max_length=300, description="Specific measurable goal")


class ContentCategory(BaseModel):
    """Content category with examples"""
    model_config = PydanticConfigDict(json_schema_extra={
        "example": {
            "category": "Behind-the-Scenes",
            "examples": [
                "Coffee roasting process video",
                "Meet the barista series",
                "Sourcing story from local farms"
            ]
        }
    })
    
    category: str = Field(..., min_length=3, max_length=100)
    examples: List[str] = Field(..., min_items=2, max_items=5, description="2-5 concrete examples")
    
    @field_validator('examples')
    @classmethod
    def validate_example_length(cls, v):
        for item in v:
            if len(item) < 10 or len(item) > 200:
                raise ValueError('Example must be between 10 and 200 characters')
        return v


class BudgetSplit(BaseModel):
    """Budget allocation percentages (must sum to 100)"""
    model_config = PydanticConfigDict(json_schema_extra={
        "example": {
            "paid_ads": 30.0,
            "content_creation": 40.0,
            "influencers": 20.0,
            "tools": 10.0
        }
    })
    
    paid_ads: float = Field(..., ge=0, le=100, description="Paid advertising percentage")
    content_creation: float = Field(..., ge=0, le=100, description="Content production percentage")
    influencers: float = Field(..., ge=0, le=100, description="Influencer collaboration percentage")
    tools: float = Field(..., ge=0, le=100, description="Tools and software percentage")
    
    @model_validator(mode='after')
    def validate_sum(self):
        """Ensure budget splits sum to exactly 100"""
        total = self.paid_ads + self.content_creation + self.influencers + self.tools
        
        # Allow small floating point error (0.01%)
        if abs(total - 100) > 0.01:
            raise ValueError(f'Budget split must sum to 100, got {total}')
        
        return self


class CopywritingStyle(BaseModel):
    """Tone and language guidance"""
    model_config = PydanticConfigDict(json_schema_extra={
        "example": {
            "tone": "friendly",
            "language_mix": "mixed_english_primary"
        }
    })
    
    tone: Tone = Field(..., description="Overall communication tone")
    language_mix: LanguageMix = Field(..., description="Language distribution strategy")


class AdsVsOrganic(BaseModel):
    """Paid vs organic content strategy"""
    model_config = PydanticConfigDict(json_schema_extra={
        "example": {
            "recommended_ratio": "70:30",
            "reason": "Small budget requires organic focus with targeted paid boosts"
        }
    })
    
    recommended_ratio: str = Field(
        ..., 
        pattern=r'^\d+:\d+$',
        description="Format: 'organic:paid' e.g., '70:30'"
    )
    reason: str = Field(..., min_length=20, max_length=300, description="Justification")
    
    @field_validator('recommended_ratio')
    @classmethod
    def validate_ratio_format(cls, v):
        """Ensure ratio makes sense"""
        try:
            organic, paid = map(int, v.split(':'))
            if organic + paid != 100:
                raise ValueError('Ratio must sum to 100')
            if organic < 0 or paid < 0:
                raise ValueError('Ratio values cannot be negative')
            return v
        except ValueError as e:
            if 'invalid literal' in str(e):
                raise ValueError('Ratio must be in format "organic:paid" summing to 100')
            raise


class MarketingStrategy(BaseModel):
    """
    Complete Marketing Strategy Output Schema
    This is the ONLY acceptable output format
    """
    model_config = PydanticConfigDict(json_schema_extra={
        "example": {
            "marketing_pillars": [
                {
                    "name": "Community Building",
                    "goal": "Create loyal customer base through engagement"
                },
                {
                    "name": "Visual Storytelling",
                    "goal": "Showcase product quality through compelling imagery"
                }
            ],
            "content_categories": [
                {
                    "category": "Product Highlights",
                    "examples": ["Signature drink features", "New menu announcements"]
                },
                {
                    "category": "Customer Stories",
                    "examples": ["Customer testimonials", "Community spotlight"]
                }
            ],
            "platform_strategy": {
                "Instagram": "Visual-first content with Stories for daily engagement",
                "Facebook": "Community building through events and local partnerships"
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
                "recommended_ratio": "75:25",
                "reason": "Limited budget requires organic growth foundation"
            }
        }
    })
    
    marketing_pillars: List[MarketingPillar] = Field(
        ..., 
        min_length=2, 
        max_length=4,
        description="2-4 strategic pillars"
    )
    
    content_categories: List[ContentCategory] = Field(
        ...,
        min_length=3,
        max_length=8,
        description="3-8 content categories with examples"
    )
    
    platform_strategy: Dict[str, str] = Field(
        ...,
        description="Platform-specific strategies (key=platform, value=strategy)"
    )
    
    budget_split: BudgetSplit = Field(..., description="Budget allocation")
    
    copywriting_style: CopywritingStyle = Field(..., description="Tone and language")
    
    ads_vs_organic: AdsVsOrganic = Field(..., description="Content mix strategy")
    
    @field_validator('platform_strategy')
    @classmethod
    def validate_platform_strategies(cls, v):
        """Ensure platform strategies are meaningful"""
        if not v:
            raise ValueError('At least one platform strategy required')
        
        for platform, strategy in v.items():
            if len(strategy) < 20 or len(strategy) > 500:
                raise ValueError(f'Platform strategy for {platform} must be 20-500 characters')
        
        return v


class StrategyGenerationRequest(BaseModel):
    """Input schema for strategy generation"""
    model_config = PydanticConfigDict(json_schema_extra={
        "example": {
            "sme_profile": {
                "industry": "Food & Beverage",
                "business_size": "small",
                "location": "Colombo",
                "monthly_budget": 150000
            },
            "trend_data": {
                "signals": [
                    {
                        "title": "Eco-friendly cafes trending",
                        "relevance_score": 82
                    }
                ]
            }
        }
    })
    
    sme_profile: Dict = Field(..., description="Structured SME profile")
    trend_data: Dict = Field(..., description="Relevance-scored trend signals")


class StrategyGenerationResponse(BaseModel):
    """Response wrapper for strategy generation"""
    model_config = PydanticConfigDict(json_schema_extra={
        "example": {
            "success": True,
            "strategy": {"marketing_pillars": []},
            "error": None,
            "metadata": {
                "generation_time_ms": 1250,
                "llm_provider": "openai",
                "model": "gpt-4"
            }
        }
    })
    
    success: bool
    strategy: Optional[MarketingStrategy] = None
    error: Optional[str] = None
    metadata: Dict = Field(default_factory=dict, description="Generation metadata")
