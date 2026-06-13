"use client";
import { useEffect, useState } from "react";
import Cookies from "js-cookie";
import { monitorApi, alertApi, analyticsApi } from "@/services/api";
import { useWebSocket } from "@/hooks/useWebSocket";
import {
  Bell, AlertTriangle, MessageSquare, Users, Activity,
  Play, Square, Shield, RefreshCw, Terminal
} from "lucide-react";

export default function OverviewPage() {
  const [token, setToken] = useState<string | null>(null);
  const [overview, setOverview] = useState<any>({
    total_alerts: 0,
    critical_alerts: 0,
    total_violations: 0,
    critical_violations: 0,
    high_risk_conversations: 0,
    critical_offenders: 0,
    average_toxicity: 0,
    monitored_accounts: 0
  });

  const [monUsername, setMonUsername] = useState("");
  const [monPassword, setMonPassword] = useState("");
  const [monStatus, setMonStatus] = useState<any>({
    monitoring_status: "stopped",
    session_started_at: null,
    elapsed_minutes: null
  });

  const [alerts, setAlerts] = useState<any[]>([]);
  const [liveEvents, setLiveEvents] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [statusLoading, setStatusLoading] = useState(false);

  useEffect(() => {
    const t = Cookies.get("token") || null;
    setToken(t);
  }, []);

  const { isConnected, subscribe } = useWebSocket(token);

  // Subscribe to real-time events
  useEffect(() => {
    if (!isConnected) return;

    const unsubComment = subscribe("new_comment", (data) => {
      setLiveEvents(prev => [{ type: "Comment", data }, ...prev].slice(0, 20));
      refreshData();
    });

    const unsubMessage = subscribe("new_message", (data) => {
      setLiveEvents(prev => [{ type: "Message", data }, ...prev].slice(0, 20));
      refreshData();
    });

    const unsubAlert = subscribe("new_alert", (data) => {
      setLiveEvents(prev => [{ type: "Alert", data }, ...prev].slice(0, 20));
      refreshData();
    });

    const unsubEmergency = subscribe("emergency_triggered", (data) => {
      setLiveEvents(prev => [{ type: "Emergency", data }, ...prev].slice(0, 20));
      refreshData();
    });

    return () => {
      unsubComment();
      unsubMessage();
      unsubAlert();
      unsubEmergency();
    };
  }, [isConnected, subscribe]);

  const refreshData = async () => {
    try {
      const overRes = await analyticsApi.overview();
      setOverview(overRes.data.data);

      const alertRes = await alertApi.list();
      setAlerts(alertRes.data.data.alerts.slice(0, 5));
    } catch (err) {
      console.error("Error refreshing dashboard stats:", err);
    }
  };

  useEffect(() => {
    if (token) {
      refreshData();
      // Load stored status
      const savedUser = localStorage.getItem("mon_username");
      if (savedUser) {
        setMonUsername(savedUser);
        fetchStatus(savedUser);
      }
    }
  }, [token]);

  const fetchStatus = async (username: string) => {
    if (!username) return;
    setStatusLoading(true);
    try {
      const res = await monitorApi.status(username);
      setMonStatus(res.data.data);
    } catch (err) {
      console.error("Failed to fetch status:", err);
    } finally {
      setStatusLoading(false);
    }
  };

  const handleStart = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!monUsername || !monPassword) return;
    setLoading(true);
    try {
      const res = await monitorApi.start({
        account_username: monUsername,
        password: monPassword
      });
      setMonStatus(res.data.data);
      localStorage.setItem("mon_username", monUsername);
      refreshData();
    } catch (err) {
      alert("Failed to start monitoring session");
    } finally {
      setLoading(false);
    }
  };

  const handleStop = async () => {
    if (!monUsername) return;
    setLoading(true);
    try {
      await monitorApi.stop({
        account_username: monUsername,
        password: monPassword || "dummy_pass"
      });
      setMonStatus({
        monitoring_status: "stopped",
        session_started_at: null,
        elapsed_minutes: null
      });
      refreshData();
    } catch (err) {
      alert("Failed to stop monitoring session");
    } finally {
      setLoading(false);
    }
  };

  const kpis = [
    { label: "Total Alerts", value: overview.total_alerts, icon: Bell, color: "text-blue-400 bg-blue-500/10 border-blue-500/20" },
    { label: "Critical Incidents", value: overview.critical_alerts, icon: AlertTriangle, color: "text-red-400 bg-red-500/10 border-red-500/20" },
    { label: "High Risk Conversations", value: overview.high_risk_conversations, icon: MessageSquare, color: "text-amber-400 bg-amber-500/10 border-amber-500/20" },
    { label: "Repeat Offenders", value: overview.critical_offenders, icon: Users, color: "text-purple-400 bg-purple-500/10 border-purple-500/20" },
    { label: "Average Toxicity", value: `${Math.round(overview.average_toxicity * 100)}%`, icon: Activity, color: "text-emerald-400 bg-emerald-500/10 border-emerald-500/20" }
  ];

  return (
    <div className="space-y-8 max-w-7xl mx-auto">
      {/* Top Banner */}
      <div className="flex justify-between items-center border-b border-[hsl(var(--border))] pb-6">
        <div>
          <h1 className="text-3xl font-bold text-white tracking-tight">Overview</h1>
          <p className="text-[hsl(var(--muted-foreground))] text-sm mt-1">Real-time status monitoring and security controls.</p>
        </div>
        <button onClick={refreshData}
          className="flex items-center gap-2 bg-[hsl(var(--muted))] border border-[hsl(var(--border))] hover:bg-white/5 text-white text-sm px-4 py-2 rounded-lg transition-all">
          <RefreshCw className="w-4 h-4" /> Refresh
        </button>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4">
        {kpis.map((kpi) => {
          const Icon = kpi.icon;
          return (
            <div key={kpi.label} className={`p-6 rounded-2xl border bg-[hsl(var(--card))] ${kpi.color} transition-transform hover:-translate-y-1 duration-200`}>
              <div className="flex justify-between items-start">
                <span className="text-2xl font-bold text-white">{kpi.value}</span>
                <Icon className="w-5 h-5 opacity-80" />
              </div>
              <p className="text-[hsl(var(--muted-foreground))] text-xs font-medium mt-2">{kpi.label}</p>
            </div>
          );
        })}
      </div>

      {/* Main Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Scraper / Monitor Control Card */}
        <div className="lg:col-span-1 p-6 rounded-2xl border border-[hsl(var(--border))] bg-[hsl(var(--card))] flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-6 border-b border-[hsl(var(--border))] pb-4">
              <h2 className="text-white font-semibold text-lg flex items-center gap-2">
                <Shield className="w-5 h-5 text-cyan-400" /> Monitor Control
              </h2>
              <span className={`px-2.5 py-1 text-xs font-semibold rounded-full flex items-center gap-1.5
                ${monStatus.monitoring_status === "running"
                  ? "bg-emerald-500/10 text-emerald-400"
                  : "bg-red-500/10 text-red-400"}`}>
                <span className={`w-1.5 h-1.5 rounded-full ${monStatus.monitoring_status === "running" ? "bg-emerald-400 animate-pulse" : "bg-red-400"}`} />
                {monStatus.monitoring_status === "running" ? "Running" : "Stopped"}
              </span>
            </div>

            {monStatus.monitoring_status === "stopped" ? (
              <form onSubmit={handleStart} className="space-y-4">
                <div>
                  <label className="text-xs text-[hsl(var(--muted-foreground))] mb-1.5 block">Instagram Username</label>
                  <input type="text" value={monUsername} onChange={e => setMonUsername(e.target.value)}
                    className="w-full bg-[hsl(var(--muted))] border border-[hsl(var(--border))] text-white text-sm rounded-lg px-4 py-2.5 focus:outline-none focus:border-cyan-500"
                    placeholder="e.g. janesmith_secure" required />
                </div>
                <div>
                  <label className="text-xs text-[hsl(var(--muted-foreground))] mb-1.5 block">Account Password</label>
                  <input type="password" value={monPassword} onChange={e => setMonPassword(e.target.value)}
                    className="w-full bg-[hsl(var(--muted))] border border-[hsl(var(--border))] text-white text-sm rounded-lg px-4 py-2.5 focus:outline-none focus:border-cyan-500"
                    placeholder="••••••••" required />
                </div>
                <button type="submit" disabled={loading}
                  className="w-full bg-cyan-500 hover:bg-cyan-400 text-black font-semibold py-2.5 rounded-lg text-sm transition-colors flex items-center justify-center gap-2 disabled:opacity-50">
                  <Play className="w-4 h-4 fill-black" /> Start Monitoring
                </button>
              </form>
            ) : (
              <div className="space-y-6">
                <div className="space-y-3 bg-[hsl(var(--muted))] p-4 rounded-xl border border-[hsl(var(--border))]">
                  <div className="flex justify-between text-xs">
                    <span className="text-[hsl(var(--muted-foreground))]">Monitored Account:</span>
                    <span className="text-white font-medium">@{monUsername}</span>
                  </div>
                  <div className="flex justify-between text-xs">
                    <span className="text-[hsl(var(--muted-foreground))]">Started:</span>
                    <span className="text-white font-medium">
                      {monStatus.session_started_at ? new Date(monStatus.session_started_at).toLocaleTimeString() : "-"}
                    </span>
                  </div>
                  <div className="flex justify-between text-xs">
                    <span className="text-[hsl(var(--muted-foreground))]">Active Duration:</span>
                    <span className="text-white font-medium">{monStatus.elapsed_minutes ?? 0} mins</span>
                  </div>
                </div>
                <button onClick={handleStop} disabled={loading}
                  className="w-full bg-red-600 hover:bg-red-500 text-white font-semibold py-2.5 rounded-lg text-sm transition-colors flex items-center justify-center gap-2 disabled:opacity-50">
                  <Square className="w-4 h-4 fill-white text-white" /> Stop Monitoring
                </button>
              </div>
            )}
          </div>
          
          <div className="border-t border-[hsl(var(--border))] pt-4 mt-6 flex justify-between items-center text-xs text-[hsl(var(--muted-foreground))]">
            <span>WebSocket Status:</span>
            <span className={`font-semibold ${isConnected ? "text-cyan-400" : "text-amber-500"}`}>
              {isConnected ? "Connected" : "Disconnected"}
            </span>
          </div>
        </div>

        {/* Live Event Console Logger */}
        <div className="lg:col-span-2 p-6 rounded-2xl border border-[hsl(var(--border))] bg-[hsl(var(--card))] flex flex-col">
          <h2 className="text-white font-semibold text-lg flex items-center gap-2 mb-4 border-b border-[hsl(var(--border))] pb-4">
            <Terminal className="w-5 h-5 text-cyan-400" /> Live Pipeline Console
          </h2>
          <div className="bg-black/40 border border-[hsl(var(--border))] font-mono text-[11px] rounded-xl p-4 flex-1 h-[240px] overflow-y-auto space-y-2.5 text-zinc-300">
            {liveEvents.length === 0 ? (
              <p className="text-zinc-500 italic">No events received. Start monitoring to log live threat detections...</p>
            ) : (
              liveEvents.map((evt, idx) => {
                const timeStr = new Date().toLocaleTimeString();
                let logMsg = "";
                let colorClass = "text-zinc-400";
                
                if (evt.type === "Comment") {
                  logMsg = `[Comment] Scraped new comment by @${evt.data.author}: "${evt.data.content}" (Toxicity: ${evt.data.toxicity_score})`;
                  colorClass = evt.data.toxicity_score > 0.5 ? "text-amber-400" : "text-zinc-400";
                } else if (evt.type === "Message") {
                  logMsg = `[DM Message] Received message from @${evt.data.sender}: "${evt.data.content}" (Toxicity: ${evt.data.toxicity_score})`;
                  colorClass = evt.data.toxicity_score > 0.5 ? "text-amber-400" : "text-zinc-400";
                } else if (evt.type === "Alert") {
                  logMsg = `[Alert Triggered] Severity level [${evt.data.severity.toUpperCase()}] type "${evt.data.alert_type}": "${evt.data.content_preview}"`;
                  colorClass = evt.data.severity === "critical" ? "text-red-500 font-bold" : "text-yellow-400";
                } else if (evt.type === "Emergency") {
                  logMsg = `[EMERGENCY ESCALATION] email notification sent for repeat harassment by @${evt.data.violator} (Incident: ${evt.data.incident_type}, Score: ${evt.data.severity_score})`;
                  colorClass = "text-red-400 font-extrabold animate-pulse";
                }

                return (
                  <div key={idx} className={`border-b border-white/5 pb-1 ${colorClass}`}>
                    <span className="text-cyan-500 font-semibold">[{timeStr}]</span> {logMsg}
                  </div>
                );
              })
            )}
          </div>
        </div>
      </div>

      {/* Recent Alerts Section */}
      <div className="p-6 rounded-2xl border border-[hsl(var(--border))] bg-[hsl(var(--card))]">
        <h2 className="text-white font-semibold text-lg mb-6 flex items-center gap-2">
          <Bell className="w-5 h-5 text-cyan-400" /> Recent Security Alerts
        </h2>
        {alerts.length === 0 ? (
          <p className="text-[hsl(var(--muted-foreground))] text-sm italic">No recent alerts triggered.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-[hsl(var(--border))] text-xs text-[hsl(var(--muted-foreground))] uppercase font-semibold">
                  <th className="pb-3">Alert Type</th>
                  <th className="pb-3">Severity</th>
                  <th className="pb-3">Content Preview</th>
                  <th className="pb-3">Status</th>
                  <th className="pb-3 text-right">Time</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[hsl(var(--border))] text-sm">
                {alerts.map((alert) => (
                  <tr key={alert.id} className="hover:bg-white/5 transition-colors">
                    <td className="py-4 text-white font-medium capitalize">{alert.alert_type.replace(/_/g, " ")}</td>
                    <td className="py-4">
                      <span className={`px-2 py-0.5 text-xs font-semibold rounded-full capitalize
                        ${alert.severity === "critical" ? "bg-red-500/10 text-red-400" :
                          alert.severity === "high" ? "bg-amber-500/10 text-amber-400" :
                          alert.severity === "moderate" ? "bg-yellow-500/10 text-yellow-400" :
                          "bg-zinc-500/10 text-zinc-400"}`}>
                        {alert.severity}
                      </span>
                    </td>
                    <td className="py-4 text-[hsl(var(--muted-foreground))] max-w-xs truncate">{alert.content_preview}</td>
                    <td className="py-4 capitalize text-xs">{alert.status}</td>
                    <td className="py-4 text-right text-xs text-[hsl(var(--muted-foreground))]">
                      {new Date(alert.created_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
