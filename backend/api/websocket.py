import logging
import json
from typing import Set
from fastapi import WebSocket, WebSocketDisconnect, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import datetime

from backend.database.base import get_db
from backend.core.security import decode_token
from backend.models.user import User

logger = logging.getLogger(__name__)


class WebSocketEvent(BaseModel):
    """WebSocket event payload"""
    event_type: str  # new_comment, new_message, new_alert, emergency_triggered
    timestamp: datetime
    user_id: int
    data: dict


class ConnectionManager:
    """
    Manages WebSocket connections.
    
    Maintains a set of active connections per user.
    Broadcasts events to all connected clients for that user.
    """

    def __init__(self):
        # user_id -> Set[WebSocket]
        self.active_connections: dict[int, Set[WebSocket]] = {}

    async def connect(self, user_id: int, websocket: WebSocket) -> None:
        """Register a new connection"""
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = set()
        self.active_connections[user_id].add(websocket)
        logger.info(f"User {user_id} connected (total: {len(self.active_connections[user_id])})")

    async def disconnect(self, user_id: int, websocket: WebSocket) -> None:
        """Remove a connection"""
        if user_id in self.active_connections:
            self.active_connections[user_id].discard(websocket)
            if len(self.active_connections[user_id]) == 0:
                del self.active_connections[user_id]
        logger.info(f"User {user_id} disconnected")

    async def broadcast_to_user(
        self,
        user_id: int,
        event: WebSocketEvent
    ) -> int:
        """
        Broadcast event to all connections for a user.
        
        Returns number of connections that received the event.
        """
        if user_id not in self.active_connections:
            return 0

        payload = {
            "event_type": event.event_type,
            "timestamp": event.timestamp.isoformat(),
            "user_id": event.user_id,
            "data": event.data
        }

        count = 0
        dead_connections = []

        for connection in self.active_connections[user_id]:
            try:
                await connection.send_json(payload)
                count += 1
            except Exception as e:
                logger.error(f"Error broadcasting to connection: {str(e)}")
                dead_connections.append(connection)

        # Clean up dead connections
        for connection in dead_connections:
            await self.disconnect(user_id, connection)

        return count


# Global connection manager
manager = ConnectionManager()


async def get_current_user_websocket(
    token: str = Query(...),
    db: Session = Depends(get_db)
) -> User:
    """
    Validate JWT token from query parameter and get user.
    
    WebSocket auth uses JWT as query parameter:
    ws://localhost:8000/ws?token=eyJhbGc...
    """
    try:
        payload = decode_token(token)
        user = db.query(User).filter(User.id == int(payload["sub"])).first()
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        return user
    except Exception as e:
        logger.error(f"WebSocket auth error: {str(e)}")
        raise HTTPException(status_code=401, detail="Invalid token")


async def websocket_endpoint(
    websocket,
    token: str = Query(...),
    db: Session = Depends(get_db)
) -> None:
    """
    WebSocket endpoint: ws://localhost:8000/ws?token=JWT
    
    Accepts connections, validates JWT, broadcasts events.
    
    Events:
    - new_comment: {post_id, author, content, toxicity_score}
    - new_message: {conversation_id, sender, content, toxicity_score}
    - new_alert: {alert_id, alert_type, severity, content_preview}
    - emergency_triggered: {incident_type, severity_score, violator}
    """
    try:
        # Validate user
        user = await get_current_user_websocket(token=token, db=db)

        # Connect
        await manager.connect(user.id, websocket)

        try:
            # Listen for messages (client can send ping/keepalive)
            while True:
                data = await websocket.receive_text()
                # In production, could use client messages for subscriptions, etc.
                # For now, just echo that we're alive
                await websocket.send_json({"status": "connected"})

        except WebSocketDisconnect:
            await manager.disconnect(user.id, websocket)
            logger.info(f"WebSocket disconnect for user {user.id}")

    except HTTPException:
        await websocket.close(code=1008, reason="Unauthorized")
    except Exception as e:
        logger.error(f"WebSocket error: {str(e)}")
        try:
            await websocket.close(code=1011, reason="Server error")
        except:
            pass


# Helper functions for services to broadcast events

async def broadcast_new_comment(
    user_id: int,
    post_id: int,
    author: str,
    content: str,
    toxicity_score: float
) -> None:
    """Broadcast new comment event"""
    event = WebSocketEvent(
        event_type="new_comment",
        timestamp=datetime.utcnow(),
        user_id=user_id,
        data={
            "post_id": post_id,
            "author": author,
            "content": content[:100],  # Preview
            "toxicity_score": toxicity_score
        }
    )
    await manager.broadcast_to_user(user_id, event)


async def broadcast_new_message(
    user_id: int,
    conversation_id: int,
    sender: str,
    content: str,
    toxicity_score: float
) -> None:
    """Broadcast new message event"""
    event = WebSocketEvent(
        event_type="new_message",
        timestamp=datetime.utcnow(),
        user_id=user_id,
        data={
            "conversation_id": conversation_id,
            "sender": sender,
            "content": content[:100],  # Preview
            "toxicity_score": toxicity_score
        }
    )
    await manager.broadcast_to_user(user_id, event)


async def broadcast_new_alert(
    user_id: int,
    alert_id: int,
    alert_type: str,
    severity: str,
    content_preview: str
) -> None:
    """Broadcast new alert event"""
    event = WebSocketEvent(
        event_type="new_alert",
        timestamp=datetime.utcnow(),
        user_id=user_id,
        data={
            "alert_id": alert_id,
            "alert_type": alert_type,
            "severity": severity,
            "content_preview": content_preview[:100]
        }
    )
    await manager.broadcast_to_user(user_id, event)


async def broadcast_emergency(
    user_id: int,
    incident_type: str,
    severity_score: float,
    violator: str,
    violation_count: int
) -> None:
    """Broadcast emergency triggered event"""
    event = WebSocketEvent(
        event_type="emergency_triggered",
        timestamp=datetime.utcnow(),
        user_id=user_id,
        data={
            "incident_type": incident_type,
            "severity_score": severity_score,
            "violator": violator,
            "violation_count": violation_count
        }
    )
    await manager.broadcast_to_user(user_id, event)
