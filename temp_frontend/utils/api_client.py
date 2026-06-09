# =============================================================================
# utils/api_client.py - HTTP client for temp_backend API
#
# PURPOSE:
#   Provides simple functions to call the temp_backend FastAPI endpoints.
#   All functions return (success: bool, data: dict|None, error: str|None)
#   tuple for easy error handling in Streamlit.
#
# FUNCTIONS:
#   - health_check() → Test backend connection
#   - generate_draft(topic) → POST /blog/generate, returns draft
#   - publish_draft(draft_id) → POST /blog/publish/{draft_id}, returns URL
# =============================================================================

import os
import requests
from typing import Tuple, Optional, Dict
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
REQUEST_TIMEOUT = 120  # 2 minutes (research + writing takes time)


def health_check() -> Tuple[bool, Optional[Dict], Optional[str]]:
    """
    Check if the backend server is running.
    
    Returns:
        (success, data, error) tuple
        - success: True if backend is reachable
        - data: {"status": "running", "message": "..."}
        - error: Error message if failed
    """
    try:
        response = requests.get(
            f"{BACKEND_URL}/",
            timeout=5
        )
        
        if response.status_code == 200:
            return True, response.json(), None
        else:
            return False, None, f"Backend returned status {response.status_code}"
            
    except requests.exceptions.ConnectionError:
        return False, None, "Cannot connect to backend. Is the server running?"
    except requests.exceptions.Timeout:
        return False, None, "Backend connection timed out"
    except Exception as e:
        return False, None, f"Unexpected error: {str(e)}"


def generate_draft(topic: str) -> Tuple[bool, Optional[Dict], Optional[str]]:
    """
    Generate a blog draft by calling POST /blog/generate.
    
    Args:
        topic: The blog topic to research and write about
        
    Returns:
        (success, data, error) tuple
        - success: True if draft generated successfully
        - data: {
            "draft_id": "uuid",
            "title": "Blog Title",
            "content": "Blog markdown content...",
            "topic": "original topic",
            "message": "Draft generated! Review..."
          }
        - error: Error message if failed
    """
    try:
        response = requests.post(
            f"{BACKEND_URL}/blog/generate",
            json={"topic": topic},
            timeout=REQUEST_TIMEOUT
        )
        
        if response.status_code == 200:
            return True, response.json(), None
        elif response.status_code == 400:
            error_detail = response.json().get("detail", "Invalid request")
            return False, None, f"Invalid topic: {error_detail}"
        elif response.status_code == 500:
            error_detail = response.json().get("detail", "Server error")
            return False, None, f"Backend error: {error_detail}"
        else:
            return False, None, f"Unexpected status {response.status_code}: {response.text}"
            
    except requests.exceptions.ConnectionError:
        return False, None, "Cannot connect to backend. Is the server running on port 8000?"
    except requests.exceptions.Timeout:
        return False, None, "Request timed out. The topic might be too complex or the backend is overloaded."
    except Exception as e:
        return False, None, f"Unexpected error: {str(e)}"


def publish_draft(draft_id: str) -> Tuple[bool, Optional[Dict], Optional[str]]:
    """
    Publish an approved draft to Dev.to by calling POST /blog/publish/{draft_id}.
    
    Args:
        draft_id: The UUID of the draft to publish
        
    Returns:
        (success, data, error) tuple
        - success: True if published successfully
        - data: {
            "devto_url": "https://dev.to/username/article-slug",
            "title": "Blog Title",
            "message": "Blog successfully published..."
          }
        - error: Error message if failed (including helpful 422 messages)
    """
    try:
        response = requests.post(
            f"{BACKEND_URL}/blog/publish/{draft_id}",
            timeout=30
        )
        
        if response.status_code == 200:
            return True, response.json(), None
        elif response.status_code == 404:
            return False, None, "Draft not found. It may have expired or been already published."
        elif response.status_code == 422:
            error_detail = response.json().get("detail", "Validation error")
            # This is typically the duplicate title error from Dev.to
            return False, None, error_detail
        elif response.status_code == 500:
            error_detail = response.json().get("detail", "Server error")
            return False, None, f"Publishing failed: {error_detail}"
        else:
            return False, None, f"Unexpected status {response.status_code}: {response.text}"
            
    except requests.exceptions.ConnectionError:
        return False, None, "Cannot connect to backend. Is the server running?"
    except requests.exceptions.Timeout:
        return False, None, "Publishing timed out. Please try again."
    except Exception as e:
        return False, None, f"Unexpected error: {str(e)}"
