"""
FastAPI Application for Strategy Generator Service
Port 8002 - Marketing Strategy Generation API
"""

import logging
from contextlib import asynccontextmanager
from typing import Optional, Dict
from dotenv import load_dotenv

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn

# Load environment variables
load_dotenv()

# Import strategy generator components
from strategy_agent import StrategyGeneratorAgent
from output_schema import (
    StrategyGenerationRequest,
    StrategyGenerationResponse
)
from llm_client import LLMClient

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Global agent instance
strategy_agent: Optional[StrategyGeneratorAgent] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan"""
    global strategy_agent
    
    # Startup
    logger.info("Starting Strategy Generator API...")
    
    try:
        # Initialize LLM client
        llm_client = LLMClient()
        logger.info(f"LLM Client ready: {llm_client.provider}/{llm_client.model}")
        
        # Initialize strategy agent
        strategy_agent = StrategyGeneratorAgent(llm_client=llm_client)
        logger.info("Strategy Generator Agent initialized")
    
    except Exception as e:
        logger.error(f"Startup failed: {str(e)}")
        raise
    
    yield
    
    # Shutdown
    logger.info("Shutting down Strategy Generator API...")


# Create FastAPI application
app = FastAPI(
    title="Marketing Strategy Generator API",
    description="AI-powered marketing strategy generation for SMEs",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:8000",
        "http://localhost:8001"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request/Response Models
class SubmissionStrategyRequest(BaseModel):
    """Request to generate strategy from submission ID"""
    submission_id: str = Field(..., description="Form submission ID from backend")
    relevance_threshold: float = Field(60.0, ge=0, le=100, description="Trend relevance threshold")
    backend_url: str = Field("http://localhost:8000", description="Backend API URL")
    trend_agent_url: str = Field("http://localhost:8001", description="Trend Agent API URL")


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    llm_provider: str
    llm_model: str
    version: str


# Endpoints
@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "name": "Strategy Generator API",
        "version": "1.0.0",
        "description": "AI-powered marketing strategy generation",
        "endpoints": {
            "/strategy/generate": "POST - Generate strategy from SME profile + trends",
            "/strategy/from-submission": "POST - Generate strategy from submission ID",
            "/health": "GET - Health check",
            "/test": "POST - Test with example data"
        }
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    if strategy_agent is None:
        raise HTTPException(status_code=503, detail="Strategy agent not initialized")
    
    return HealthResponse(
        status="healthy",
        llm_provider=strategy_agent.llm_client.provider,
        llm_model=strategy_agent.llm_client.model,
        version="1.0.0"
    )


@app.post("/strategy/generate", response_model=StrategyGenerationResponse)
async def generate_strategy(request: StrategyGenerationRequest):
    """
    Generate marketing strategy from SME profile and trend data
    
    Args:
        request: SME profile + trend data
    
    Returns:
        StrategyGenerationResponse with generated strategy
    """
    if strategy_agent is None:
        raise HTTPException(status_code=503, detail="Strategy agent not initialized")
    
    try:
        logger.info("Received strategy generation request")
        
        result = await strategy_agent.generate_strategy(
            sme_profile=request.sme_profile,
            trend_data=request.trend_data
        )
        
        if not result.success:
            logger.error(f"Strategy generation failed: {result.error}")
            raise HTTPException(status_code=500, detail=result.error)
        
        return result
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/strategy/from-submission", response_model=StrategyGenerationResponse)
async def generate_strategy_from_submission(request: SubmissionStrategyRequest):
    """
    Generate strategy by fetching data from backend and trend agent
    
    Args:
        request: Submission ID and service URLs
    
    Returns:
        StrategyGenerationResponse with generated strategy
    """
    if strategy_agent is None:
        raise HTTPException(status_code=503, detail="Strategy agent not initialized")
    
    try:
        logger.info(f"Generating strategy for submission: {request.submission_id}")
        
        result = await strategy_agent.generate_strategy_from_submission_id(
            submission_id=request.submission_id,
            backend_url=request.backend_url,
            trend_agent_url=request.trend_agent_url
        )
        
        if not result.success:
            logger.error(f"Strategy generation failed: {result.error}")
            raise HTTPException(status_code=500, detail=result.error)
        
        return result
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/test", response_model=StrategyGenerationResponse)
async def test_with_example():
    """
    Test endpoint with example SME profile and trends
    Useful for quick testing without real data
    """
    if strategy_agent is None:
        raise HTTPException(status_code=503, detail="Strategy agent not initialized")
    
    # Example data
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
            },
            {
                "title": "Local sourcing stories resonate with consumers",
                "category": "content_trend",
                "relevance_score": 75,
                "summary": "Transparency in sourcing builds trust"
            }
        ]
    }
    
    try:
        logger.info("Running test with example data")
        result = await strategy_agent.generate_strategy(sme_profile, trend_data)
        return result
    
    except Exception as e:
        logger.error(f"Test failed: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/llm-info")
async def llm_info():
    """Get information about configured LLM provider"""
    if strategy_agent is None:
        raise HTTPException(status_code=503, detail="Strategy agent not initialized")
    
    return {
        "provider": strategy_agent.llm_client.provider,
        "model": strategy_agent.llm_client.model,
        "temperature": getattr(strategy_agent.llm_client.client, 'temperature', None),
        "max_retries": strategy_agent.max_retries
    }


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8002,
        reload=True
    )
