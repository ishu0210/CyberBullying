import { useEffect, useState, useCallback, useRef } from 'react';
import { useRouter } from 'next/navigation';

/**
 * WebSocket event types matching backend
 */
interface WebSocketEventData {
  event_type: 'new_comment' | 'new_message' | 'new_alert' | 'emergency_triggered';
  timestamp: string;
  user_id: number;
  data: Record<string, any>;
}

interface NewCommentData {
  post_id: number;
  author: string;
  content: string;
  toxicity_score: number;
}

interface NewMessageData {
  conversation_id: number;
  sender: string;
  content: string;
  toxicity_score: number;
}

interface NewAlertData {
  alert_id: number;
  alert_type: string;
  severity: 'safe' | 'moderate' | 'high' | 'critical';
  content_preview: string;
}

interface EmergencyData {
  incident_type: string;
  severity_score: number;
  violator: string;
  violation_count: number;
}

/**
 * useWebSocket Hook
 *
 * Manages WebSocket connection to backend, handles reconnection,
 * dispatches events to listeners.
 *
 * Usage:
 * ```
 * const {
 *   isConnected,
 *   lastEvent,
 *   subscribe,
 *   unsubscribe
 * } = useWebSocket(token);
 *
 * useEffect(() => {
 *   const handleNewAlert = (data: NewAlertData) => {
 *     // Show notification
 *   };
 *   subscribe('new_alert', handleNewAlert);
 *   return () => unsubscribe('new_alert', handleNewAlert);
 * }, []);
 * ```
 */
export function useWebSocket(token: string | null) {
  const [isConnected, setIsConnected] = useState(false);
  const [lastEvent, setLastEvent] = useState<WebSocketEventData | null>(null);
  const [reconnectCount, setReconnectCount] = useState(0);
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null);
  const listenersRef = useRef<Map<string, Set<Function>>>(new Map());
  const router = useRouter();

  const subscribe = useCallback(
    (eventType: string, callback: (data: any) => void) => {
      if (!listenersRef.current.has(eventType)) {
        listenersRef.current.set(eventType, new Set());
      }
      listenersRef.current.get(eventType)?.add(callback);

      return () => {
        listenersRef.current.get(eventType)?.delete(callback);
      };
    },
    []
  );

  const unsubscribe = useCallback((eventType: string, callback: Function) => {
    listenersRef.current.get(eventType)?.delete(callback);
  }, []);

  const emit = useCallback((eventType: string, data: any) => {
    const callbacks = listenersRef.current.get(eventType);
    if (callbacks) {
      callbacks.forEach((cb) => {
        try {
          cb(data);
        } catch (error) {
          console.error(`Error in ${eventType} listener:`, error);
        }
      });
    }
  }, []);

  useEffect(() => {
    if (!token) {
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
      setIsConnected(false);
      return;
    }

    const connect = () => {
      try {
        const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${wsProtocol}//${window.location.host}/ws?token=${token}`;

        const ws = new WebSocket(wsUrl);

        ws.onopen = () => {
          console.log('✓ WebSocket connected');
          setIsConnected(true);
          setReconnectCount(0);
        };

        ws.onmessage = (event) => {
          try {
            const eventData: WebSocketEventData = JSON.parse(event.data);
            setLastEvent(eventData);

            // Emit to subscribers
            emit(eventData.event_type, eventData.data);

            // Handle special cases
            switch (eventData.event_type) {
              case 'emergency_triggered':
                // Auto-navigate to emergency center on critical alert
                const emergencyData = eventData.data as EmergencyData;
                if (emergencyData.severity_score >= 80) {
                  router.push('/dashboard/emergency');
                }
                break;
            }
          } catch (error) {
            console.error('Error parsing WebSocket message:', error);
          }
        };

        ws.onerror = (error) => {
          console.error('WebSocket error:', error);
          setIsConnected(false);
        };

        ws.onclose = () => {
          console.log('WebSocket disconnected, attempting to reconnect...');
          setIsConnected(false);
          wsRef.current = null;

          // Exponential backoff: 1s, 2s, 4s, 8s, max 30s
          const backoffMs = Math.min(
            1000 * Math.pow(2, Math.min(reconnectCount, 4)),
            30000
          );

          reconnectTimeoutRef.current = setTimeout(() => {
            setReconnectCount((prev) => prev + 1);
            connect();
          }, backoffMs);
        };

        wsRef.current = ws;
      } catch (error) {
        console.error('Error creating WebSocket:', error);
        setIsConnected(false);
      }
    };

    connect();

    return () => {
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
      }
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, [token, router, emit, reconnectCount]);

  return {
    isConnected,
    lastEvent,
    subscribe,
    unsubscribe,
    reconnectCount,
  };
}

/**
 * useWebSocketEvents Hook
 *
 * Convenience hook to subscribe to specific event types.
 *
 * Usage:
 * ```
 * const newAlerts = useWebSocketEvents(token, 'new_alert');
 * ```
 */
export function useWebSocketEvents(
  token: string | null,
  eventType: string
) {
  const { isConnected, subscribe } = useWebSocket(token);
  const [events, setEvents] = useState<any[]>([]);

  useEffect(() => {
    const unsubscribe = subscribe(eventType, (data) => {
      setEvents((prev) => [
        {
          ...data,
          id: Math.random(),
          timestamp: new Date().toISOString(),
        },
        ...prev,
      ].slice(0, 50)); // Keep last 50 events
    });

    return unsubscribe;
  }, [eventType, subscribe]);

  return { isConnected, events };
}
