"use client";
import { useEffect, useState } from "react";
import { alertApi } from "@/services/api";
import { Bell, ShieldAlert, CheckCircle, RefreshCw, ChevronLeft, ChevronRight, Filter } from "lucide-react";

export default function AlertsPage() {
  const [alerts, setAlerts] = useState<any[]>([]);
  const [total, setTotal] = useState(0);
  const [unreadCount, setUnreadCount] = useState(0);
  const [loading, setLoading] = useState(true);
  
  // Filters and Pagination
  const [page, setPage] = useState(1);
  const [limit] = useState(10);
  const [severityFilter, setSeverityFilter] = useState<string>("");
  const [statusFilter, setStatusFilter] = useState<string>("");

  const fetchAlerts = async () => {
    setLoading(true);
    try {
      const params: any = {
        page,
        limit
      };
      if (severityFilter) params.severity = severityFilter;
      if (statusFilter) params.status = statusFilter;

      const res = await alertApi.list(params);
      setAlerts(res.data.data.alerts);
      setTotal(res.data.data.total);
      setUnreadCount(res.data.data.unread_count);
    } catch (err) {
      console.error("Failed to load alerts:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAlerts();
  }, [page, severityFilter, statusFilter]);

  const handleAcknowledge = async (id: number) => {
    try {
      await alertApi.acknowledge(id);
      fetchAlerts();
    } catch (err) {
      alert("Failed to acknowledge alert");
    }
  };

  const totalPages = Math.ceil(total / limit) || 1;

  return (
    <div className="space-y-8 max-w-7xl mx-auto">
      {/* Heading */}
      <div className="flex justify-between items-center border-b border-[hsl(var(--border))] pb-6">
        <div>
          <h1 className="text-3xl font-bold text-white tracking-tight">Security Alerts</h1>
          <p className="text-[hsl(var(--muted-foreground))] text-sm mt-1">Audit log of system alerts and automated security logs.</p>
        </div>
        <button onClick={fetchAlerts}
          className="flex items-center gap-2 bg-[hsl(var(--muted))] border border-[hsl(var(--border))] hover:bg-white/5 text-white text-sm px-4 py-2 rounded-lg transition-all">
          <RefreshCw className="w-4 h-4" /> Refresh
        </button>
      </div>

      {/* Alert Stats */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="p-6 rounded-2xl border border-[hsl(var(--border))] bg-[hsl(var(--card))] flex items-center gap-4">
          <div className="p-3 rounded-lg bg-blue-500/10 text-blue-400">
            <Bell className="w-6 h-6" />
          </div>
          <div>
            <span className="text-2xl font-bold text-white">{total}</span>
            <p className="text-[hsl(var(--muted-foreground))] text-xs mt-1">Total Logs Filed</p>
          </div>
        </div>
        <div className="p-6 rounded-2xl border border-[hsl(var(--border))] bg-[hsl(var(--card))] flex items-center gap-4">
          <div className="p-3 rounded-lg bg-red-500/10 text-red-400">
            <ShieldAlert className="w-6 h-6" />
          </div>
          <div>
            <span className="text-2xl font-bold text-white">{unreadCount}</span>
            <p className="text-[hsl(var(--muted-foreground))] text-xs mt-1">Pending Threat Reviews</p>
          </div>
        </div>
      </div>

      {/* Filter and Content Card */}
      <div className="p-6 rounded-2xl border border-[hsl(var(--border))] bg-[hsl(var(--card))]">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-6 border-b border-[hsl(var(--border))] pb-4">
          <div className="flex items-center gap-2 text-white font-medium">
            <Filter className="w-4 h-4 text-cyan-400" /> Filter Controls
          </div>
          <div className="flex flex-wrap gap-4 text-sm">
            <select value={severityFilter} onChange={e => { setSeverityFilter(e.target.value); setPage(1); }}
              className="bg-[hsl(var(--muted))] border border-[hsl(var(--border))] text-white rounded-lg px-3 py-1.5 focus:outline-none focus:border-cyan-500">
              <option value="">All Severities</option>
              <option value="safe">Safe</option>
              <option value="moderate">Moderate</option>
              <option value="high">High</option>
              <option value="critical">Critical</option>
            </select>
            <select value={statusFilter} onChange={e => { setStatusFilter(e.target.value); setPage(1); }}
              className="bg-[hsl(var(--muted))] border border-[hsl(var(--border))] text-white rounded-lg px-3 py-1.5 focus:outline-none focus:border-cyan-500">
              <option value="">All Statuses</option>
              <option value="unread">Unread</option>
              <option value="read">Read</option>
              <option value="acknowledged">Acknowledged</option>
            </select>
          </div>
        </div>

        {loading ? (
          <div className="flex items-center justify-center py-20 text-[hsl(var(--muted-foreground))]">
            <RefreshCw className="w-6 h-6 animate-spin mr-2" /> Fetching alerts...
          </div>
        ) : alerts.length === 0 ? (
          <p className="text-[hsl(var(--muted-foreground))] text-sm italic text-center py-10">No alerts found matching filter criteria.</p>
        ) : (
          <div className="space-y-4">
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="border-b border-[hsl(var(--border))] text-xs text-[hsl(var(--muted-foreground))] uppercase font-semibold">
                    <th className="pb-3">Incident Type</th>
                    <th className="pb-3">Severity</th>
                    <th className="pb-3">Flagged Content</th>
                    <th className="pb-3">Status</th>
                    <th className="pb-3">Incident Time</th>
                    <th className="pb-3 text-right">Actions</th>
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
                      <td className="py-4 text-[hsl(var(--muted-foreground))] max-w-sm truncate">{alert.content_preview}</td>
                      <td className="py-4">
                        <span className={`px-2 py-0.5 text-xs font-semibold rounded-full capitalize
                          ${alert.status === "unread" ? "bg-red-500/10 text-red-400" :
                            alert.status === "read" ? "bg-zinc-500/10 text-zinc-400" :
                            "bg-emerald-500/10 text-emerald-400"}`}>
                          {alert.status}
                        </span>
                      </td>
                      <td className="py-4 text-xs text-[hsl(var(--muted-foreground))]">
                        {new Date(alert.created_at).toLocaleString()}
                      </td>
                      <td className="py-4 text-right">
                        {alert.status === "unread" && (
                          <button onClick={() => handleAcknowledge(alert.id)}
                            className="text-xs bg-cyan-500/10 hover:bg-cyan-500/20 text-cyan-400 border border-cyan-500/20 px-2.5 py-1 rounded transition-colors flex items-center gap-1.5 ml-auto">
                            <CheckCircle className="w-3.5 h-3.5" /> Acknowledge
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Pagination controls */}
            <div className="flex items-center justify-between border-t border-[hsl(var(--border))] pt-4 text-xs text-[hsl(var(--muted-foreground))]">
              <span>Showing Page {page} of {totalPages} ({total} total logs)</span>
              <div className="flex gap-2">
                <button onClick={() => setPage(p => Math.max(p - 1, 1))} disabled={page === 1}
                  className="p-1.5 bg-[hsl(var(--muted))] border border-[hsl(var(--border))] rounded hover:bg-white/5 transition-colors disabled:opacity-30">
                  <ChevronLeft className="w-4 h-4" />
                </button>
                <button onClick={() => setPage(p => Math.min(p + 1, totalPages))} disabled={page === totalPages}
                  className="p-1.5 bg-[hsl(var(--muted))] border border-[hsl(var(--border))] rounded hover:bg-white/5 transition-colors disabled:opacity-30">
                  <ChevronRight className="w-4 h-4" />
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
