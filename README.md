# AeroApply

AI-powered job application automation platform.

## Features

- Multi-tenant architecture
- Profile management with CV parsing
- Blueprint-based job application workflows
- LinkedIn auto-apply with verification handling
- Real-time application tracking

## Tech Stack

- **Backend**: FastAPI, SQLAlchemy, PostgreSQL
- **Frontend**: Next.js, React, TailwindCSS
- **Automation**: Playwright

## Setup

### Backend

```bash
cd backend
python -m venv .venv
source .venv/Scripts/activate  # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8002
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

## Quick Start

1. Clone the repo
2. Set up backend and frontend
3. Login at http://localhost:3000
4. Create a profile with your CV details
5. Start applying!

## Environment Variables

### Backend (.env)
```
DATABASE_URL=postgresql://user:pass@localhost:5432/aeroapply
SECRET_KEY=your-secret-key
```

### Frontend (.env.local)
```
NEXT_PUBLIC_API_URL=http://localhost:8002
```
