# Complete Project Run Instructions

This guide provides step-by-step instructions to set up and run both the backend API and the frontend application for the AI Recruitment Operating System.

## 1. Prerequisites
Before you begin, ensure you have the following installed on your machine:
* **Python 3.10+**
* **Node.js (v18+)** and **npm**
* **MongoDB** (running locally on `mongodb://localhost:27017` or a cloud MongoDB URI)

---

## 2. Backend Setup

The backend is built with FastAPI and LangGraph, utilizing MongoDB for data storage and various APIs for candidate evaluation.

### Install Dependencies
Open a terminal in the root directory (`HireLens`) and install the Python dependencies:
```bash
pip install -r backend/requirements.txt
```

### Environment Configuration
Create a file named `.env` in the root of the project. You can copy the following template and fill in your actual API keys:

```env
# Application
DEBUG=True
APP_NAME="AI Recruitment Operating System"

# MongoDB
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB_NAME=recruitment_os

# Gemini Keys (At least 1 required)
GEMINI_API_KEY_1=your-gemini-key-1
GEMINI_API_KEY_2=your-gemini-key-2
GEMINI_API_KEY_3=your-gemini-key-3

# LLM Models
GEMINI_MODEL_NAME=gemini-1.5-pro-latest
GROQ_MODEL_NAME=llama-3.1-70b-versatile
GROQ_API_KEY=your-groq-key

# External Tools APIs
GITHUB_TOKEN=your-github-token
TAVILY_API_KEY=your-tavily-key

# Gmail API (for EmailTool)
GMAIL_CREDENTIALS_FILE=credentials.json
GMAIL_TOKEN_FILE=token.json
GMAIL_SENDER_EMAIL=your-email@gmail.com
RECRUITER_NOTIFICATION_EMAIL=recruiter@example.com
```

### Gmail OAuth Setup (Optional, for sending emails)
If you want the AI agent to be able to schedule interviews and send emails:
1. Go to the Google Cloud Console, create a project, and enable the **Gmail API**.
2. Create **OAuth 2.0 Client ID** credentials (choose Desktop App).
3. Download the JSON file and save it as `credentials.json` in the project root.
4. Run the token generation script to authenticate your account and create `token.json`:
```bash
python generate_token.py
```

### Verify the Backend (Smoke Test)
To ensure everything is connected and configured properly, run the verification script from the root folder:
```bash
python -m backend.verify
```

### Start the Backend Server
Start the FastAPI server from the root folder:
```bash
python -m backend.main
```
The backend API will run at `http://localhost:8000`. You can view the interactive API docs at `http://localhost:8000/docs`.

---

## 3. Frontend Setup

The frontend is built with React, Vite, and Tailwind CSS.

### Install Dependencies
Open a new terminal, navigate into the `frontend` directory, and install the npm packages:
```bash
cd frontend
npm install
```

### Start the Frontend Server
Once dependencies are installed, start the Vite development server:
```bash
npm run dev
```
The frontend application will start on `http://localhost:5173/` (or the next available port). 

*(Note: The frontend is pre-configured to connect to the backend at `http://localhost:8000`. If you change the backend port, you can create a `.env` file in the `frontend` directory containing `VITE_API_URL=http://your-url`).*

---

## 4. Using the Application

1. Open your browser and navigate to the frontend URL (e.g., `http://localhost:5173/`).
2. You will see the RedRob OS Landing page with two portals: **Candidate** and **HR/Manager**.
3. **HR Login**: Click "I am an HR/Manager" and log in using the following test credentials:
   - **Username**: `manager`
   - **Password**: `manager`
4. **Candidate Flow**: Click "I am a Candidate" to apply for jobs and submit a PDF resume for AI parsing.
