/**
 * CyberShield Frontend Types
 *
 * Complete type definitions for all API responses, models, and data structures.
 * All responses follow standard format: { success, message, data }
 */

// ============================================================================
// Auth Types
// ============================================================================

export interface User {
  id: number;
  name: string;
  email: string;
  instagram_username: string | null;
  emergency_contact_email: string | null;
}

export interface AuthResponse {
  success: boolean;
  message: string;
  data: {
    access_token: string;
    token_type: string;
  };
}

export interface ProfileResponse {
  success: boolean;
  message: string;
  data: User;
}

// ============================================================================
// Monitoring Types
// ============================================================================

export interface MonitorStartRequest {
  account_username: string;
  password: string;
}

export interface MonitorStartResponse {
  success: boolean;
  message: string;
  data: {
    account_username: string;
    monitoring_status: 'running' | 'stopped';
    session_started_at: string; // ISO datetime
  };
}

export interface MonitorStatusResponse {
  success: boolean;
  message: string;
  data: {
    account_username: string;
    monitoring_status: 'running' | 'stopped';
    session_started_at: string | null;
    elapsed_minutes: number | null;
    session_expires_at: string | null;
    posts_scraped: number;
    comments_collected: number;
    messages_collected: number;
  };
}

// ============================================================================
// Content Types
// ============================================================================

export interface Comment {
  id: number;
  post_id: number;
  author: string;
  content: string;
  timestamp: string;
}

export interface Message {
  id: number;
  conversation_id: number;
  sender: string;
  receiver: string;
  content: string;
  timestamp: string;
}

export interface Conversation {
  id: number;
  participant: string;
  risk_score: number; // 0-100
  message_count: number;
  flagged_count: number;
  messages?: Message[];
}

// ============================================================================
// Moderation & Severity Types
// ============================================================================

export type SeverityLevel = 'safe' | 'moderate' | 'high' | 'critical';

export interface ModerationResult {
  id: number;
  content_type: 'comment' | 'message';
  content_id: number;
  toxicity_score: number; // 0-1
  category: string; // harassment, hate_speech, threat, toxic, insult, profanity
  severity: SeverityLevel;
  confidence: number; // 0-1
  created_at: string;
}

export interface Violation {
  id: number;
  user_identifier: string; // Instagram username
  violation_type: string;
  severity: SeverityLevel;
  timestamp: string;
}

// ============================================================================
// Alert Types
// ============================================================================

export interface Alert {
  id: number;
  user_id: number;
  alert_type: string;
  severity: SeverityLevel;
  content_preview: string | null;
  status: 'unread' | 'read' | 'acknowledged';
  created_at: string;
}

export interface AlertsListResponse {
  success: boolean;
  message: string;
  data: {
    alerts: Alert[];
    total: number;
    unread_count: number;
  };
}

// ============================================================================
// Emergency Types
// ============================================================================

export interface EmergencyReport {
  id: number;
  user_id: number;
  risk_score: number; // 0-100
  severity: SeverityLevel;
  report_data: Record<string, any>;
  created_at: string;
}

export interface EmergencyReportsResponse {
  success: boolean;
  message: string;
  data: {
    reports: EmergencyReport[];
    total: number;
    critical_count: number;
  };
}

// ============================================================================
// Analytics Types
// ============================================================================

export interface AnalyticsOverview {
  total_alerts: number;
  critical_alerts: number;
  total_violations: number;
  critical_violations: number;
  high_risk_conversations: number;
  critical_offenders: number;
  average_toxicity: number; // 0-1
  monitored_accounts: number;
}

export interface AnalyticsOverviewResponse {
  success: boolean;
  message: string;
  data: AnalyticsOverview;
}

export interface TrendPoint {
  date: string; // YYYY-MM-DD
  value: number;
}

export interface CategoryCount {
  category: string;
  count: number;
  percentage: number;
}

export interface SeverityCount {
  severity: SeverityLevel;
  count: number;
  percentage: number;
}

export interface AnalyticsTrends {
  toxicity_trend: TrendPoint[]; // Last 30 days
  category_distribution: CategoryCount[];
  severity_distribution: SeverityCount[];
  top_violators: OffenderProfile[];
}

export interface AnalyticsTrendsResponse {
  success: boolean;
  message: string;
  data: AnalyticsTrends;
}

// ============================================================================
// Conversation Analytics
// ============================================================================

export interface ConversationMetrics {
  conversation_id: number;
  participant: string;
  total_messages: number;
  flagged_messages: number;
  flagged_percentage: number; // 0-100
  average_toxicity: number; // 0-1
  max_toxicity: number; // 0-1
  risk_score: number; // 0-100
  risk_level: 'safe' | 'moderate' | 'high' | 'critical';
  last_message_at: string | null;
}

export interface ConversationsListResponse {
  success: boolean;
  message: string;
  data: {
    conversations: ConversationMetrics[];
    total: number;
    high_risk_count: number;
  };
}

export interface ConversationDetailResponse {
  success: boolean;
  message: string;
  data: {
    metrics: ConversationMetrics;
    messages: Message[];
    moderation_results: ModerationResult[];
  };
}

// ============================================================================
// Offender Types
// ============================================================================

export interface OffenderProfile {
  user_identifier: string; // Instagram username
  total_violations: number;
  recent_violations: number; // Last 30 days
  offender_level: 'low' | 'medium' | 'high' | 'critical';
  average_severity: number; // 0-100
  worst_incident_severity: number; // 0-100
  last_violation_at: string | null;
  violation_types: Record<string, number>; // category -> count
  is_active_threat: boolean;
}

export interface OffendersListResponse {
  success: boolean;
  message: string;
  data: {
    offenders: OffenderProfile[];
    total: number;
    critical_count: number;
  };
}

// ============================================================================
// WebSocket Event Types
// ============================================================================

export interface WebSocketEvent<T = any> {
  event_type:
    | 'new_comment'
    | 'new_message'
    | 'new_alert'
    | 'emergency_triggered';
  timestamp: string;
  user_id: number;
  data: T;
}

export interface NewCommentEvent {
  post_id: number;
  author: string;
  content: string;
  toxicity_score: number;
}

export interface NewMessageEvent {
  conversation_id: number;
  sender: string;
  content: string;
  toxicity_score: number;
}

export interface NewAlertEvent {
  alert_id: number;
  alert_type: string;
  severity: SeverityLevel;
  content_preview: string;
}

export interface EmergencyTriggeredEvent {
  incident_type: string;
  severity_score: number; // 0-100
  violator: string; // Instagram username
  violation_count: number;
}

// ============================================================================
// API Error Response
// ============================================================================

export interface ApiError {
  success: false;
  message: string;
  data?: any;
}

// ============================================================================
// Pagination
// ============================================================================

export interface PaginationParams {
  page: number; // 1-based
  limit: number; // Items per page
  sort?: string; // Field to sort by
  order?: 'asc' | 'desc';
}

// ============================================================================
// Filter/Search Types
// ============================================================================

export interface AlertFilters {
  severity?: SeverityLevel[];
  status?: ('unread' | 'read' | 'acknowledged')[];
  dateRange?: {
    start: string; // ISO date
    end: string;
  };
}

export interface ConversationFilters {
  riskLevel?: ('safe' | 'moderate' | 'high' | 'critical')[];
  minToxicity?: number; // 0-1
  hasMessages?: boolean;
}

export interface OffenderFilters {
  offenderLevel?: ('low' | 'medium' | 'high' | 'critical')[];
  minViolations?: number;
  isActiveThreat?: boolean;
}
