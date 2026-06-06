"""
Quick test script to call the blog agent with approval flow

Run the server first:
    uvicorn main:app --reload --port 8000

Then run this script:
    python test_api.py
"""

import requests
import json

# The topic you want to research and blog about
TOPIC = "AI trends in 2026"

print(f"Testing blog agent with topic: {TOPIC}")
print("=" * 60)

try:
    # STEP 1: Generate the blog draft
    print("\n[STEP 1] Generating blog draft...")
    response = requests.post(
        "http://localhost:8000/blog/generate",
        json={"topic": TOPIC},
        timeout=120  # This may take 30-60 seconds
    )
    
    if response.status_code != 200:
        print(f"\n✗ ERROR: {response.status_code}")
        print(response.text)
        exit(1)
    
    draft_data = response.json()
    draft_id = draft_data["draft_id"]
    title = draft_data["title"]
    content = draft_data["content"]
    
    print(f"\n✓ Draft generated!")
    print(f"Draft ID: {draft_id}")
    print(f"Title: {title}")
    print(f"\n{'-'*60}")
    print("BLOG CONTENT PREVIEW:")
    print(f"{'-'*60}")
    print(content[:500] + "..." if len(content) > 500 else content)
    print(f"{'-'*60}\n")
    
    # STEP 2: Ask for user approval
    approval = input("Do you want to publish this blog to Dev.to? (yes/no): ").strip().lower()
    
    if approval not in ['yes', 'y']:
        print("\n❌ Publishing cancelled by user.")
        exit(0)
    
    # STEP 3: Publish the approved draft
    print("\n[STEP 2] Publishing to Dev.to...")
    publish_response = requests.post(
        f"http://localhost:8000/blog/publish/{draft_id}",
        timeout=30
    )
    
    if publish_response.status_code == 200:
        publish_data = publish_response.json()
        print("\n✓ SUCCESS!\n")
        print(f"Title: {publish_data['title']}")
        print(f"URL: {publish_data['devto_url']}")
        print(f"Message: {publish_data['message']}")
    else:
        print(f"\n✗ PUBLISH ERROR: {publish_response.status_code}")
        print(publish_response.text)
        
except requests.exceptions.ConnectionError:
    print("\n✗ ERROR: Could not connect to server.")
    print("Make sure the server is running: uvicorn main:app --reload --port 8000")
    
except Exception as e:
    print(f"\n✗ ERROR: {str(e)}")
