import asyncio
from backend.services.database import DatabaseService
from backend.models import Candidate

async def test_db_failure():
    print("Testing DB failure handling...")
    db_service = DatabaseService()
    # Not calling db_service.connect(), so db_service.db is None.
    
    candidate = Candidate(
        name="Test",
        email="test@test.com",
        phone="123",
        resume_text="Hello"
    )
    
    try:
        await db_service.save_candidate(candidate)
        print("FAILED: Did not raise exception. Silently swallowed!")
    except RuntimeError as e:
        print(f"SUCCESS: Caught expected exception -> {e}")

if __name__ == "__main__":
    asyncio.run(test_db_failure())
