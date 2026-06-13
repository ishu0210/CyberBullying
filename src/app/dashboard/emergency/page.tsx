"use client";
import { useEffect, useState } from "react";
import { Shield, ShieldAlert, RefreshCw, Mail, Calendar, AlertOctagon } from "lucide-react";

export default function EmergencyPage() {
  const [reports, setReports] = useState<any[]>([]);
  const [criticalCount, setCriticalCount] = useState(0);
  const [loading, setLoading] = useState(true);

  const fetchReports = async () => {
    setLoading(true);
    try {
      const res = await (await import("@/services/api")).default.get("/emergency");
      setReports(res.data.data.reports);
      setCriticalCount(res.data.data.critical_count);
    } catch (err) {
      console.error("Failed to load emergency reports:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchReports();
  }, []);

  return (
    <div className="space-y-8 max-w-7xl mx-auto">
      {/* Heading */}
      <div className="flex justify-between items-center border-b border-[hsl(var(--border))] pb-6">
        <div>
          <h1 className="text-3xl font-bold text-white tracking-tight flex items-center gap-3">
            <AlertOctagon className="w-8 h-8 text-red-500 animate-pulse" /> Emergency Control Center
          </h1>
          <p className="text-[hsl(var(--muted-foreground))] text-sm mt-1">Real-time incident response and automated alert dispatch records.</p>
        </div>
        <button onClick={fetchReports}
          className="flex items-center gap-2 bg-[hsl(var(--muted))] border border-[hsl(var(--border))] hover:bg-white/5 text-white text-sm px-4 py-2 rounded-lg transition-all">
          <RefreshCw className="w-4 h-4" /> Refresh
        </button>
      </div>

      {/* Emergency status banner */}
      <div className="bg-red-950/20 border border-red-500/20 rounded-2xl p-6 flex flex-col md:flex-row md:items-center justify-between gap-6">
        <div className="space-y-1">
          <h2 className="text-red-400 font-bold text-lg flex items-center gap-2">
            <ShieldAlert className="w-5 h-5 animate-pulse" /> Platform Protection Protocol Active
          </h2>
          <p className="text-zinc-400 text-sm">Critical threat levels automatically trigger immediate SMS and email dispatch warnings to emergency contacts.</p>
        </div>
        <div className="flex gap-4">
          <div className="bg-red-500/10 border border-red-500/20 px-4 py-3 rounded-xl text-center shrink-0">
            <span className="text-2xl font-bold text-red-400 block">{criticalCount}</span>
            <span className="text-red-300/60 text-[10px] uppercase font-bold tracking-wider">Critical Alerts</span>
          </div>
          <div className="bg-zinc-800 border border-zinc-700/30 px-4 py-3 rounded-xl text-center shrink-0">
            <span className="text-2xl font-bold text-zinc-300 block">{reports.length}</span>
            <span className="text-zinc-500 text-[10px] uppercase font-bold tracking-wider">Total Dispatches</span>
          </div>
        </div>
      </div>

      {/* Reports List */}
      <div className="p-6 rounded-2xl border border-[hsl(var(--border))] bg-[hsl(var(--card))]">
        <h2 className="text-white font-semibold text-lg mb-6 flex items-center gap-2 border-b border-[hsl(var(--border))] pb-4">
          <Mail className="w-5 h-5 text-cyan-400" /> Dispatch History Log
        </h2>

        {loading ? (
          <div className="flex items-center justify-center py-20 text-[hsl(var(--muted-foreground))]">
            <RefreshCw className="w-6 h-6 animate-spin mr-2" /> Fetching emergency dispatches...
          </div>
        ) : reports.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-16 text-[hsl(var(--muted-foreground))]">
            <Shield className="w-12 h-12 mb-4 text-emerald-500/20" />
            <p className="text-sm font-medium italic">No emergency dispatches recorded. System is secure.</p>
          </div>
        ) : (
          <div className="space-y-6">
            {reports.map((report) => (
              <div key={report.id} className="p-6 rounded-xl border border-red-500/20 bg-red-950/5 hover:bg-red-950/10 transition-colors flex flex-col md:flex-row md:items-center justify-between gap-6">
                <div className="space-y-3 flex-1 min-w-0">
                  <div className="flex flex-wrap items-center gap-3">
                    <span className="text-white font-bold text-base capitalize">
                      {report.report_data.incident_type} Escalation
                    </span>
                    <span className="bg-red-500/10 border border-red-500/30 text-red-400 font-bold text-xs px-2.5 py-0.5 rounded-full">
                      Severity: {report.severity.toUpperCase()} ({Math.round(report.risk_score)})
                    </span>
                  </div>
                  <div className="bg-black/30 border border-zinc-800 p-4 rounded-lg font-mono text-xs text-red-200/90 leading-relaxed break-words">
                    <span className="text-red-400 font-semibold block mb-1">Threat Text from @{report.report_data.violator}:</span>
                    "{report.report_data.content_preview}"
                  </div>
                </div>

                <div className="flex flex-col items-start md:items-end justify-between shrink-0 h-full gap-2">
                  <div className="flex items-center gap-1.5 text-xs text-emerald-400 font-bold bg-emerald-500/10 px-3 py-1.5 rounded-lg border border-emerald-500/20">
                    <Mail className="w-4 h-4" /> Alert Dispatched
                  </div>
                  <div className="flex items-center gap-1.5 text-xs text-zinc-500 font-medium">
                    <Calendar className="w-4 h-4" /> {new Date(report.created_at).toLocaleString()}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
