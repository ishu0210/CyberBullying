# CyberShield AI - API Manifest (Phases 4-10)

## 📚 Quick Import Reference

### Backend Service Imports

```python
# Phase 4: Scraper Service
from app.services.scraper_service import (
    start_scraping,
    stop_scraping,
    get_scraper_status,
    _scrape_post_comments,
    _scrape_messages
)

# Phase 5: Moderation Service
from app.services.moderation_service import (
    get_moderation_service,
    ModerationService,
    ModerationClassification,
    CATEGORIES
)

# Phase 6: Severity Service
from app.services.severity_service import (
    get_severity_service,
    SeverityService,
    SeverityAssessment,
    SeverityLevel
)

# Phase 7: Conversation Risk Service
from app.services.conversation_risk_service import (
    get_conversation_risk_service,
    ConversationRiskService,
    ConversationRiskMetrics
)

# Phase 8: Offender Tracking Service
from app.services.offender_tracking_service import (
    get_offender_tracking_service,
    OffenderTrackingService,
    OffenderProfile,
    OffenderLevel
)

# Phase 9: Emergency Service
from app.services.emergency_service import (
    get_emergency_service,
    EmergencyService,
    EmergencyAlertPayload
)

# Phase 10: WebSocket
from app.api.websocket import (
    ConnectionManager,
    WebSocketEvent,
    websocket_endpoint,
    broadcast_new_comment,
    broadcast_new_message,
    broadcast_new_alert,
    broadcast_emergency,
    manager  # Global instance
)

# Auth (existing, for reference)
from app.api.auth.routes import (
    get_current_user,
    register,
    login,
    profile,
    update_profile
)

# Monitoring Routes (new)
from app.api.monitoring.routes import (
    monitor_start,
    monitor_stop,
    monitor_status,
    MonitorStartRequest,
    MonitorStatusResponse
)
```

### Frontend Imports

```typescript
// Phase 10: WebSocket Hook
import { useWebSocket, useWebSocketEvents } from '@/hooks/useWebSocket';

// TypeScript Types
import {
  // Auth
  User,
  AuthResponse,
  ProfileResponse,
  
  // Monitoring
  MonitorStartRequest,
  MonitorStartResponse,
  MonitorStatusResponse,
  
  // Content
  Comment,
  Message,
  Conversation,
  
  // Moderation & Severity
  ModerationResult,
  Violation,
  SeverityLevel,
  
  // Alerts & Emergency
  Alert,
  AlertsListResponse,
  EmergencyReport,
  EmergencyReportsResponse,
  
  // Analytics
  AnalyticsOverview,
  AnalyticsOverviewResponse,
  AnalyticsTrends,
  AnalyticsTrendsResponse,
  ConversationMetrics,
  ConversationsListResponse,
  OffenderProfile,
  OffendersListResponse,
  
  // WebSocket
  WebSocketEvent,
  NewCommentEvent,
  NewMessageEvent,
  NewAlertEvent,
  EmergencyTriggeredEvent,
  
  // API Error
  ApiError,
  
  // Pagination
  PaginationParams,
  
  // Filters
  AlertFilters,
  ConversationFilters,
  OffenderFilters
} from '@/types';

// API Service
import api, { authApi, monitorApi, alertApi, analyticsApi, conversationApi } from '@/services/api';
```

---

## 🔌 REST API Endpoints

### Auth Endpoints
```
POST   /api/auth/register
       Request: RegisterRequest
       Response: {success, message, data: {access_token, token_type}}

POST   /api/auth/login
       Request: LoginRequest
       Response: {success, message, data: {access_token, token_type}}

GET    /api/auth/profile
       Headers: Authorization: Bearer <token>
       Response: {success, message, data: User}

PUT    /api/auth/profile
       Headers: Authorization: Bearer <token>
       Body: {name?, emergency_contact_email?, instagram_username?}
       Response: {success, message, data: {}}
```

### Monitoring Endpoints
```
POST   /api/monitor/start
       Headers: Authorization: Bearer <token>
       Body: {account_username, password}
       Response: {success, message, data: MonitorStartResponse}

POST   /api/monitor/stop
       Headers: Authorization: Bearer <token>
       Body: {account_username}
       Response: {success, message, data: {}}

GET    /api/monitor/status/{account_username}
       Headers: Authorization: Bearer <token>
       Response: {success, message, data: MonitorStatusResponse}
```

### WebSocket Endpoint
```
WS     /ws?token=<JWT>
       
       Events Received:
       • new_comment: {post_id, author, content, toxicity_score}
       • new_message: {conversation_id, sender, content, toxicity_score}
       • new_alert: {alert_id, alert_type, severity, content_preview}
       • emergency_triggered: {incident_type, severity_score, violator, violation_count}
```

### Future Endpoints (Phase 11-12)
```
GET    /api/analytics/overview
GET    /api/analytics/trends
GET    /api/alerts
GET    /api/conversations
GET    /api/conversations/{id}
GET    /api/offenders
```

---

## 🔧 Service Class Methods

### ModerAtion Service

```python
service = get_moderation_service()

# Main method
classification = service.classify_text(text: str) -> ModerationClassification
  # Returns: {toxicity_score: 0-1, category: str, confidence: 0-1, is_toxic: bool}

# Batch processing
results = service.batch_classify(texts: list[str]) -> list[ModerationClassification]
```

### Severity Service

```python
service = get_severity_service()

# Main method
assessment = service.assess_severity(
    toxicity_score: float,      # 0-1
    is_threat: bool,
    prior_violations: int,
    days_since_last_violation: int = 30,
    category: str = "toxic"
) -> SeverityAssessment
  # Returns: {score: 0-100, level: SeverityLevel, factors: dict}

# Helper
should_escalate = service.should_escalate_to_emergency(severity: SeverityAssessment) -> bool
```

### Conversation Risk Service

```python
service = get_conversation_risk_service()

# Single conversation
metrics = service.calculate_conversation_risk(
    db: Session,
    conversation_id: int
) -> ConversationRiskMetrics

# All conversations for user
risks = service.bulk_calculate_risks(
    db: Session,
    user_id: int
) -> list[ConversationRiskMetrics]

# Update database
service.update_conversation_risk_score(
    db: Session,
    conversation_id: int
) -> None
```

### Offender Tracking Service

```python
service = get_offender_tracking_service()

# Single offender
profile = service.calculate_offender_profile(
    db: Session,
    user_identifier: str  # Instagram username
) -> OffenderProfile

# Top offenders
top = service.get_top_offenders(
    db: Session,
    limit: int = 10,
    min_violations: int = 1
) -> list[OffenderProfile]

# Record violation
violation = service.record_violation(
    db: Session,
    user_identifier: str,
    violation_type: str,
    severity: str,
    comment_id: int | None = None,
    message_id: int | None = None
) -> Violation
```

### Emergency Service

```python
service = get_emergency_service()

# Check cooldown
should_send = service.should_send_emergency_alert(
    db: Session,
    user_id: int,
    incident_type: str
) -> bool

# Send alert
success = service.send_emergency_alert(
    db: Session,
    payload: EmergencyAlertPayload
) -> bool
```

### Scraper Service

```python
# Background task
start_scraping(
    account_id: int,
    username: str,
    password: str,
    user_id: int
) -> None  # Runs async in background

# Stop scraper
stop_scraping(account_id: int) -> None

# Get status
status = get_scraper_status(account_id: int) -> dict | None
```

---

## 🎨 React Hook Usage

### useWebSocket Hook

```tsx
import { useWebSocket } from '@/hooks/useWebSocket';
import { useEffect } from 'react';

function MyComponent() {
  const { isConnected, lastEvent, subscribe, reconnectCount } = useWebSocket(token);

  useEffect(() => {
    // Subscribe to event
    const unsubscribe = subscribe('new_comment', (data: NewCommentEvent) => {
      console.log('New comment:', data);
    });

    return unsubscribe; // Cleanup
  }, [subscribe]);

  return <div>Connected: {isConnected ? '✓' : '✗'}</div>;
}
```

### useWebSocketEvents Hook

```tsx
import { useWebSocketEvents } from '@/hooks/useWebSocket';

function AlertsList() {
  const { isConnected, events } = useWebSocketEvents(token, 'new_alert');

  return (
    <div>
      {events.map((alert) => (
        <div key={alert.id}>{alert.alert_type}</div>
      ))}
    </div>
  );
}
```

---

## 📊 Data Models (Pydantic + TypeScript)

### Request Models

```python
# Phase 4
class MonitorStartRequest(BaseModel):
    account_username: str
    password: str

# Phase 9
class EmergencyAlertPayload(BaseModel):
    user_id: int
    incident_type: str
    severity: SeverityLevel
    severity_score: float
    content_preview: str
    violator_identifier: str
    violator_violation_count: int
```

### Response Models

```python
# Phase 4
class MonitorStatusResponse(BaseModel):
    account_username: str
    monitoring_status: str  # stopped / running
    session_started_at: datetime | None
    elapsed_minutes: int | None
    session_expires_at: datetime | None
    posts_scraped: int
    comments_collected: int
    messages_collected: int

# Phase 6
class SeverityAssessment(BaseModel):
    score: float  # 0-100
    level: SeverityLevel
    factors: dict
```

---

## 🧪 Test Code Snippets

### Test Moderation Service

```python
from app.services.moderation_service import get_moderation_service

service = get_moderation_service()

# Test with offensive text
result = service.classify_text("You're a stupid idiot!")
print(f"Toxicity: {result.toxicity_score:.2f}")
print(f"Category: {result.category}")
print(f"Confidence: {result.confidence:.2f}")

# Expected output:
# Toxicity: 0.89
# Category: insult
# Confidence: 0.92
```

### Test Severity Service

```python
from app.services.severity_service import get_severity_service

service = get_severity_service()

assessment = service.assess_severity(
    toxicity_score=0.89,
    is_threat=False,
    prior_violations=3,
    category='insult'
)

print(f"Score: {assessment.score:.1f}")
print(f"Level: {assessment.level}")

# Expected output:
# Score: 52.4
# Level: high
```

### Test WebSocket (Frontend)

```typescript
import { useWebSocket } from '@/hooks/useWebSocket';

function TestWebSocket() {
  const { isConnected, subscribe } = useWebSocket(token);

  useEffect(() => {
    subscribe('new_alert', (data) => {
      console.log('New alert:', data);
    });

    subscribe('emergency_triggered', (data) => {
      console.log('Emergency:', data);
    });
  }, [subscribe]);

  return (
    <div>
      <p>Connected: {isConnected ? '✓' : '✗'}</p>
    </div>
  );
}
```

---

## ⚙️ Configuration

### Backend (.env)
```env
# Required for production
RESEND_API_KEY=your_resend_key_here
SECRET_KEY=change-this-in-production
JWT_SECRET=jwt-secret-change-in-prod
DATABASE_URL=sqlite:///./cybershield.db

# Optional
DEBUG=False
INSTAGRAM_SESSION_EXPIRE_MINUTES=15
EMERGENCY_EMAIL_COOLDOWN_MINUTES=30
ACCESS_TOKEN_EXPIRE_MINUTES=60
```

### Frontend (.env.local)
```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

---

## 🚀 Common Workflows

### Workflow 1: User Monitors Instagram Account

```python
# 1. User registers
# POST /api/auth/register

# 2. User starts monitoring
# POST /api/monitor/start
# {account_username: "insta_account", password: "password"}

# 3. Scraper launches in background, collects comments/messages
# (Every 60 seconds)

# 4. Each comment/message goes through pipeline:
# classify → assess_severity → record_violation → broadcast_event

# 5. Frontend receives real-time events via WebSocket
# - new_comment
# - new_message
# - new_alert
# - emergency_triggered
```

### Workflow 2: Emergency Escalation

```python
# 1. High-toxicity content detected
severity = assess_severity(toxicity=0.92, is_threat=True, violations=5)
# → score: 88, level: 'critical'

# 2. Check if should send emergency email
should_send = emergency_service.should_send_emergency_alert(db, user_id, 'threat')
# → True (no recent email for this type)

# 3. Send email to emergency_contact_email
emergency_service.send_emergency_alert(db, payload)
# → Email sent with HTML template

# 4. Log attempt in EmailLog (for cooldown tracking)
# → Next email for this incident type possible in 30 minutes

# 5. Broadcast emergency event to all user connections
await broadcast_emergency(...)
# → Frontend receives event, navigates to emergency page
```

### Workflow 3: Track Offender

```python
# 1. Record violation after high-severity content
offender_service.record_violation(
    db,
    user_identifier='bad_user',
    violation_type='hate_speech',
    severity='critical'
)

# 2. Calculate offender profile
profile = offender_service.calculate_offender_profile(db, 'bad_user')
# → {
#   total_violations: 5,
#   offender_level: 'critical',
#   is_active_threat: True,
#   ...
# }

# 3. Get top offenders for leaderboard
top = offender_service.get_top_offenders(db, limit=10)
# → [OffenderProfile, OffenderProfile, ...]
```

---

## 🔒 Security Checklist

- [x] JWT token validation on all protected routes
- [x] Bearer token in Authorization header
- [x] Password hashing with bcrypt
- [x] Credential encryption with Fernet
- [x] Per-user WebSocket isolation
- [x] Email cooldown (30 min)
- [x] Session expiration (15 min)
- [x] CORS configured (localhost:3000)
- [x] No stack traces to client
- [x] Input validation (Pydantic)

---

## 📈 Performance Tips

1. **Model Caching:** All services use singleton pattern
   ```python
   service = get_moderation_service()  # Returns cached instance
   ```

2. **GPU Acceleration:** Automatic CUDA detection
   ```python
   # Uses GPU if available, CPU fallback
   ```

3. **Async Operations:** WebSocket + Playwright are async
   ```python
   async def _scrape_post_comments(page, ...):
       # Concurrent operations
   ```

4. **Database Queries:** Index on frequently queried fields
   ```python
   # Violations indexed on user_identifier
   # Comments indexed on post_id
   ```

5. **WebSocket Broadcasting:** Per-user isolation
   ```python
   # Only connected clients for specific user receive event
   ```

---

## 🐛 Debugging

### Enable Debug Logging
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Monitor WebSocket
```javascript
// Browser console
const ws = new WebSocket('ws://localhost:8000/ws?token=...');
ws.onmessage = (e) => console.log('Event:', JSON.parse(e.data));
```

### Check Model Loading
```python
from app.services.moderation_service import get_moderation_service
svc = get_moderation_service()
print(f"Model loaded: {svc.pipeline is not None}")
print(f"Device: {svc.device}")
```

---

## 📚 Documentation Map

| Document | Content | Length |
|----------|---------|--------|
| README.md | Overview, setup, architecture | 400 lines |
| IMPLEMENTATION_GUIDE.md | Technical details, integration | 350 lines |
| QUICK_REFERENCE.md | Code snippets, debugging | 400 lines |
| ARCHITECTURE_CHECKLIST.md | Visual diagrams, status | 300 lines |
| SUMMARY.md | Delivery overview, metrics | 400 lines |
| MANIFEST.md (this) | API reference, imports | 350 lines |

**Total: 2000+ lines of documentation**

---

## ✨ You're Ready To:

✅ Start the backend server  
✅ Connect with JWT authentication  
✅ Monitor Instagram accounts  
✅ Classify content in real-time  
✅ Assess severity and escalate  
✅ Track offenders  
✅ Send emergency emails  
✅ Stream events via WebSocket  
✅ Build dashboard UI (Phase 12)

**Next Step:** Create Content Collector Service and integrate into scraper (30 min task)
