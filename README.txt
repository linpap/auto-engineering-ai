AUTO ENGINEERING AI - RAG-POWERED AUTOMOTIVE ASSISTANT
======================================================

This is a domain-specific AI chatbot for automotive engineering questions.
It uses RAG (Retrieval-Augmented Generation) with Gemini AI.

STRUCTURE
---------
Auto/
  api/              - Python Flask backend with RAG engine
  frontend/         - Next.js frontend (deployable to Vercel)
  auto_docs/        - Your automotive documentation (add more here!)
  chroma_db/        - Vector database (auto-generated)
  start_local.sh    - Script to start both services locally


QUICK START (LOCAL)
-------------------

1. Make sure you have:
   - Python 3.9+
   - Node.js 18+

2. Run the startup script:
   chmod +x start_local.sh
   ./start_local.sh

3. Open http://localhost:3000 in your browser


MANUAL STARTUP
--------------

Terminal 1 (Backend):
  cd api
  python3 -m venv venv
  source venv/bin/activate
  pip install -r requirements.txt
  python3 app.py

Terminal 2 (Frontend):
  cd frontend
  npm install
  npm run dev


ADDING MORE DOCUMENTS
---------------------
Add PDF or TXT files to the auto_docs/ folder.
The system will automatically index them on startup.

You can also trigger re-indexing via API:
  curl -X POST http://localhost:5002/api/index -H "Content-Type: application/json" -d '{"force": true}'


DEPLOYMENT TO VERCEL (FRONTEND ONLY)
------------------------------------

The frontend can be deployed to Vercel, but you need to host the API separately.

Options for hosting the Python API:
1. Railway (https://railway.app) - Easy, has free tier
2. Render (https://render.com) - Free tier available
3. Fly.io (https://fly.io) - Good free tier
4. Google Cloud Run - Pay per use
5. AWS Lambda + API Gateway

Steps:
1. Deploy the API to one of the above services
2. Update frontend/.env or vercel.json with your API URL
3. Deploy frontend to Vercel:
   - Connect your GitHub repo
   - Set API_URL environment variable
   - Deploy!


FULL-STACK DEPLOYMENT (RECOMMENDED)
-----------------------------------

For simplest deployment with both frontend and backend:

Option A: Railway
  - Create new project
  - Add both api/ and frontend/ as separate services
  - Set environment variables
  - Railway handles everything

Option B: Render
  - Create "Web Service" for api/
  - Create "Static Site" for frontend/
  - Configure environment variables


ENVIRONMENT VARIABLES
---------------------

API (.env):
  GEMINI_API_KEY=your-gemini-api-key

Frontend (.env.local):
  API_URL=http://localhost:5002  (or your deployed API URL)


API ENDPOINTS
-------------

GET  /                - Health check
GET  /api/health      - Detailed health status
GET  /api/stats       - Document indexing statistics
POST /api/chat        - Ask a question
     Body: {"question": "your question here"}
POST /api/index       - Re-index documents
     Body: {"force": true}


CUSTOMIZATION
-------------

To make it about a different domain:
1. Replace documents in auto_docs/ with your domain docs
2. Update the system prompt in api/rag_engine.py
3. Update frontend text/branding in frontend/src/app/page.tsx


TROUBLESHOOTING
---------------

"Connection refused" error:
  - Make sure the API is running on port 5002
  - Check if another process is using the port

"No documents indexed":
  - Add documents to auto_docs/ folder
  - Restart the API or call /api/index

Slow first response:
  - First request downloads the embedding model (~90MB)
  - Subsequent requests are faster

API key errors:
  - Verify your Gemini API key is correct
  - Check https://aistudio.google.com/apikey
