# CyberShield AI - Phase 4-10 Quick Reference

## ✅ What You Have Right Now

### File Structure Created
```
backend/
  app/
    api/monitoring/routes.py         ✅ Phase 4
    api/websocket.py                 ✅ Phase 10
    services/
      scraper_service.py             ✅ Phase 4
      moderation_service.py          ✅ Phase 5
      severity_service.py            ✅ Phase 6
      conversation_risk_service.py   ✅ Phase 7
      offender_tracking_service.py   ✅ Phase 8
      emergency_service.py           ✅ Phase 9

frontend/
  src/
    hooks/useWebSocket.ts            ✅ Phase 10
    types/index.ts                   ✅ Complete type definitions
    services/api.ts                  ✅ API client (ready to use)
```

### Core Services Summary

| Phase | Service | Key Methods | Input | Output |
|-------|---------|------------|-------|--------|
| 4 | scraper_service | start_scraping, stop_scraping | username, password | Comments, Messages in DB |
| 5 | moderation_service | classify_text | text | {toxicity_score: 0-1, category, confidence} |
| 6 | severity_service | assess_severity | toxicity, is_threat, violations | {score: 0-100, level} |
| 7 | conversation_risk_service | calculate_conversation_risk | conversation_id | {risk_score, avg_toxicity, flagged_%} |
| 8 | offender_tracking_service | calculate_offender_profile | username | {offender_level, violations, is_active_threat} |
| 9 | emergency_service | send_emergency_alert | user_id, incident | ✓ Email sent to emergency_contact |
| 10 | websocket | broadcast_* | event data | ✓ Event sent to all user connections |

---

## 🔌 Integration: How to Connect Services

### 1️⃣ Create Content Processor

Create `backend/app/services/collector_service.py` (main orchestration):

```python
from sqlalchemy.orm import Session
from app.models.content import Comment
from app.models.moderation import ModerationResult, Violation, Alert
from app.models.instagram import InstagramAccount
from app.services.moderation_service import get_moderation_service
from app.services.severity_service import get_severity_service
from app.services.offender_tracking_service import get_offender_tracking_service
from app.services.emergency_service import get_emergency_service, EmergencyAlertPayload
from app.api.websocket import broadcast_new_comment, broadcast_emergency
from app.services.conversation_risk_service import get_conversation_risk_service
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class ContentCollectorService:
    """
    Orchestrates all content processing:
    1. Moderation (classify)
    2. Severity assessment
    3. Violation tracking
    4. Emergency escalation
    5. Real-time broadcasting
    """
    
    async def process_comment(
        self,
        db: Session,
        comment: Comment,
        user_id: int,
        account_username: str
    ) -> None:
        """Process a single comment through entire pipeline"""
        
        # 1. Classify text
        moderation_svc = get_moderation_service()
        classification = moderation_svc.classify_text(comment.content)
        
        # 2. Get violation history
        offender_svc = get_offender_tracking_service()
        prior_violations = db.query(Violation).filter(
            Violation.user_identifier == comment.author
        ).count()
        
        # 3. Assess severity
        severity_svc = get_severity_service()
        severity = severity_svc.assess_severity(
            toxicity_score=classification.toxicity_score,
            is_threat="threat" in classification.category.lower(),
            prior_violations=prior_violations,
            category=classification.category
        )
        
        # 4. Save moderation result
        moderation_result = ModerationResult(
            content_type="comment",
            content_id=comment.id,
            toxicity_score=classification.toxicity_score,
            category=classification.category,
            severity=severity.level,
            confidence=classification.confidence
        )
        db.add(moderation_result)
        db.commit()
        
        logger.info(
            f"Comment classified: {classification.category} "
            f"(toxicity: {classification.toxicity_score:.2f})"
        )
        
        # 5. Record violation if not safe
        if severity.level != "safe":
            violation = offender_svc.record_violation(
                db,
                user_identifier=comment.author,
                violation_type=classification.category,
                severity=severity.level
            )
            
            # 6. Create alert
            alert = Alert(
                user_id=user_id,
                alert_type=f"comment_{classification.category}",
                severity=severity.level,
                content_preview=comment.content[:200]
            )
            db.add(alert)
            db.commit()
            
            # 7. Broadcast alert event
            await broadcast_new_alert(
                user_id=user_id,
                alert_id=alert.id,
                alert_type=alert.alert_type,
                severity=severity.level,
                content_preview=alert.content_preview
            )
        
        # 8. Check for emergency escalation
        if severity.level == "critical" and severity.score >= 80:
            emergency_svc = get_emergency_service()
            offender_profile = offender_svc.calculate_offender_profile(
                db, comment.author
            )
            
            emergency_svc.send_emergency_alert(
                db,
                EmergencyAlertPayload(
                    user_id=user_id,
                    incident_type=classification.category,
                    severity=severity.level,
                    severity_score=severity.score,
                    content_preview=comment.content[:100],
                    violator_identifier=comment.author,
                    violator_violation_count=offender_profile.total_violations
                )
            )
            
            # Broadcast emergency event
            await broadcast_emergency(
                user_id=user_id,
                incident_type=classification.category,
                severity_score=severity.score,
                violator=comment.author,
                violation_count=offender_profile.total_violations
            )
        
        # 9. Broadcast comment event (always)
        await broadcast_new_comment(
            user_id=user_id,
            post_id=comment.post_id,
            author=comment.author,
            content=comment.content,
            toxicity_score=classification.toxicity_score
        )
    
    async def process_message(self, db: Session, message, user_id: int) -> None:
        """Same as process_comment but for DM messages"""
        # Similar implementation...
        pass
```

### 2️⃣ Integrate into Scraper

Update `backend/app/services/scraper_service.py` to call collector after adding content:

```python
# In _scrape_post_comments, after adding comment:
from app.services.collector_service import ContentCollectorService

collector = ContentCollectorService()
await collector.process_comment(db, new_comment, account_id, username)
```

### 3️⃣ Update Main.py

```python
# Already done! Just run:
python -m uvicorn main:app --reload
```

---

## 🎯 Test Each Phase

### Phase 4: Scraper
```bash
# Register user
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test",
    "email": "test@test.com",
    "password": "pass123"
  }'
# Get token from response

# Start monitoring
curl -X POST http://localhost:8000/api/monitor/start \
  -H "Authorization: Bearer TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "account_username": "realinstagram",
    "password": "realpassword"
  }'

# Check status (should show running)
curl -X GET "http://localhost:8000/api/monitor/status/realinstagram" \
  -H "Authorization: Bearer TOKEN"
```

### Phase 5: Moderation
```python
from app.services.moderation_service import get_moderation_service

moderation = get_moderation_service()

# Test toxic text
result = moderation.classify_text("You're a stupid idiot!")
print(result)
# → ModerationClassification(
#     toxicity_score=0.89,
#     category='insult',
#     confidence=0.92,
#     is_toxic=True
#   )
```

### Phase 6: Severity
```python
from app.services.severity_service import get_severity_service

severity = get_severity_service()

assessment = severity.assess_severity(
    toxicity_score=0.89,
    is_threat=False,
    prior_violations=3,
    category='insult'
)
print(assessment)
# → SeverityAssessment(
#     score=52.4,
#     level='high',
#     factors={...}
#   )
```

### Phase 7-8: Risk & Offenders
```python
from sqlalchemy.orm import Session
from app.services.conversation_risk_service import get_conversation_risk_service
from app.services.offender_tracking_service import get_offender_tracking_service

convo_risk = get_conversation_risk_service()
metrics = convo_risk.calculate_conversation_risk(db, conversation_id=1)
print(metrics.risk_score)  # 0-100

offender = get_offender_tracking_service()
profile = offender.calculate_offender_profile(db, user_identifier="bad_user")
print(profile.offender_level)  # low/medium/high/critical
```

### Phase 9: Emergency
```python
from app.services.emergency_service import get_emergency_service, EmergencyAlertPayload
from app.models.moderation import ModerationResult
from app.models.severity_service import SeverityLevel

emergency = get_emergency_service()

# Should send email
success = emergency.send_emergency_alert(
    db,
    EmergencyAlertPayload(
        user_id=1,
        incident_type="hate_speech",
        severity=SeverityLevel.CRITICAL,
        severity_score=92,
        content_preview="Hateful content here",
        violator_identifier="bad_actor",
        violator_violation_count=5
    )
)
print(f"Email sent: {success}")
```

### Phase 10: WebSocket
```javascript
// Frontend (React)
import { useWebSocket } from '@/hooks/useWebSocket';

function App() {
  const { isConnected, subscribe } = useWebSocket(token);

  useEffect(() => {
    const unsubscribe = subscribe('new_comment', (data) => {
      console.log('New comment:', data);
      // {post_id, author, content, toxicity_score}
    });

    const unsubEmergency = subscribe('emergency_triggered', (data) => {
      console.log('Emergency!', data);
      // {incident_type, severity_score, violator, violation_count}
    });

    return () => {
      unsubscribe();
      unsubEmergency();
    };
  }, [subscribe]);

  return <div>Connected: {isConnected ? '✓' : '✗'}</div>;
}
```

---

## 🚀 Production Checklist

- [ ] Add logging to all services
- [ ] Add error handling in scraper (retry logic)
- [ ] Add rate limiting on API endpoints
- [ ] Move BackgroundTasks to Celery + Redis
- [ ] Add database migrations (Alembic)
- [ ] Add unit tests for services
- [ ] Add integration tests for flows
- [ ] Add Prometheus metrics
- [ ] Add Sentry error tracking
- [ ] Docker setup (docker-compose)
- [ ] Kubernetes deployment manifests
- [ ] Add API rate limiting
- [ ] Add request validation (input sanitization)
- [ ] Add HTTPS/TLS
- [ ] Add database backups
- [ ] Add log aggregation (ELK stack)

---

## 🔍 Debugging Tips

### Check if Playwright is working
```python
import asyncio
from playwright.async_api import async_playwright

async def test():
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        page = await browser.new_page()
        await page.goto("https://www.instagram.com")
        print(page.url)
        await browser.close()

asyncio.run(test())
```

### Check if Toxic-BERT loads
```python
from transformers import pipeline
import torch

print(f"GPU available: {torch.cuda.is_available()}")

try:
    classifier = pipeline("text-classification", model="unitary/toxic-bert")
    result = classifier("This is toxic!")
    print(result)
except Exception as e:
    print(f"Error: {e}")
    print("Using RoBERTa fallback...")
    classifier = pipeline("text-classification", model="roberta-base")
```

### Check database
```python
from sqlalchemy import inspect
from app.database.base import SessionLocal
from app.models.user import User

db = SessionLocal()
inspector = inspect(db.bind)
print(inspector.get_table_names())

users = db.query(User).all()
print(f"Users: {len(users)}")
```

### Monitor WebSocket
```javascript
// In browser console
const ws = new WebSocket('ws://localhost:8000/ws?token=YOUR_TOKEN');
ws.onopen = () => console.log('Connected');
ws.onmessage = (e) => console.log('Event:', JSON.parse(e.data));
ws.onerror = (e) => console.error('Error:', e);
ws.onclose = () => console.log('Closed');
```

---

## 📖 Service Call Flow

```
Route Handler
  ↓
[Get Service Instance]
  ↓
Service Method
  ├→ Get dependencies (other services, db)
  ├→ Business logic
  └→ Return result
  ↓
Response Schema
  ↓
{success, message, data}
```

Example:
```python
# routes.py
@router.post("/monitor/start")
def monitor_start(req: MonitorStartRequest, db: Session = Depends(get_db)):
    # 1. Dependency injection
    scraper = ScrapeService()  # Singleton
    
    # 2. Business logic
    account = InstagramAccount(...)
    db.add(account)
    
    # 3. Background task
    bg_tasks.add_task(scraper.start_scraping, ...)
    
    # 4. Response
    return {"success": True, "message": "...", "data": {...}}
```

---

## ✨ Key Patterns Used

1. **Service Singleton Pattern**
   ```python
   _service = None
   def get_service():
       global _service
       if _service is None:
           _service = Service()
       return _service
   ```

2. **Type-First Design**
   ```python
   def process(text: str) -> ClassificationResult:
       return ClassificationResult(...)
   ```

3. **Dependency Injection**
   ```python
   def handler(db: Session = Depends(get_db)):
       service = get_moderation_service()
   ```

4. **Standard Response Format**
   ```python
   return {
       "success": True,
       "message": "Done",
       "data": {...}
   }
   ```

5. **Clean Architecture**
   ```
   Routes (thin) → Services (thick) → Models (thin)
   ```

---

**Ready to build? Start with the Content Collector Service, then integrate into the scraper!**
