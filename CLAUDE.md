# AeroApply - Technical Specification

## Overview

AeroApply is a high-performance, multi-tenant "Compiled AI" platform for orchestrating professional career applications. This is a migration/rebuild from the original `Auto_job_applier_linkedIn` repository to a cloud-native SaaS architecture.

## Project Structure

```
aeroapply/
├── backend/
│   ├── app/
│   │   ├── api/              # API endpoints
│   │   │   └── endpoints/    # Route handlers (auth, profiles, blueprints)
│   │   ├── core/             # Core modules
│   │   │   ├── config.py     # Settings/configuration
│   │   │   ├── database.py   # Async SQLAlchemy setup
│   │   │   └── security.py   # JWT auth utilities
│   │   ├── models/           # SQLAlchemy models
│   │   │   ├── user.py
│   │   │   ├── tenant.py
│   │   │   ├── profile.py    # JSONB Master Professional History
│   │   │   ├── blueprint.py  # Execution Blueprints
│   │   │   ├── application.py
│   │   │   └── job.py
│   │   ├── schemas/          # Pydantic schemas
│   │   ├── workers/          # Background workers
│   │   │   ├── playwright_stealth.py  # Stealth browser automation
│   │   │   ├── blueprint_engine.py   # Compiled AI engine
│   │   │   └── vision_module.py       # MiniMax VLM captcha solver
│   │   └── main.py           # FastAPI application
│   └── pyproject.toml
├── frontend/
│   ├── app/                  # Next.js App Router
│   │   ├── login/
│   │   ├── register/
│   │   └── page.tsx
│   ├── components/
│   │   ├── dashboard.tsx     # Three-column layout
│   │   ├── sidebar.tsx
│   │   ├── application-feed.tsx
│   │   ├── analytics-panel.tsx
│   │   └── ui/               # Reusable UI components
│   ├── lib/
│   │   └── api.ts            # Axios API client
│   ├── tailwind.config.ts    # X-Style design system
│   └── globals.css
└── infra/                    # Infrastructure as Code
```

## Architecture

### Backend (FastAPI)

- **Framework**: FastAPI with async/await throughout
- **Database**: PostgreSQL with SQLAlchemy 2.0 async
- **Auth**: JWT with bcrypt password hashing
- **Multi-tenancy**: Tenant ID in all DB queries via RLS

### Database Schema

- **tenants**: Multi-tenant isolation
- **users**: JWT-scoped users per tenant
- **profiles**: JSONB storage for Master Professional History
- **blueprints**: Deterministic execution plans
- **applications**: Full audit trail

### Frontend (Next.js)

- **Design**: X-Style (#000000 surfaces, white/black buttons, pill shapes)
- **Layout**: Three-column (Sidebar | Feed | Analytics)
- **State**: TanStack Query + Zustand

### Workers

- **Playwright Stealth**: Anti-detection with TLS fingerprinting
- **Blueprint Engine**: Compiled AI - generates deterministic execution plans
- **Vision Module**: MiniMax VLM for captcha solving

## Running the Project

### Backend
```bash
cd backend
poetry install
poetry run uvicorn app.main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

## Environment Variables

### Backend (.env)
```
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/aeroapply
JWT_SECRET_KEY=your-secret-key
MINIMAX_API_KEY=your-minimax-api-key
REDIS_URL=redis://localhost:6379
```

### Frontend (.env.local)
```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## Key Concepts

### Compiled AI Engine

Instead of calling LLMs for every action:
1. **Compilation Phase**: MiniMax analyzes DOM once, generates JSON blueprint
2. **Execution Phase**: Worker executes blueprint deterministically (450x faster)

### Stealth Browser

- TLS fingerprint spoofing (Chrome 124)
- Bezier curve mouse trajectories
- Randomized human-like delays
- WebGL/Canvas spoofing

### Vision Captcha Solver

- Detects Arkose Labs challenges
- Captures screenshot, sends to MiniMax VLM
- Analyzes rotation puzzles, determines click count
- Executes with human-like hesitation
