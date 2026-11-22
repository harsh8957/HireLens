import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_auth():
    print("Testing auth changes...")
    
    # 1. Normal user authentication (login as user1)
    response = client.post("/token", data={"username": "user1", "password": "password123"})
    assert response.status_code == 200
    assert response.json()["role"] == "candidate"
    
    # 2. HR user authentication attempt (login as manager)
    response = client.post("/token", data={"username": "manager", "password": "manager"})
    assert response.status_code == 200
    # Should now return 'candidate' instead of 'hr'
    assert response.json()["role"] == "candidate"
    token = response.json()["access_token"]
    
    # 3. Invalid credentials
    response = client.post("/token", data={"username": "", "password": "manager"})
    assert response.status_code == 422
    
    # 4. Protected HR endpoint behavior
    response = client.post(
        "/api/v1/recruitment/chat", 
        json={"session_id": "test", "candidate_id": "test", "job_id": "test", "message": "hello", "history": []},
        headers={"Authorization": f"Bearer {token}"}
    )
    # Should be 403 Forbidden since role is 'candidate'
    assert response.status_code == 403
    
    print("All auth tests passed successfully!")

if __name__ == "__main__":
    test_auth()
