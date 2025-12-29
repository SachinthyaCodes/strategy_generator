# Strategy Generator Integration Guide

This guide shows how to integrate the Strategy Generator service (port 8002) with your existing Marketing Strategy Recommender system.

## System Architecture After Integration

```
┌─────────────────┐         ┌─────────────────┐         ┌─────────────────┐
│   Frontend      │         │    Backend      │         │  Trend Agent    │
│   Next.js       │────────▶│    FastAPI      │────────▶│   FastAPI       │
│   Port 3000     │         │   Port 8000     │         │   Port 8001     │
└─────────────────┘         └─────────────────┘         └─────────────────┘
                                     │                            │
                                     │                            │
                                     ▼                            ▼
                            ┌─────────────────────────────────────┐
                            │   Strategy Generator Service        │
                            │   FastAPI - Port 8002               │
                            │   • Business Rules Engine           │
                            │   • LLM Integration                 │
                            │   • Validation & Retry              │
                            └─────────────────────────────────────┘
```

## Integration Patterns

### Pattern 1: Backend-Triggered Generation (Recommended)

**When**: After form submission, backend calls Strategy Generator

**Flow**:
1. User submits form → Frontend
2. Frontend sends to Backend (port 8000)
3. Backend saves to Supabase
4. Backend calls Strategy Generator (port 8002) with submission ID
5. Strategy Generator fetches data from Backend + Trend Agent
6. Returns strategy to Backend
7. Backend returns submission + strategy to Frontend

**Implementation**:

```python
# marketing-strategy-recommender-be/app/api/routes.py

import aiohttp
from typing import Optional, Dict

@router.post("/forms/submit-with-strategy", response_model=dict)
async def submit_form_with_strategy(
    form_data: MarketingFormData,
    request: Request,
    generate_strategy: bool = True,
    db_service: DatabaseService = Depends(get_db_service)
):
    """Submit form and optionally generate strategy"""
    try:
        # Step 1: Save submission to database
        metadata = {
            "user_agent": request.headers.get("user-agent"),
            "ip_address": request.client.host if request.client else None,
            "submission_source": "web_form"
        }
        
        submission = await db_service.create_submission(form_data, metadata)
        logger.info(f"Form submitted: {submission.id}")
        
        # Step 2: Generate strategy if requested
        strategy = None
        if generate_strategy:
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.post(
                        "http://localhost:8002/strategy/from-submission",
                        json={
                            "submission_id": submission.id,
                            "relevance_threshold": 60.0,
                            "backend_url": "http://localhost:8000",
                            "trend_agent_url": "http://localhost:8001"
                        },
                        timeout=aiohttp.ClientTimeout(total=30)
                    ) as resp:
                        if resp.status == 200:
                            strategy = await resp.json()
                            logger.info("Strategy generated successfully")
                        else:
                            logger.warning(f"Strategy generation failed: {resp.status}")
            
            except Exception as e:
                logger.error(f"Strategy generation error: {str(e)}")
                # Continue without strategy - don't fail the submission
        
        return {
            "submission": {
                "id": submission.id,
                "status": submission.status,
                "created_at": submission.created_at.isoformat()
            },
            "strategy": strategy.get("strategy") if strategy and strategy.get("success") else None,
            "strategy_metadata": strategy.get("metadata") if strategy else None
        }
    
    except Exception as e:
        logger.error(f"Error submitting form: {e}")
        raise HTTPException(status_code=500, detail=str(e))
```

### Pattern 2: Frontend Direct Call

**When**: Frontend wants to generate strategy separately from submission

**Implementation**:

```typescript
// marketing-strategy-recommender-fe/src/services/strategyService.ts

export interface StrategyGenerationRequest {
  sme_profile: any;
  trend_data: any;
}

export interface StrategyResponse {
  success: boolean;
  strategy: any;
  error?: string;
  metadata: {
    generation_time_ms: number;
    llm_provider: string;
    model: string;
  };
}

export class StrategyService {
  private baseUrl: string;

  constructor(baseUrl: string = 'http://localhost:8002') {
    this.baseUrl = baseUrl;
  }

  /**
   * Generate strategy from SME profile and trends
   */
  async generateStrategy(
    smeProfile: any,
    trendData: any
  ): Promise<StrategyResponse> {
    try {
      const response = await fetch(`${this.baseUrl}/strategy/generate`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          sme_profile: smeProfile,
          trend_data: trendData,
        }),
      });

      if (!response.ok) {
        throw new Error(`Strategy generation failed: ${response.statusText}`);
      }

      return await response.json();
    } catch (error) {
      console.error('Strategy generation error:', error);
      throw error;
    }
  }

  /**
   * Generate strategy from submission ID
   */
  async generateFromSubmissionId(submissionId: string): Promise<StrategyResponse> {
    try {
      const response = await fetch(`${this.baseUrl}/strategy/from-submission`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          submission_id: submissionId,
          relevance_threshold: 60.0,
          backend_url: 'http://localhost:8000',
          trend_agent_url: 'http://localhost:8001',
        }),
      });

      if (!response.ok) {
        throw new Error(`Strategy generation failed: ${response.statusText}`);
      }

      return await response.json();
    } catch (error) {
      console.error('Strategy generation error:', error);
      throw error;
    }
  }

  /**
   * Test strategy generation with example data
   */
  async testGeneration(): Promise<StrategyResponse> {
    try {
      const response = await fetch(`${this.baseUrl}/test`, {
        method: 'POST',
      });

      if (!response.ok) {
        throw new Error(`Test failed: ${response.statusText}`);
      }

      return await response.json();
    } catch (error) {
      console.error('Test error:', error);
      throw error;
    }
  }
}

// Export singleton instance
export const strategyService = new StrategyService(
  process.env.NEXT_PUBLIC_STRATEGY_GENERATOR_URL || 'http://localhost:8002'
);
```

**Usage in form submission**:

```typescript
// marketing-strategy-recommender-fe/src/app/page.tsx

import { strategyService } from '@/services/strategyService';

const handleSubmit = async () => {
  setIsSubmitting(true);
  
  try {
    // Process and submit form
    const result = await formDataProcessor.processAndSubmit(
      formData as MarketingStrategyFormData,
      processingOptions
    );

    if (result.success) {
      const backendResult = result.backendResponse as any;
      
      // Generate strategy after submission
      setProcessingStatus('Generating marketing strategy...');
      
      try {
        const strategyResult = await strategyService.generateFromSubmissionId(
          backendResult.id
        );
        
        if (strategyResult.success) {
          console.log('✅ Strategy generated:', strategyResult.strategy);
          
          // Navigate to results with strategy
          router.push(`/results/${backendResult.id}?strategy=ready`);
        } else {
          console.warn('Strategy generation failed:', strategyResult.error);
          // Still navigate to results, just without strategy
          router.push(`/results/${backendResult.id}`);
        }
      } catch (strategyError) {
        console.error('Strategy generation error:', strategyError);
        // Continue to results even if strategy fails
        router.push(`/results/${backendResult.id}`);
      }
    }
  } catch (error) {
    console.error('Submission error:', error);
    setProcessingStatus(`Error: ${error.message}`);
  } finally {
    setIsSubmitting(false);
  }
};
```

### Pattern 3: Batch Generation (Background)

**When**: Generate strategies for existing submissions

**Implementation**:

```python
# marketing-strategy-recommender-be/app/services/strategy_batch.py

import asyncio
import aiohttp
from typing import List
import logging

logger = logging.getLogger(__name__)

async def generate_strategies_batch(
    submission_ids: List[str],
    strategy_generator_url: str = "http://localhost:8002",
    backend_url: str = "http://localhost:8000",
    trend_agent_url: str = "http://localhost:8001"
):
    """Generate strategies for multiple submissions"""
    
    results = []
    
    async with aiohttp.ClientSession() as session:
        for submission_id in submission_ids:
            try:
                logger.info(f"Generating strategy for {submission_id}")
                
                async with session.post(
                    f"{strategy_generator_url}/strategy/from-submission",
                    json={
                        "submission_id": submission_id,
                        "backend_url": backend_url,
                        "trend_agent_url": trend_agent_url
                    },
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as resp:
                    result = await resp.json()
                    results.append({
                        "submission_id": submission_id,
                        "success": result.get("success", False),
                        "strategy": result.get("strategy"),
                        "error": result.get("error")
                    })
                    
                # Small delay between requests
                await asyncio.sleep(2)
            
            except Exception as e:
                logger.error(f"Error for {submission_id}: {str(e)}")
                results.append({
                    "submission_id": submission_id,
                    "success": False,
                    "error": str(e)
                })
    
    return results
```

## Database Schema Updates

If you want to store generated strategies, update your Supabase schema:

```sql
-- Add strategy column to submissions table
ALTER TABLE marketing_form_submissions
ADD COLUMN strategy JSONB,
ADD COLUMN strategy_generated_at TIMESTAMPTZ,
ADD COLUMN strategy_metadata JSONB;

-- Create index for faster queries
CREATE INDEX idx_submissions_strategy_generated 
ON marketing_form_submissions (strategy_generated_at)
WHERE strategy IS NOT NULL;
```

Update backend models:

```python
# marketing-strategy-recommender-be/app/models/form_models.py

class FormSubmission(BaseModel):
    id: str
    form_data: MarketingFormData
    created_at: datetime
    updated_at: datetime
    status: str
    strategy: Optional[Dict] = None  # Add this
    strategy_generated_at: Optional[datetime] = None  # Add this
    strategy_metadata: Optional[Dict] = None  # Add this
```

## Frontend Display Component

Create a component to display generated strategies:

```typescript
// marketing-strategy-recommender-fe/src/components/StrategyDisplay.tsx

interface StrategyDisplayProps {
  strategy: any;
}

export const StrategyDisplay: React.FC<StrategyDisplayProps> = ({ strategy }) => {
  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold">Your Marketing Strategy</h2>
      
      {/* Marketing Pillars */}
      <section>
        <h3 className="text-xl font-semibold mb-3">Marketing Pillars</h3>
        <div className="space-y-3">
          {strategy.marketing_pillars.map((pillar: any, i: number) => (
            <div key={i} className="border p-4 rounded">
              <h4 className="font-bold">{pillar.name}</h4>
              <p className="text-gray-600">{pillar.goal}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Content Categories */}
      <section>
        <h3 className="text-xl font-semibold mb-3">Content Categories</h3>
        <div className="grid grid-cols-2 gap-4">
          {strategy.content_categories.map((cat: any, i: number) => (
            <div key={i} className="border p-4 rounded">
              <h4 className="font-bold mb-2">{cat.category}</h4>
              <ul className="list-disc list-inside text-sm">
                {cat.examples.map((ex: string, j: number) => (
                  <li key={j}>{ex}</li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </section>

      {/* Platform Strategies */}
      <section>
        <h3 className="text-xl font-semibold mb-3">Platform Strategies</h3>
        {Object.entries(strategy.platform_strategy).map(([platform, strategy]: any) => (
          <div key={platform} className="border p-4 rounded mb-3">
            <h4 className="font-bold">{platform}</h4>
            <p className="text-gray-600">{strategy}</p>
          </div>
        ))}
      </section>

      {/* Budget Split */}
      <section>
        <h3 className="text-xl font-semibold mb-3">Budget Allocation</h3>
        <div className="grid grid-cols-4 gap-4">
          <div className="text-center p-4 border rounded">
            <div className="text-3xl font-bold text-blue-600">
              {strategy.budget_split.paid_ads}%
            </div>
            <div className="text-sm">Paid Ads</div>
          </div>
          <div className="text-center p-4 border rounded">
            <div className="text-3xl font-bold text-green-600">
              {strategy.budget_split.content_creation}%
            </div>
            <div className="text-sm">Content</div>
          </div>
          <div className="text-center p-4 border rounded">
            <div className="text-3xl font-bold text-purple-600">
              {strategy.budget_split.influencers}%
            </div>
            <div className="text-sm">Influencers</div>
          </div>
          <div className="text-center p-4 border rounded">
            <div className="text-3xl font-bold text-orange-600">
              {strategy.budget_split.tools}%
            </div>
            <div className="text-sm">Tools</div>
          </div>
        </div>
      </section>
    </div>
  );
};
```

## Testing the Integration

### 1. Start All Services

```powershell
# Terminal 1: Backend
cd marketing-strategy-recommender-be
.\venv\Scripts\activate
uvicorn app.main:app --reload --port 8000

# Terminal 2: Trend Agent
cd trend_agent
.\venv\Scripts\activate
uvicorn main:app --reload --port 8001

# Terminal 3: Strategy Generator
cd strategy_generator
.\venv\Scripts\activate
uvicorn main:app --reload --port 8002

# Terminal 4: Frontend
cd marketing-strategy-recommender-fe
npm run dev
```

### 2. Test Direct API Call

```bash
curl -X POST http://localhost:8002/test
```

### 3. Test Full Flow

1. Submit form via frontend
2. Check backend logs for submission
3. Check strategy generator logs for generation
4. Verify strategy in response

## Environment Variables

Update `.env` files:

**Frontend** (`.env.local`):
```env
NEXT_PUBLIC_STRATEGY_GENERATOR_URL=http://localhost:8002
```

**Backend** (`.env`):
```env
STRATEGY_GENERATOR_URL=http://localhost:8002
```

**Strategy Generator** (`.env`):
```env
BACKEND_URL=http://localhost:8000
TREND_AGENT_URL=http://localhost:8001
OPENAI_API_KEY=your_key_here
```

## Production Deployment

### Docker Compose

Add to `docker-compose.yml`:

```yaml
services:
  strategy-generator:
    build: ./strategy_generator
    ports:
      - "8002:8002"
    environment:
      - OPENAI_API_KEY=${OPENAI_API_KEY}
      - BACKEND_URL=http://backend:8000
      - TREND_AGENT_URL=http://trend-agent:8001
    depends_on:
      - backend
      - trend-agent
```

### Health Check Monitoring

Monitor all services:

```python
# health_check.py
import asyncio
import aiohttp

async def check_services():
    services = [
        ("Backend", "http://localhost:8000/health"),
        ("Trend Agent", "http://localhost:8001/health"),
        ("Strategy Generator", "http://localhost:8002/health"),
    ]
    
    async with aiohttp.ClientSession() as session:
        for name, url in services:
            try:
                async with session.get(url, timeout=aiohttp.ClientTimeout(total=5)) as resp:
                    if resp.status == 200:
                        print(f"✅ {name}: Healthy")
                    else:
                        print(f"❌ {name}: Unhealthy ({resp.status})")
            except Exception as e:
                print(f"❌ {name}: Error - {str(e)}")

asyncio.run(check_services())
```

## Troubleshooting

### Strategy Generation Times Out
- Increase timeout in API calls (default 30s)
- Check LLM API rate limits
- Use mock client for testing

### Invalid JSON Output
- Check LLM temperature (should be 0.2-0.4)
- Review prompt in logs
- Verify model supports JSON mode

### Integration Errors
- Verify all services are running
- Check port availability
- Confirm CORS settings
- Review service URLs in .env files

---

Your Strategy Generator is now fully integrated! 🎉
