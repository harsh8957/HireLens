# Project Audit Report

## 1. Executive Summary

A comprehensive audit of the AI Recruitment Operating System has been completed. The project demonstrates a well-structured LangGraph architecture with a functional FastAPI backend and React/Vite frontend. However, several critical issues were identified regarding resource management, security, and authentication that must be resolved before the application can be considered production-ready.

* **Overall project state**: Functional but requires immediate patching for security and resource leaks.
* **Number of Critical issues**: 1
* **Number of High issues**: 3
* **Number of Medium issues**: 2
* **Number of Low issues**: 1
* **Number of Informational findings**: 1

---

## 2. Critical Issues

### ISSUE-001 — Temporary File Resource Leak in Resume Evaluation
**Severity:** Critical
**File:**
`backend/main.py`
**Line:** 281-292
**Problem:**
The application creates a temporary PDF file to store the uploaded candidate resume using `tempfile.NamedTemporaryFile(delete=False)`. While a `finally` block exists to clean up this file using `os.remove(tmp_path)`, the `try...finally` block is placed *after* the `with` block that reads the uploaded file. If the `await file.read()` or `tmp.write(content)` operation raises an exception (e.g., due to an interrupted connection), the function will exit immediately. It will never reach the `try...finally` block, leaving the temporary file permanently on the disk.
**Why it causes a problem:**
Over time, broken or aborted uploads will cause PDF files to accumulate indefinitely in the server's temporary directory. This is a severe resource leak that will eventually consume all available disk space, leading to a complete server crash and denial of service.
**Evidence:**
```python
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        content = await file.read() # <-- If this fails, function exits here
        tmp.write(content)
        tmp_path = tmp.name

    try:
        # ... processing ...
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path) # <-- Never reached on earlier failure
```
**How to fix:**
Wrap the entire `with` block and file creation logic inside the `try` block, or move the `finally` cleanup to be guaranteed regardless of where the failure happens. For example, initialize `tmp_path = None` at the top, and put all file operations inside a single `try` block with the `finally` block safely removing the file if `tmp_path` is set.

---

## 3. High Priority Issues

### ISSUE-002 — Hardcoded API Keys Exposed in .env
**Severity:** High
**File:**
`.env`
**Line:** 7, 9
**Problem:**
The repository contains a `.env` file that exposes actual, live API keys for Gemini (`GEMINI_API_KEY_1`) and Groq (`GROQ_API_KEY`). 
**Why it causes a problem:**
Storing production secrets in source control (or distributing them with the codebase) exposes your private billing accounts to unauthorized use, scraping, and potential financial loss or quota exhaustion.
**Evidence:**
The `.env` file contains sensitive strings beginning with `AQ...` and `gsk_...`.
**How to fix:**
1. Immediately invalidate/revoke both the Gemini and Groq API keys in their respective provider consoles.
2. Remove the `.env` file from version control (if it's tracked).
3. Create a `.env.example` file with dummy values (e.g., `GEMINI_API_KEY_1=your_key_here`) for future setup.

### ISSUE-003 — Rate Limiter Initialized but Never Applied
**Severity:** High
**File:**
`backend/main.py`
**Line:** 48-65 (Missing middleware attachment)
**Problem:**
The project installs `slowapi` and configures a rate `limiter` in `backend/security.py`. However, this limiter is never actually attached to the FastAPI application instance in `backend/main.py`.
**Why it causes a problem:**
Because the limiter is completely unlinked from the app, rate limiting is non-functional. Endpoints (including the LLM evaluation endpoints) are exposed to abuse and DDoS attacks, which can rapidly drain LLM quotas or crash the server.
**Evidence:**
`limiter = Limiter(key_func=get_remote_address)` exists in `security.py`, but `app.state.limiter = limiter` and `app.add_exception_handler(RateLimitExceeded, ...)` are entirely missing from `main.py`.
**How to fix:**
In `backend/main.py`, import the `limiter` from `backend.security`, assign it to `app.state.limiter`, add the `RateLimitExceeded` exception handler, and add `SlowAPIMiddleware` to the application.

### ISSUE-004 — Hardcoded JWT Secret Key Fallback
**Severity:** High
**File:**
`backend/config.py`
**Line:** 32-34
**Problem:**
The `SECRET_KEY` configuration property has a hardcoded default string: `"your-super-secret-key-for-jwt-do-not-share-in-production"`. Because `SECRET_KEY` is completely missing from the `.env` file, the application silently falls back to this hardcoded key.
**Why it causes a problem:**
Anyone who reads the source code knows the exact cryptographic key used to sign JWT tokens. An attacker can forge an administrator/HR token locally and gain full access to the HR protected endpoints.
**Evidence:**
`.env` lacks `SECRET_KEY`. `config.py` uses a hardcoded fallback string.
**How to fix:**
Add a strong, randomly generated `SECRET_KEY` to the `.env` file, and remove the hardcoded fallback from `config.py` (making it a required field).

---

## 4. Medium Priority Issues

### ISSUE-005 — Insecure Hardcoded Role Assignment
**Severity:** Medium
**File:**
`backend/main.py`
**Line:** 153-162
**Problem:**
The login endpoint `/token` blindly grants the privileged `"hr"` role if the user enters a username containing the substring `"manager"` or uses `"manager"` as their password.
**Why it causes a problem:**
While possibly acceptable for a mock/demo application, this represents a massive security flaw if deployed. Any user can gain full system privileges simply by typing a specific word during authentication, bypassing database validation entirely.
**Evidence:**
```python
    if (
        username.lower() in ["hr", "manager"]
        or "manager" in username.lower()
        or password == "manager"
    ):
        role = "hr"
```
**How to fix:**
Implement a proper database lookup in `db_service` to authenticate the user and retrieve their assigned role securely.

### ISSUE-006 — Root-Level package.json Configuration Conflict
**Severity:** Medium
**File:**
`package.json` (Root Directory)
**Line:** 1-5
**Problem:**
There is a rogue `package.json` and `package-lock.json` in the root directory containing only a `puppeteer` dependency (used for `test.js`). 
**Why it causes a problem:**
This creates confusion for package managers. If a developer accidentally runs `npm install` in the root directory instead of the `frontend` directory, it will download Puppeteer and its heavy Chromium binaries unnecessarily, while failing to install the required frontend dependencies.
**Evidence:**
The root `package.json` exists alongside the `backend` and `frontend` folders.
**How to fix:**
Move `test.js`, `package.json`, and `package-lock.json` to a dedicated `tests/` directory, or consolidate the test script dependencies properly.

---

## 5. Low Priority Issues

### ISSUE-007 — Missing Frontend .env Template
**Severity:** Low
**File:**
`RUN_INSTRUCTIONS.md`
**Line:** 99
**Problem:**
The documentation mentions that the frontend can connect to a custom backend by creating a `.env` file with `VITE_API_URL=http://your-url`. However, no `.env.example` is provided in the `frontend` directory to guide developers.
**Why it causes a problem:**
Causes friction during setup if the developer runs the backend on a different port and struggles to configure the frontend connection.
**How to fix:**
Create a `frontend/.env.example` file containing `VITE_API_URL=http://localhost:8000`.

---

## 6. Informational Findings

### ISSUE-008 — Mock Candidates in Database Fallbacks
**Severity:** Informational
**File:**
`backend/services/database.py`
**Line:** 125, 134
**Problem:**
If database insertion fails, functions like `save_candidate` and `save_job` swallow the exception and return a string like `"mock_candidate_id"`.
**Why it causes a problem:**
While it prevents immediate crashes, it creates silent failures. If MongoDB goes down, the API will continue to return `200 OK` responses containing `"mock_candidate_id"`, severely confusing the frontend state.

---

# Recommended Fix Order

1. **ISSUE-002** — Revoke exposed API keys and replace `.env` with `.env.example` (Critical Security)
2. **ISSUE-004** — Add a secure `SECRET_KEY` to `.env` to fix JWT vulnerability (Critical Security)
3. **ISSUE-001** — Fix the temporary file resource leak in `backend/main.py` by reordering the `try...finally` blocks (Blocking Runtime Issue)
4. **ISSUE-003** — Attach `slowapi` rate limiter to the FastAPI app instance to prevent DDoS and LLM quota exhaustion
5. **ISSUE-005** — Implement secure database role assignment in the `/token` endpoint instead of relying on hardcoded strings
6. **ISSUE-006** — Remove or relocate the root `package.json` to prevent dependency confusion
7. **ISSUE-007** — Add `.env.example` to the frontend directory
8. **ISSUE-008** — Handle MongoDB exceptions correctly instead of returning mock IDs

---

## Final Project Readiness Checklist

[✅] Dependencies are correct
[❌] Environment variables are correct (Secrets exposed, missing JWT key)
[✅] Backend starts successfully
[✅] Database connects successfully
[✅] Frontend starts successfully
[✅] Frontend builds successfully
[✅] Frontend ↔ backend communication works
[❌] Authentication works (Dangerously insecure mock implementation)
[✅] API integrations are configured
[✅] No missing imports/files
[❌] No obvious runtime blockers (PDF upload route has a resource leak)
[➖] Tests are configured (No automated tests found)
[➖] Docker configuration is valid (No Docker configuration found)
[➖] Deployment configuration is valid (No Deployment configuration found)
[✅] README matches the project
[❌] Critical issues resolved
[❌] High-priority issues resolved
