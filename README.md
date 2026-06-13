# CyberShield AI - Real-Time Toxic Content Moderation Platform

> **AI-powered Instagram DM and comment monitoring with real-time severity assessment and emergency alerts.**

## 📊 Project Status: Phases 0-10 Complete ✅

This project implements an enterprise-grade content moderation system for Instagram with real-time AI analysis, severity scoring, and emergency escalation.

## 🎯 What's Implemented

### ✅ Phase 0-3: Foundation (Complete)
- **SQLAlchemy ORM models** (11 models total)
- **FastAPI application** with clean architecture
- **JWT authentication** (register, login, profile)
- **Security**: bcrypt passwords, Fernet encryption for credentials
- **Database**: SQLite (dev), PostgreSQL (prod)

### ✅ Phase 4: Content Monitoring
- **POST /monitor/start** - Save encrypted credentials, launch Playwright scraper in background
- **POST /monitor/stop** - Stop monitoring session
- **GET /monitor/status/{account}** - Real-time session metrics
- **Playwright scraper** collects Instagram comments and DMs every 60 seconds
- **Session auto-expires** at 15 minutes (configurable)

### ✅ Phase 5: Content Moderation
- **Toxic-BERT model** via HuggingFace pipeline
- **Fallback to RoBERTa** if toxic-bert unavailable
- **Text classification** → toxicity_score (0-1), category, confidence
- **6 violation categories**: harassment, hate_speech, threat, toxic, insult, profanity
- **GPU support** (CUDA) with CPU fallback

### ✅ Phase 6: Severity Assessment
- **Weighted scoring algorithm** (0-100 scale)
  - Toxicity: 40% weight
  - Threat flag: 30% weight
  - Prior violations: 20% weight
  - Recency: 10% weight
- **4 severity levels**: Safe, Moderate, High, Critical
- **Threat detection** with category-based multipliers

### ✅ Phase 7: Conversation Risk Analysis
- **Per-conversation risk metrics**:
  - Flagged message percentage
  - Average & max toxicity scores
  - Risk score (0-100)
  - Risk level classification
- **Bulk risk calculation** for all user conversations

### ✅ Phase 8: Offender Tracking
- **Violation history** per Instagram username
- **Offender levels**: Low, Medium, High, Critical
- **Active threat detection** (critical violations in last 7 days)
- **Top offenders leaderboard** with violation breakdown

### ✅ Phase 9: Emergency Alerts
- **Resend API email delivery** to emergency_contact_email
- **30-minute cooldown** per user per incident type (enforced via EmailLog)
- **Emergency reports** stored with incident details
- **HTML email templates** with severity indicators
- **Fallback to mock** if Resend unavailable (dev mode)

### ✅ Phase 10: Real-Time WebSocket
- **ws://localhost:8000/ws?token=JWT** endpoint
- **4 event types**: new_comment, new_message, new_alert, emergency_triggered
- **Per-user broadcasting** (each user only sees their events)
- **Auto-reconnect** with exponential backoff
- **Event payload** includes content preview, toxicity score, severity

## 🏗️ Architecture

### Backend Structure
```
backend/
├── app/
│   ├── api/
│   │   ├── auth/routes.py           # Register, login, profile
│   │   ├── monitoring/routes.py     # Monitor start/stop/status
│   │   └── websocket.py             # WebSocket endpoint
│   ├── models/                       # SQLAlchemy ORM
│   │   ├── user.py
│   │   ├── instagram.py
│   │   ├── content.py               # Comment, Message, Conversation
│   │   └── moderation.py            # ModerationResult, Violation, Alert, etc.
│   ├── services/
│   │   ├── scraper_service.py       # Playwright scraping
│   │   ├── moderation_service.py    # Toxic-BERT classification
│   │   ├── severity_service.py      # Severity scoring
│   │   ├── conversation_risk_service.py
│   │   ├── offender_tracking_service.py
│   │   └── emergency_service.py     # Email alerts
│   ├── core/
│   │   ├── config.py                # Settings
│   │   └── security.py              # JWT, encryption
│   └── database/
│       └── base.py                  # SQLAlchemy setup
├── main.py                           # FastAPI app
└── requirements.txt
```

### Frontend Structure
```
frontend/
├── src/
│   ├── app/
│   │   ├── auth/
│   │   │   ├── login/
│   │   │   └── register/
│   │   └── dashboard/
│   │       ├── layout.tsx
│   │       ├── overview/             # Phase 11 - TODO
│   │       ├── analytics/            # Phase 12 - TODO
│   │       ├── alerts/               # Phase 12 - TODO
│   │       ├── conversations/        # Phase 12 - TODO
│   │       ├── offenders/            # Phase 12 - TODO
│   │       └── emergency/            # Phase 12 - TODO
│   ├── components/
│   │   ├── ui/                       # Radix UI components
│   │   ├── layout/                   # Sidebar, navbar
│   │   └── dashboard/                # Dashboard widgets
│   ├── services/
│   │   └── api.ts                    # Axios API client
│   ├── hooks/
│   │   └── useWebSocket.ts           # Phase 10 - ✅ Done
│   ├── types/
│   │   └── index.ts                  # TypeScript types - ✅ Done
│   └── styles/
│       ├── globals.css
│       └── variables.css             # CSS variables (dark theme)
└── package.json
```

### Database Models (11 Models)

1. **User** - Account holders
2. **InstagramAccount** - Monitored accounts
3. **Post** - Instagram posts
4. **Comment** - Post comments (monitored)
5. **Message** - DM messages
6. **Conversation** - DM conversations
7. **ModerationResult** - Classification results
8. **Violation** - Recorded violations per user
9. **Alert** - UI alerts
10. **EmergencyReport** - Emergency escalation records
11. **EmailLog** - Email tracking (cooldown)

## 🚀 Quick Start

### 1. Backend Setup

```bash
cd backend

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env
# Edit .env with your Resend API key (optional)

# Run migrations (if using Alembic)
# alembic upgrade head

# Start server
python -m uvicorn main:app --reload
# Server runs at http://localhost:8000
```

### 2. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
# Frontend runs at http://localhost:3000
```

### 3. Test the Flow

```bash
# 1. Register
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test User",
    "email": "test@example.com",
    "password": "password123",
    "instagram_username": "myaccount",
    "emergency_contact_email": "alerts@example.com"
  }'

# 2. Get token from response, then start monitoring
curl -X POST http://localhost:8000/api/monitor/start \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "account_username": "myaccount",
    "password": "ig_password"
  }'

# 3. Check status
curl -X GET "http://localhost:8000/api/monitor/status/myaccount" \
  -H "Authorization: Bearer <token>"

# 4. Connect WebSocket and listen for events
# (See frontend/src/hooks/useWebSocket.ts)
```

## 🔑 Key Features

### Security
- ✅ JWT tokens (HS256)
- ✅ Bcrypt password hashing
- ✅ Fernet encryption for Instagram credentials
- ✅ HTTPBearer authentication
- ✅ CORS configured for localhost:3000

### Performance
- ✅ ML model caching (global singleton)
- ✅ GPU support for inference
- ✅ Background task execution (FastAPI BackgroundTasks)
- ✅ Efficient database queries
- ✅ WebSocket per-user broadcasting

### Reliability
- ✅ 15-minute session expiration
- ✅ 30-minute email cooldown (prevent spam)
- ✅ Error handling in all services
- ✅ Graceful degradation (model fallbacks)
- ✅ WebSocket auto-reconnect with exponential backoff

### Scalability
- ✅ Clean architecture (separation of concerns)
- ✅ Service-oriented design
- ✅ Database-agnostic (SQLite/PostgreSQL)
- ✅ Async/await for concurrent operations
- ✅ Ready for Celery + Redis task queue

## 📋 API Endpoints

### Auth
```
POST   /api/auth/register
POST   /api/auth/login
GET    /api/auth/profile
PUT    /api/auth/profile
```

### Monitoring
```
POST   /api/monitor/start
POST   /api/monitor/stop
GET    /api/monitor/status/{account_username}
```

### WebSocket
```
WS     /ws?token=<JWT>
```

## 🔄 Data Flow

```
Instagram Account
    ↓
[Playwright Scraper] → Comments + Messages
    ↓
[Moderation Service] → Toxic-BERT Classification
    ↓
[Severity Service] → Risk Score (0-100)
    ↓
[Offender Tracking] → Violation Recording
    ↓
[Alert System]
    ├→ Create Alert (DB)
    ├→ Broadcast Event (WebSocket)
    └→ [Emergency Service] → Email Alert (if Critical)
    ↓
[Dashboard] ← Real-time updates
```

## 📊 Response Format

All endpoints return standardized JSON:

```json
{
  "success": true,
  "message": "Operation completed",
  "data": {
    "key": "value"
  }
}
```

Errors:
```json
{
  "success": false,
  "message": "Error description",
  "data": {}
}
```

## 🧪 Development

### Type Checking
```bash
cd frontend
npm run type-check
```

### Linting
```bash
# Python
pip install pylint
pylint backend/app

# Frontend
npm run lint
```

### Testing (Future Phases)
```bash
cd backend
pip install pytest
pytest

cd frontend
npm run test
```

## 🛣️ Next Phases (11-12)

### Phase 11: Analytics Routes
- `GET /api/analytics/overview` - KPI cards
- `GET /api/analytics/trends` - Historical trends, category distribution, severity breakdown

### Phase 12: Dashboard UI
- **Overview**: Metric cards, key stats
- **Analytics**: Recharts (line, pie, bar charts)
- **Alerts**: Paginated alert list, filtering, bulk actions
- **Conversations**: Risk-scored conversation list, message detail view
- **Offenders**: Top offenders leaderboard, violation history
- **Emergency Center**: Emergency reports, escalation history

## 🔧 Configuration

### Backend (.env)
```env
# App
APP_NAME=CyberShield AI
DEBUG=False
SECRET_KEY=change-this-in-production

# Database
DATABASE_URL=sqlite:///./cybershield.db
# For production: postgresql://user:pass@host/db

# JWT
JWT_SECRET=jwt-secret-change-in-prod
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60

# Instagram
INSTAGRAM_SESSION_EXPIRE_MINUTES=15

# Email
RESEND_API_KEY=your_resend_api_key

# Cooldown
EMERGENCY_EMAIL_COOLDOWN_MINUTES=30
```

### Frontend (.env.local)
```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## 📚 Documentation

- **IMPLEMENTATION_GUIDE.md** - Detailed Phase 4-10 technical breakdown
- **Type definitions** - See `frontend/src/types/index.ts`
- **API service** - See `frontend/src/services/api.ts`
- **WebSocket hook** - See `frontend/src/hooks/useWebSocket.ts`

## 🏭 Production Deployment

### Recommended Stack
- **Backend**: Python 3.11+, FastAPI, Uvicorn, PostgreSQL
- **Frontend**: Node.js 18+, Next.js 14, React 18
- **Task Queue**: Celery + Redis (replace BackgroundTasks)
- **Cache**: Redis (model caching, session storage)
- **Email**: Resend API (or SendGrid)
- **Monitoring**: Sentry, Datadog
- **Hosting**: Docker, K8s (AWS EKS, GCP GKE)

### Environment-Specific Configs
- **Development**: SQLite, mock Resend, localhost CORS
- **Staging**: PostgreSQL, Resend sandbox, staging CORS
- **Production**: PostgreSQL, Resend prod, locked CORS

## 📝 Code Style

- **Backend**: PEP 8, type hints everywhere, Pydantic for validation
- **Frontend**: TypeScript strict mode, no `any`, dark theme only
- **Response format**: Always `{success, message, data}`
- **Error handling**: HTTP status codes, no stack traces to client

## 🤝 Contributing

1. Follow the clean architecture pattern (routes → services → repos/models)
2. Add comprehensive type hints
3. Use Pydantic for request/response validation
4. Add logging for debugging
5. Test locally before pushing

## 📄 License

Proprietary - SIMATS Engineering College

## 👤 Author

Senior Full-Stack AI Engineer

---

**Questions or issues?** See IMPLEMENTATION_GUIDE.md for detailed technical breakdown.
