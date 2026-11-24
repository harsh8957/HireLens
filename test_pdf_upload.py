import asyncio
import os
import tempfile
from fastapi.testclient import TestClient
from backend.main import app
from backend.security import get_current_user
from unittest.mock import patch

# Mock auth dependency
async def override_get_current_user():
    return {"sub": "manager", "role": "hr"}

app.dependency_overrides[get_current_user] = override_get_current_user
client = TestClient(app)

def test_upload_failure():
    print("Testing upload cleanup logic on exception...")
    
    # We will upload a dummy pdf.
    pdf_content = b"%PDF-1.4\n%EOF"
    
    with patch("fastapi.UploadFile.read", side_effect=Exception("Simulated network failure")):
        # Send request
        try:
            response = client.post(
                "/api/v1/recruitment/evaluate",
                data={"custom_job_description": "Software Engineer"},
                files={"file": ("dummy.pdf", pdf_content, "application/pdf")}
            )
            print(f"Response Status: {response.status_code}")
        except Exception as e:
            print(f"Caught exception: {e}")

if __name__ == "__main__":
    test_upload_failure()
