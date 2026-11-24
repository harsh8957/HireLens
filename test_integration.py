import requests
import time

def test_login_and_rate_limit():
    url = "http://localhost:8000/token"
    print("Testing valid login...")
    res = requests.post(url, data={"username": "hr", "password": "manager"})
    print("Status:", res.status_code, res.text)
    
    print("\nTesting invalid login...")
    res = requests.post(url, data={"username": "hr", "password": "wrong"})
    print("Status:", res.status_code, res.text)
    
    print("\nTesting rate limiting (hitting /token 6 more times)...")
    for i in range(6):
        res = requests.post(url, data={"username": "hr", "password": "manager"})
        print(f"Attempt {i+1} Status:", res.status_code)
        if res.status_code == 429:
            print("Rate limit successfully caught!")

if __name__ == "__main__":
    time.sleep(2) # Give server time to startup and seed DB
    test_login_and_rate_limit()
