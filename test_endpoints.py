import requests

def test_endpoints():
    print("Testing /health...")
    try:
        res = requests.get("http://localhost:8000/health")
        print("HEALTH:", res.status_code, res.text)
    except Exception as e:
        print("HEALTH ERROR:", e)
        
    print("\nTesting /token...")
    token = None
    try:
        res = requests.post("http://localhost:8000/token", data={"username": "test", "password": "password"})
        print("TOKEN:", res.status_code, res.text)
        token = res.json().get("access_token")
    except Exception as e:
        print("TOKEN ERROR:", e)
        
    if token:
        print("\nTesting protected endpoint...")
        try:
            res = requests.get("http://localhost:8000/recruitment/jobs", headers={"Authorization": f"Bearer {token}"})
            print("JOBS:", res.status_code, res.text)
        except Exception as e:
            print("JOBS ERROR:", e)

if __name__ == "__main__":
    test_endpoints()
