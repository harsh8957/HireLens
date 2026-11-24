import requests

def test_evaluate():
    print("Testing /api/v1/recruitment/evaluate playground...")
    try:
        res = requests.post("http://localhost:8000/token", data={"username": "test", "password": "password"})
        token = res.json().get("access_token")
        
        # Create a dummy pdf
        with open("dummy.pdf", "wb") as f:
            f.write(b"%PDF-1.4\n1 0 obj\n<<\n/Type /Catalog\n/Pages 2 0 R\n>>\nendobj\ntrailer\n<<\n/Root 1 0 R\n>>\n%%EOF")
            
        res = requests.post(
            "http://localhost:8000/api/v1/recruitment/evaluate",
            headers={"Authorization": f"Bearer {token}"},
            data={"custom_job_description": "Software Engineer with Python"},
            files={"file": open("dummy.pdf", "rb")}
        )
        print("EVALUATE STATUS:", res.status_code)
        print("EVALUATE BODY:", res.text[:200])
    except Exception as e:
        print("EVALUATE ERROR:", e)

if __name__ == "__main__":
    test_evaluate()
