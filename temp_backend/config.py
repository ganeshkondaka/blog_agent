# ============================================================================
# config.py - Just 3 API keys, nothing else
#
# Load this once at startup. All nodes import `config` to get API keys.
# ============================================================================

import os
from dotenv import load_dotenv

load_dotenv()  # reads .env file

# OpenAI for LLM (research synthesis + blog writing)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = "gpt-4o"

# Tavily for web search
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

# Dev.to for publishing (free alternative, no login required)
DEVTO_API_KEY = os.getenv("DEVTO_API_KEY")

# Expose keys so LangChain can pick them up
os.environ["OPENAI_API_KEY"] = OPENAI_API_KEY
os.environ["TAVILY_API_KEY"] = TAVILY_API_KEY
