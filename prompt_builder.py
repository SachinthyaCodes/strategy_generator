"""
Prompt Builder for LLM Integration
Constructs structured prompts with SME profile, trends, and constraints
Ensures LLM outputs ONLY valid JSON
"""

from typing import Dict, List
import json
import logging

logger = logging.getLogger(__name__)


class PromptBuilder:
    """
    Builds structured prompts for LLM strategy generation
    Enforces JSON-only output with strict schema adherence
    """
    
    SYSTEM_PROMPT = """You are a senior marketing strategist specializing in Sri Lankan SME digital marketing.

Your ONLY job is to output valid JSON. DO NOT include explanations, markdown, or any text outside the JSON structure.

You will receive:
1. SME Profile (business details, budget, goals, audience)
2. Relevant Trend Signals (pre-filtered by relevance score)
3. Business Constraints (MUST be followed)

Output EXACTLY this JSON structure (no extra fields, no missing fields):

{
  "marketing_pillars": [
    {
      "name": "string (max 100 chars)",
      "goal": "string (10-300 chars, specific and measurable)"
    }
  ],
  "content_categories": [
    {
      "category": "string (max 100 chars)",
      "examples": ["string", "string", "string"]
    }
  ],
  "platform_strategy": {
    "PlatformName": "string (20-500 chars, specific strategy for this platform)"
  },
  "budget_split": {
    "paid_ads": float,
    "content_creation": float,
    "influencers": float,
    "tools": float
  },
  "copywriting_style": {
    "tone": "one of: professional, friendly, casual, aspirational, educational, playful",
    "language_mix": "one of: english_only, sinhala_only, mixed_english_primary, mixed_sinhala_primary, balanced"
  },
  "ads_vs_organic": {
    "recommended_ratio": "string (format: 'XX:YY' where XX+YY=100)",
    "reason": "string (20-300 chars)"
  }
}

CRITICAL RULES:
- Output ONLY valid JSON (no markdown code blocks, no explanations)
- budget_split values MUST sum to exactly 100.0
- ads_vs_organic.recommended_ratio MUST be in format "XX:YY" where XX+YY=100
- Use ONLY the platforms specified in constraints
- Follow ALL business constraints provided
- Be realistic for SME scale and Sri Lankan market context
- Content examples must be concrete and actionable"""

    @staticmethod
    def build_user_prompt(
        sme_profile: Dict,
        filtered_trends: List[Dict],
        constraints: Dict
    ) -> str:
        """
        Build the complete user prompt with all context
        """
        # Format SME Profile section
        profile_section = PromptBuilder._format_sme_profile(sme_profile)
        
        # Format Trends section
        trends_section = PromptBuilder._format_trends(filtered_trends)
        
        # Format Constraints section
        constraints_section = PromptBuilder._format_constraints(constraints)
        
        # Build complete prompt
        prompt = f"""# SME PROFILE
{profile_section}

# RELEVANT MARKET TRENDS
{trends_section}

# BUSINESS CONSTRAINTS (MUST FOLLOW)
{constraints_section}

# YOUR TASK
Generate a marketing strategy JSON that:
1. Uses exactly {constraints.get('pillar_count', 3)} marketing pillars
2. Includes {constraints.get('content_category_count', 5)} content categories
3. Covers these platforms: {', '.join(constraints.get('selected_platforms', []))}
4. Uses this budget split: paid_ads={constraints['budget_split']['paid_ads']}%, content_creation={constraints['budget_split']['content_creation']}%, influencers={constraints['budget_split']['influencers']}%, tools={constraints['budget_split']['tools']}%
5. Applies tone: {constraints.get('tone', 'friendly')}
6. Uses language mix: {constraints.get('language_mix', 'mixed_english_primary')}
7. Follows organic:paid ratio: {constraints.get('ads_vs_organic_ratio', '70:30')}

Consider the trend signals to inform pillar names, content ideas, and platform strategies.
Be specific and actionable - avoid generic advice.

Output JSON only (no markdown, no explanations):"""

        logger.debug(f"Built prompt with {len(filtered_trends)} trends and {len(constraints)} constraints")
        
        return prompt
    
    @staticmethod
    def _format_sme_profile(profile: Dict) -> str:
        """Format SME profile for prompt"""
        lines = []
        
        # Business basics
        lines.append(f"Business: {profile.get('business_name', 'N/A')}")
        lines.append(f"Industry: {profile.get('industry', 'N/A')}")
        lines.append(f"Size: {profile.get('business_size', 'N/A')}")
        lines.append(f"Stage: {profile.get('business_stage', 'N/A')}")
        lines.append(f"Location: {profile.get('location', 'N/A')}")
        
        # Budget
        budget = profile.get('monthly_budget', 0)
        lines.append(f"Monthly Budget: LKR {budget:,.0f}")
        
        # Goals
        goals = profile.get('goals', [])
        if goals:
            lines.append(f"Primary Goals: {', '.join(goals[:3])}")
        
        # Target audience
        audience = profile.get('target_audience', {})
        if audience:
            lines.append(f"Target Age: {audience.get('age_range', 'N/A')}")
            interests = audience.get('interests', [])
            if interests:
                lines.append(f"Interests: {', '.join(interests[:5])}")
        
        # Current challenges
        challenges = profile.get('challenges', [])
        if challenges:
            lines.append(f"Challenges: {', '.join(challenges[:3])}")
        
        # Unique selling proposition
        usp = profile.get('unique_selling_proposition', '')
        if usp:
            lines.append(f"USP: {usp[:200]}")
        
        return '\n'.join(lines)
    
    @staticmethod
    def _format_trends(trends: List[Dict]) -> str:
        """Format trend signals for prompt"""
        if not trends:
            return "No high-relevance trends available."
        
        lines = []
        for i, trend in enumerate(trends[:10], 1):  # Max 10 trends
            title = trend.get('title', 'N/A')
            category = trend.get('category', 'general')
            score = trend.get('relevance_score', 0)
            summary = trend.get('summary', '')
            
            lines.append(f"{i}. [{category.upper()}] {title} (Relevance: {score}%)")
            if summary and len(summary) > 20:
                lines.append(f"   {summary[:150]}...")
        
        return '\n'.join(lines)
    
    @staticmethod
    def _format_constraints(constraints: Dict) -> str:
        """Format business constraints for prompt"""
        lines = []
        
        lines.append(f"Budget Tier: {constraints.get('budget_tier', 'N/A')}")
        lines.append(f"Required Platforms: {', '.join(constraints.get('selected_platforms', []))}")
        lines.append(f"Number of Pillars: {constraints.get('pillar_count', 3)}")
        lines.append(f"Number of Content Categories: {constraints.get('content_category_count', 5)}")
        lines.append(f"Tone: {constraints.get('tone', 'friendly')}")
        lines.append(f"Language Mix: {constraints.get('language_mix', 'mixed_english_primary')}")
        lines.append(f"Organic:Paid Ratio: {constraints.get('ads_vs_organic_ratio', '70:30')}")
        
        # Budget split
        budget_split = constraints.get('budget_split', {})
        lines.append(f"Budget Allocation: Paid Ads {budget_split.get('paid_ads', 0)}%, Content {budget_split.get('content_creation', 0)}%, Influencers {budget_split.get('influencers', 0)}%, Tools {budget_split.get('tools', 0)}%")
        
        # Market rules
        market_rules = constraints.get('market_rules', {})
        if market_rules.get('mobile_first'):
            lines.append("IMPORTANT: Mobile-first approach (high mobile usage in Sri Lanka)")
        if market_rules.get('whatsapp_important'):
            lines.append("IMPORTANT: Consider WhatsApp for customer communication")
        if market_rules.get('festival_marketing'):
            lines.append("IMPORTANT: Leverage Sri Lankan festivals and cultural events")
        
        return '\n'.join(lines)
    
    @staticmethod
    def build_retry_prompt(original_output: str, validation_error: str) -> str:
        """
        Build a retry prompt when LLM output fails validation
        """
        return f"""Your previous output failed validation:

ERROR: {validation_error}

PREVIOUS OUTPUT:
{original_output[:500]}...

Please output ONLY valid JSON following the exact schema specified.
Ensure:
1. budget_split values sum to exactly 100.0
2. ads_vs_organic.recommended_ratio is in format "XX:YY" where XX+YY=100
3. All required fields are present
4. No extra fields outside the schema

Output corrected JSON only:"""
    
    @staticmethod
    def extract_json_from_response(response: str) -> Dict:
        """
        Extract JSON from LLM response
        Handles cases where LLM includes markdown or explanations
        """
        # Try direct JSON parse first
        try:
            return json.loads(response.strip())
        except json.JSONDecodeError:
            pass
        
        # Try to extract from markdown code block
        if "```json" in response:
            try:
                start = response.find("```json") + 7
                end = response.find("```", start)
                json_str = response[start:end].strip()
                return json.loads(json_str)
            except (json.JSONDecodeError, ValueError):
                pass
        
        # Try to find JSON object boundaries
        try:
            start = response.find("{")
            end = response.rfind("}") + 1
            if start >= 0 and end > start:
                json_str = response[start:end]
                return json.loads(json_str)
        except (json.JSONDecodeError, ValueError):
            pass
        
        raise ValueError("Could not extract valid JSON from LLM response")
    
    @staticmethod
    def validate_and_fix_budget_split(strategy_dict: Dict) -> Dict:
        """
        Validate and fix budget split to ensure it sums to 100
        """
        budget_split = strategy_dict.get('budget_split', {})
        
        total = sum([
            budget_split.get('paid_ads', 0),
            budget_split.get('content_creation', 0),
            budget_split.get('influencers', 0),
            budget_split.get('tools', 0)
        ])
        
        # If close to 100, normalize
        if 99.9 <= total <= 100.1:
            factor = 100.0 / total
            budget_split['paid_ads'] = round(budget_split.get('paid_ads', 0) * factor, 2)
            budget_split['content_creation'] = round(budget_split.get('content_creation', 0) * factor, 2)
            budget_split['influencers'] = round(budget_split.get('influencers', 0) * factor, 2)
            # Tools gets the remainder to ensure exact 100
            budget_split['tools'] = round(
                100.0 - budget_split['paid_ads'] - budget_split['content_creation'] - budget_split['influencers'],
                2
            )
            
            strategy_dict['budget_split'] = budget_split
            logger.info(f"Normalized budget split from {total} to 100.0")
        
        return strategy_dict
