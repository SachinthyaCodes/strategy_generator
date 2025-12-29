# Strategy Generator Service

AI-powered marketing strategy generation for SMEs. This service is **STEP 4** of the Marketing Strategy Recommender multi-agent architecture.

## Overview

The Strategy Generator takes SME profiles and relevant trend data to produce **strictly structured** marketing strategies in JSON format. It applies deterministic business rules before using an LLM for intelligent synthesis.

### Key Features

- ✅ **Deterministic Business Rules** - Budget constraints, SME size rules, Sri Lankan market considerations
- ✅ **LLM Integration** - Supports OpenAI, Anthropic, or mock (testing)
- ✅ **Strict JSON Output** - Validated with Pydantic schemas
- ✅ **Retry Logic** - Automatic retry with validation feedback
- ✅ **FastAPI Service** - RESTful API on port 8002
- ✅ **Multiple Integration Modes** - Direct input or fetch from backend/trend agent

## Architecture

```
Input (SME Profile + Trends)
    ↓
Business Rules Engine (Deterministic)
    ├── Budget classification
    ├── Platform selection
    ├── Tone determination
    ├── Language mix
    └── Constraint generation
    ↓
Prompt Builder
    ├── Structured prompt with context
    ├── Constraints injection
    └── JSON schema enforcement
    ↓
LLM Client (Low Temperature)
    ├── OpenAI GPT-4
    ├── Anthropic Claude
    └── Mock (testing)
    ↓
Validation & Retry
    ├── Pydantic schema validation
    ├── Budget sum = 100 check
    └── Auto-retry on failure
    ↓
Output (MarketingStrategy JSON)
```

## Installation

### 1. Create Virtual Environment

```powershell
cd strategy_generator
python -m venv venv
.\venv\Scripts\activate
```

### 2. Install Dependencies

```powershell
pip install -r requirements.txt
```

### 3. Configure Environment

```powershell
# Copy example env file
cp .env.example .env

# Edit .env and add your API key
notepad .env
```

Required configuration:
- `OPENAI_API_KEY` (if using OpenAI)
- `ANTHROPIC_API_KEY` (if using Anthropic)
- Or leave empty to use mock client for testing

## Running the Service

### Start the FastAPI Server

```powershell
python main.py
# Or
uvicorn main:app --reload --host 0.0.0.0 --port 8002
```

The service will be available at:
- API: `http://localhost:8002`
- Docs: `http://localhost:8002/docs`
- ReDoc: `http://localhost:8002/redoc`

## API Endpoints

### 1. Generate Strategy (Direct)

**POST** `/strategy/generate`

Generate strategy from SME profile and trend data directly.

```json
{
  "sme_profile": {
    "industry": "Food & Beverage",
    "business_size": "small",
    "location": "Colombo",
    "monthly_budget": 150000,
    "goals": ["increase foot traffic", "brand awareness"],
    "target_audience": {
      "age_range": "25-40",
      "interests": ["coffee", "social meetups"]
    },
    "platform_preferences": ["Instagram", "Facebook"],
    "challenges": ["low weekday sales"]
  },
  "trend_data": {
    "signals": [
      {
        "title": "Eco-friendly cafes trending",
        "category": "industry_trend",
        "relevance_score": 82
      }
    ]
  }
}
```

### 2. Generate from Submission ID

**POST** `/strategy/from-submission`

Fetch data from backend and trend agent, then generate strategy.

```json
{
  "submission_id": "uuid-from-backend",
  "relevance_threshold": 60.0,
  "backend_url": "http://localhost:8000",
  "trend_agent_url": "http://localhost:8001"
}
```

### 3. Test with Example Data

**POST** `/test`

Quick test with pre-populated example data.

```bash
curl -X POST http://localhost:8002/test
```

### 4. Health Check

**GET** `/health`

```json
{
  "status": "healthy",
  "llm_provider": "openai",
  "llm_model": "gpt-4-turbo-preview",
  "version": "1.0.0"
}
```

## Output Schema

The service outputs a **strict JSON structure**:

```json
{
  "success": true,
  "strategy": {
    "marketing_pillars": [
      {
        "name": "Local Community Engagement",
        "goal": "Increase foot traffic by 30% through neighborhood partnerships"
      }
    ],
    "content_categories": [
      {
        "category": "Behind-the-Scenes",
        "examples": [
          "Coffee roasting process video",
          "Meet the barista series",
          "Sourcing story from local farms"
        ]
      }
    ],
    "platform_strategy": {
      "Instagram": "Focus on visual storytelling with Reels...",
      "Facebook": "Community building through events..."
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
      "reason": "Small budget requires organic focus..."
    }
  },
  "error": null,
  "metadata": {
    "generation_time_ms": 1250,
    "llm_provider": "openai",
    "model": "gpt-4-turbo-preview"
  }
}
```

## Business Rules

The system applies deterministic rules **before** LLM call:

### Budget Classification
- **Micro**: < 50k LKR/month → 90:10 organic:paid
- **Small**: 50k-200k LKR → 70:30 ratio
- **Medium**: 200k-500k LKR → 60:40 ratio
- **Large**: > 500k LKR → 50:50 ratio

### Platform Selection
- Based on: Business size, industry, budget, preferences
- Micro: Max 2 platforms
- Small: Max 3 platforms
- Medium+: Max 4 platforms

### Sri Lankan Market Rules
- Mobile-first approach (high mobile usage)
- WhatsApp important for customer communication
- Festival marketing opportunities
- Multilingual content considerations
- Location-based language mix (Colombo vs rural)

### Tone Determination
- Industry baseline (Food & Beverage → friendly)
- Age adjustment (younger → more casual)
- Business stage (new → more professional)

## Integration with Existing System

### Option 1: Direct Integration (Recommended)

Call from backend after form submission:

```python
# In backend routes.py
import aiohttp

async def submit_form_and_generate_strategy(form_data):
    # Save to database
    submission = await db_service.create_submission(form_data)
    
    # Call strategy generator
    async with aiohttp.ClientSession() as session:
        async with session.post(
            "http://localhost:8002/strategy/from-submission",
            json={
                "submission_id": submission.id,
                "backend_url": "http://localhost:8000",
                "trend_agent_url": "http://localhost:8001"
            }
        ) as resp:
            strategy = await resp.json()
    
    return {"submission": submission, "strategy": strategy}
```

### Option 2: Frontend Direct Call

Call from Next.js after form submission:

```typescript
// In formDataProcessor.ts
const strategyResponse = await fetch('http://localhost:8002/strategy/generate', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    sme_profile: processedData,
    trend_data: await fetchTrends()
  })
});

const strategy = await strategyResponse.json();
```

## Testing

### Test with Mock LLM (No API Key Required)

```powershell
# Don't set OPENAI_API_KEY or ANTHROPIC_API_KEY
python main.py
```

The service will automatically use `MockLLMClient` which returns valid test data.

### Test Endpoints

```bash
# Health check
curl http://localhost:8002/health

# Test with example data
curl -X POST http://localhost:8002/test

# LLM info
curl http://localhost:8002/llm-info
```

### Run Python Tests

```powershell
# Test individual components
python strategy_agent.py      # Runs example generation
python llm_client.py           # Tests LLM client
```

## File Structure

```
strategy_generator/
├── main.py                  # FastAPI application
├── strategy_agent.py        # Main orchestrator
├── business_rules.py        # Deterministic logic
├── prompt_builder.py        # LLM prompt construction
├── llm_client.py            # LLM provider clients
├── output_schema.py         # Pydantic models
├── requirements.txt         # Dependencies
├── .env.example            # Configuration template
├── .gitignore              # Git ignore rules
└── README.md               # This file
```

## Troubleshooting

### "Strategy agent not initialized"
- Check logs for LLM client initialization errors
- Verify API key is set correctly in `.env`
- Ensure virtual environment is activated

### "Budget split must sum to 100"
- The system auto-normalizes values close to 100
- If error persists, check LLM temperature (should be low)

### "Could not extract valid JSON from LLM response"
- Using mock client? Should work fine
- Using real LLM? Increase `MAX_LLM_RETRIES` in config
- Check LLM model supports JSON mode (GPT-4, Claude 3+)

### Service won't start on port 8002
- Check if port is in use: `netstat -ano | findstr :8002`
- Change port in `main.py` or use: `uvicorn main:app --port 8003`

## Performance

- **Typical generation time**: 1-3 seconds (with real LLM)
- **Mock client**: < 1 second
- **Concurrent requests**: Supports multiple simultaneous generations
- **Retry overhead**: +1-2 seconds per retry attempt

## Production Considerations

1. **Rate Limiting**: Add rate limiting for LLM API calls
2. **Caching**: Cache strategies for identical inputs
3. **Monitoring**: Log generation times and failure rates
4. **Error Handling**: Implement fallback strategies
5. **API Keys**: Use secrets manager (not .env files)
6. **CORS**: Restrict origins in production

## Next Steps

1. ✅ Service is ready to use
2. Integrate with backend form submission flow
3. Add frontend UI to display generated strategies
4. Implement strategy storage in database
5. Add user feedback loop for strategy refinement
6. Build A/B testing for different prompt variations

## Support

For issues or questions, check:
- FastAPI docs: http://localhost:8002/docs
- Logs in console output
- Project documentation in main README

---

**Version**: 1.0.0  
**Port**: 8002  
**Dependencies**: FastAPI, Pydantic, OpenAI/Anthropic (optional)
