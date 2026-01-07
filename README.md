# AI Trading Journal Dashboard

A full-stack trading journal application with AI-powered insights, built with modern async Python backend and React frontend.

## 📌 Overview

AI Trading Journal Dashboard is a comprehensive platform for traders to:
- **Track trades** across multiple markets (Crypto, Forex, Stock, Commodity)
- **Analyze performance** with real-time statistics and charts
- **Generate AI insights** for individual trades and periodic reports
- **Visualize activity** through an interactive trading calendar
- **Manage open positions** with quick update functionality

## 🏗 Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│                 │     │                 │     │                 │
│    Frontend     │────▶│    Backend      │────▶│   PostgreSQL    │
│  (React + Vite) │     │   (FastAPI)     │     │                 │
│                 │     │                 │     │                 │
└─────────────────┘     └────────┬────────┘     └─────────────────┘
                                 │
                                 ▼
                        ┌─────────────────┐
                        │                 │
                        │   OpenAI API    │
                        │   (Optional)    │
                        │                 │
                        └─────────────────┘
```

### Tech Stack

**Backend:**
- FastAPI (async Python web framework)
- SQLAlchemy 2.0 + asyncpg (async PostgreSQL driver)
- Pydantic v2 (data validation)
- Alembic (database migrations)
- JWT authentication (python-jose + bcrypt)
- Structlog (structured logging)

**Frontend:**
- Vite + React 18
- TypeScript
- TanStack Query (server state management)
- Zustand (UI state management)
- React Hook Form + Zod (form validation)
- Tailwind CSS (styling)
- Recharts (charts and visualizations)
- React Router v6 (routing)

**Infrastructure:**
- Docker & Docker Compose
- PostgreSQL 16
- Redis (optional, for production rate limiting)

## 📁 Project Structure

```
ai-dashboard/
├── backend/
│   ├── app/
│   │   ├── api/              # API routes
│   │   │   ├── routes/       # Route handlers by domain
│   │   │   └── deps.py       # Dependency injection
│   │   ├── core/             # Core configuration
│   │   │   ├── config.py     # Settings from environment
│   │   │   ├── database.py   # Async database setup
│   │   │   ├── security.py   # JWT and password hashing
│   │   │   └── exceptions.py # Custom exceptions
│   │   ├── middleware/       # Request processing
│   │   ├── models/           # SQLAlchemy ORM models
│   │   ├── repositories/     # Data access layer
│   │   ├── schemas/          # Pydantic schemas
│   │   ├── services/         # Business logic
│   │   └── main.py           # Application entry point
│   ├── alembic/              # Database migrations
│   ├── tests/                # Pytest test suite
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/       # Reusable UI components
│   │   ├── hooks/            # Custom React hooks
│   │   ├── layouts/          # Page layouts
│   │   ├── lib/              # Utility functions
│   │   ├── pages/            # Route page components
│   │   ├── services/         # API client
│   │   ├── stores/           # Zustand state stores
│   │   ├── types/            # TypeScript definitions
│   │   ├── App.tsx           # Root component
│   │   ├── main.tsx          # Entry point
│   │   └── index.css         # Global styles
│   ├── package.json
│   ├── vite.config.ts
│   ├── tailwind.config.js
│   ├── Dockerfile
│   └── .env.example
└── docker-compose.yml
```

## 🚀 Getting Started

### Prerequisites

- Docker & Docker Compose (recommended)
- OR: Node.js 18+, Python 3.11+, PostgreSQL 14+

### Quick Start with Docker

1. **Clone and navigate to the project:**
   ```bash
   cd ai-dashboard
   ```

2. **Create environment files:**
   ```bash
   cp backend/.env.example backend/.env
   cp frontend/.env.example frontend/.env
   ```

3. **Start all services:**
   ```bash
   docker-compose up -d
   ```

4. **Access the application:**
   - Frontend: http://localhost:5173
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs

### Manual Development Setup

#### Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env

# Edit .env with your database credentials
# DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/trading_journal

# Run migrations
alembic upgrade head

# Start development server
uvicorn app.main:app --reload --port 8000
```

#### Frontend

```bash
cd frontend

# Install dependencies
npm install

# Copy environment file
cp .env.example .env

# Start development server
npm run dev
```

## 📝 API Endpoints

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Register new user |
| POST | `/api/v1/auth/login` | Login and get tokens |
| POST | `/api/v1/auth/refresh` | Refresh access token |
| GET | `/api/v1/auth/me` | Get current user |

### Trades
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/trades` | List trades with filters |
| POST | `/api/v1/trades` | Create new trade |
| GET | `/api/v1/trades/{id}` | Get trade by ID |
| PUT | `/api/v1/trades/{id}` | Update trade |
| DELETE | `/api/v1/trades/{id}` | Delete trade |
| GET | `/api/v1/trades/open` | List open trades |
| PATCH | `/api/v1/trades/{id}/quick` | Quick update (SL/TP) |
| POST | `/api/v1/trades/{id}/close` | Close trade |

### Analytics
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/analytics/summary` | Performance summary |
| GET | `/api/v1/analytics/winrate` | Win rate chart data |
| GET | `/api/v1/analytics/pnl` | Cumulative PnL data |
| GET | `/api/v1/analytics/distribution` | Symbol distribution |

### Calendar
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/calendar/trades` | Monthly calendar view |

### AI Insights
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/ai/insight/{trade_id}` | Generate trade insight |
| POST | `/api/v1/ai/report` | Generate period report |
| GET | `/api/v1/ai/health` | AI service status |

## 🔧 Configuration

### Backend Environment Variables

```env
# Application
APP_NAME=AI Trading Journal
APP_ENV=development
DEBUG=true

# Database
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/trading_journal

# JWT
JWT_SECRET_KEY=your-secret-key-min-32-chars
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# CORS
BACKEND_CORS_ORIGINS=["http://localhost:5173"]

# AI (Optional)
OPENAI_API_KEY=sk-your-api-key
AI_SERVICE_ENABLED=false
```

### Frontend Environment Variables

```env
VITE_API_URL=http://localhost:8000/api/v1
VITE_APP_NAME=AI Trading Journal
```

## 🧪 Testing

### Backend Tests

```bash
cd backend
pytest -v
```

### Frontend Linting

```bash
cd frontend
npm run lint
npm run type-check
```

## 📦 Production Deployment

### Build for Production

```bash
# Backend
docker build -t trading-journal-backend ./backend

# Frontend
docker build -t trading-journal-frontend ./frontend
```

### Production Checklist

- [ ] Set `APP_ENV=production` and `DEBUG=false`
- [ ] Use strong, unique values for `JWT_SECRET_KEY` and `SECRET_KEY`
- [ ] Configure proper CORS origins
- [ ] Set up SSL/TLS termination
- [ ] Enable rate limiting with Redis
- [ ] Configure database connection pooling
- [ ] Set up log aggregation
- [ ] Implement backup strategy for PostgreSQL

## 🎨 UI Theme

The dashboard uses a modern dark theme optimized for trading:

- **Primary**: Blue (#3B82F6)
- **Profit/Win**: Green (#22C55E)
- **Loss**: Red (#EF4444)
- **Neutral/Breakeven**: Yellow (#EAB308)
- **Background**: Dark blue-gray (#0F172A)

## 🤝 Design Decisions & Tradeoffs

### Why Async Everything?
- All database operations use async SQLAlchemy with asyncpg
- Non-blocking AI service calls with httpx
- FastAPI's native async support maximizes throughput
- Suitable for I/O-bound trading data operations

### Why In-Memory Rate Limiting?
- Simple implementation suitable for single-instance deployments
- For multi-instance production, swap to Redis-backed slowapi
- Current implementation is a conscious tradeoff for simplicity

### Why TanStack Query + Zustand?
- TanStack Query handles server state (caching, refetching, optimistic updates)
- Zustand handles UI state (auth, theme, modals)
- Clear separation of concerns, minimal boilerplate

### Why Mock AI Fallback?
- Allows development without OpenAI API key
- Graceful degradation when API is unavailable
- Users get value even without AI service

## 📄 License

MIT License - feel free to use this project for personal or commercial purposes.

## 🙏 Acknowledgments

Built with modern open-source tools and frameworks. Special thanks to:
- FastAPI community
- React & Vite teams
- Tailwind CSS
- All open-source contributors