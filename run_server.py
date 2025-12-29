"""
Quick Start Script
Runs the Strategy Generator service with helpful prompts
"""

import os
import sys
import subprocess
from pathlib import Path


def print_banner():
    """Print startup banner"""
    banner = """
╔══════════════════════════════════════════════════════════════════════╗
║                                                                      ║
║             STRATEGY GENERATOR SERVICE                               ║
║             Marketing Strategy Recommender - Step 4                  ║
║                                                                      ║
╚══════════════════════════════════════════════════════════════════════╝
"""
    print(banner)


def check_venv():
    """Check if virtual environment is activated"""
    return hasattr(sys, 'real_prefix') or (
        hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix
    )


def check_env_file():
    """Check if .env file exists"""
    return Path(".env").exists()


def check_dependencies():
    """Check if dependencies are installed"""
    try:
        import fastapi
        import pydantic
        return True
    except ImportError:
        return False


def main():
    """Main startup logic"""
    print_banner()
    
    # Check virtual environment
    if not check_venv():
        print("⚠️  Virtual environment not activated!")
        print("\n📌 Please run:")
        print("   .\\venv\\Scripts\\activate   (Windows)")
        print("   source venv/bin/activate  (Linux/Mac)")
        print()
        sys.exit(1)
    
    print("✅ Virtual environment: Active")
    
    # Check dependencies
    if not check_dependencies():
        print("⚠️  Dependencies not installed!")
        print("\n📌 Please run:")
        print("   pip install -r requirements.txt")
        print()
        sys.exit(1)
    
    print("✅ Dependencies: Installed")
    
    # Check .env file
    if not check_env_file():
        print("⚠️  .env file not found!")
        print("\n📌 Please run:")
        print("   cp .env.example .env")
        print("   Then edit .env with your API keys")
        print()
        print("💡 Or run with mock LLM (no API key needed)")
        print()
        response = input("Continue with mock LLM? (y/n): ")
        if response.lower() != 'y':
            sys.exit(1)
    else:
        print("✅ Configuration: Found")
    
    # Check LLM configuration
    openai_key = os.getenv("OPENAI_API_KEY")
    anthropic_key = os.getenv("ANTHROPIC_API_KEY")
    
    if openai_key:
        print("✅ LLM Provider: OpenAI")
    elif anthropic_key:
        print("✅ LLM Provider: Anthropic")
    else:
        print("ℹ️  LLM Provider: Mock (testing mode)")
    
    print("\n" + "─" * 70)
    print("Starting FastAPI server on port 8002...")
    print("─" * 70 + "\n")
    
    print("📍 API will be available at:")
    print("   • Main API: http://localhost:8002")
    print("   • Swagger Docs: http://localhost:8002/docs")
    print("   • ReDoc: http://localhost:8002/redoc")
    print()
    print("🧪 Quick test:")
    print("   curl -X POST http://localhost:8002/test")
    print()
    print("Press Ctrl+C to stop the server")
    print("─" * 70 + "\n")
    
    # Start the server
    try:
        subprocess.run([
            "uvicorn",
            "main:app",
            "--reload",
            "--host", "0.0.0.0",
            "--port", "8002"
        ])
    except KeyboardInterrupt:
        print("\n\n✋ Server stopped by user")
        print("👋 Goodbye!\n")


if __name__ == "__main__":
    main()
