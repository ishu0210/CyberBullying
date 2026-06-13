"use client";
import { useEffect, useState } from "react";
import { monitorApi, alertApi, analyticsApi } from "@/services/api";
import { Users, ShieldAlert, ShieldX, RefreshCw, Star, Calendar, Flag } from "lucide-react";

export default function OffendersPage() {
  const [offenders, setOffenders] = useState<any[]>([]);
  const [criticalCount, setCriticalCount] = useState(0);
  const [loading, setLoading] = useState(true);
  const [selectedOffender, setSelectedOffender] = useState<any>(null);

  const fetchOffenders = async () => {
    setLoading(true);
    try {
      // We will make call to /api/offenders
      // Wait, let's verify if api.ts has offenderApi or if we need to call it manually.
      // In api.ts we didn't add offenderApi, but wait! We can fetch it via api.get("/offenders")
      // Let's check `api.ts`: wait, we didn't export offenderApi, let's export it or fetch it manually.
      // Wait! Let's check api.ts lines:
      // Oh! In `api.ts` we have:
      // `export const analyticsApi = { overview, trends }`
      // Wait, let's add `offenderApi` or call `api.get("/offenders")` using `api` directly!
      // In `api.ts`, we did NOT define `offenderApi` but wait, in `api.ts` we export default `api`.
      // So we can import `api` and call `api.get("/offenders")`! That's extremely easy. Let's do that!
      const res = await (await import("@/services/api")).default.get("/offenders");
      setOffenders(res.data.data.offenders);
      setCriticalCount(res.data.data.critical_count);
    } catch (err) {
      console.error("Failed to load offenders leaderboard:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchOffenders();
  }, []);

  return (
    <div className="space-y-8 max-w-7xl mx-auto">
      {/* Heading */}
      <div className="flex justify-between items-center border-b border-[hsl(var(--border))] pb-6">
        <div>
          <h1 className="text-3xl font-bold text-white tracking-tight">Offender Database</h1>
          <p className="text-[hsl(var(--muted-foreground))] text-sm mt-1">Leaderboard of repeat violators and threat classification log.</p>
        </div>
        <button onClick={fetchOffenders}
          className="flex items-center gap-2 bg-[hsl(var(--muted))] border border-[hsl(var(--border))] hover:bg-white/5 text-white text-sm px-4 py-2 rounded-lg transition-all">
          <RefreshCw className="w-4 h-4" /> Refresh
        </button>
      </div>

      {/* Offenders Stats */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="p-6 rounded-2xl border border-[hsl(var(--border))] bg-[hsl(var(--card))] flex items-center gap-4">
          <div className="p-3 rounded-lg bg-blue-500/10 text-blue-400">
            <Users className="w-6 h-6" />
          </div>
          <div>
            <span className="text-2xl font-bold text-white">{offenders.length}</span>
            <p className="text-[hsl(var(--muted-foreground))] text-xs mt-1">Monitored Violators</p>
          </div>
        </div>
        <div className="p-6 rounded-2xl border border-[hsl(var(--border))] bg-[hsl(var(--card))] flex items-center gap-4">
          <div className="p-3 rounded-lg bg-red-500/10 text-red-400">
            <ShieldAlert className="w-6 h-6" />
          </div>
          <div>
            <span className="text-2xl font-bold text-white">{criticalCount}</span>
            <p className="text-[hsl(var(--muted-foreground))] text-xs mt-1">Critical Repeat Offenders</p>
          </div>
        </div>
      </div>

      {/* Main Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Offenders Table */}
        <div className="lg:col-span-2 p-6 rounded-2xl border border-[hsl(var(--border))] bg-[hsl(var(--card))]">
          <h2 className="text-white font-semibold text-lg mb-6 flex items-center gap-2">
            <ShieldX className="w-5 h-5 text-cyan-400" /> Violator Leaderboard
          </h2>
          {loading ? (
            <div className="flex items-center justify-center py-20 text-[hsl(var(--muted-foreground))]">
              <RefreshCw className="w-6 h-6 animate-spin mr-2" /> Loading offenders...
            </div>
          ) : offenders.length === 0 ? (
            <p className="text-[hsl(var(--muted-foreground))] text-sm italic py-10 text-center">No repeat offenders detected.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="border-b border-[hsl(var(--border))] text-xs text-[hsl(var(--muted-foreground))] uppercase font-semibold">
                    <th className="pb-3">User</th>
                    <th className="pb-3">Violations</th>
                    <th className="pb-3">Threat status</th>
                    <th className="pb-3 text-right">Offender Level</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[hsl(var(--border))] text-sm">
                  {offenders.map((offender) => (
                    <tr key={offender.user_identifier}
                      onClick={() => setSelectedOffender(offender)}
                      className={`hover:bg-white/5 transition-colors cursor-pointer
                        ${selectedOffender?.user_identifier === offender.user_identifier ? "bg-white/5" : ""}`}>
                      <td className="py-4 text-white font-semibold">@{offender.user_identifier}</td>
                      <td className="py-4 text-white">{offender.total_violations}</td>
                      <td className="py-4">
                        {offender.is_active_threat ? (
                          <span className="text-xs text-red-400 font-bold bg-red-500/10 px-2 py-0.5 rounded-full flex items-center gap-1 w-fit">
                            <span className="w-1.5 h-1.5 rounded-full bg-red-400 animate-pulse" /> Active Threat
                          </span>
                        ) : (
                          <span className="text-xs text-zinc-400 bg-zinc-500/10 px-2 py-0.5 rounded-full w-fit block">
                            Stable
                          </span>
                        )}
                      </td>
                      <td className="py-4 text-right">
                        <span className={`px-2.5 py-1 text-xs font-semibold rounded-full capitalize
                          ${offender.offender_level === "critical" ? "bg-red-500/10 text-red-400" :
                            offender.offender_level === "high" ? "bg-amber-500/10 text-amber-400" :
                            offender.offender_level === "medium" ? "bg-yellow-500/10 text-yellow-400" :
                            "bg-zinc-500/10 text-zinc-400"}`}>
                          {offender.offender_level}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Selected Offender Details */}
        <div className="lg:col-span-1 p-6 rounded-2xl border border-[hsl(var(--border))] bg-[hsl(var(--card))]">
          {selectedOffender ? (
            <div className="space-y-6">
              <div className="border-b border-[hsl(var(--border))] pb-4">
                <h3 className="text-white font-bold text-lg">@{selectedOffender.user_identifier}</h3>
                <p className="text-[hsl(var(--muted-foreground))] text-xs mt-0.5">Offender Audit File</p>
              </div>

              <div className="space-y-4">
                <div className="flex justify-between items-center text-xs">
                  <span className="text-[hsl(var(--muted-foreground))] flex items-center gap-1.5"><Flag className="w-4 h-4" /> Total Violations:</span>
                  <span className="text-white font-bold">{selectedOffender.total_violations}</span>
                </div>
                <div className="flex justify-between items-center text-xs">
                  <span className="text-[hsl(var(--muted-foreground))] flex items-center gap-1.5"><Calendar className="w-4 h-4" /> Last Incident:</span>
                  <span className="text-white font-medium">
                    {selectedOffender.last_violation_at ? new Date(selectedOffender.last_violation_at).toLocaleDateString() : "-"}
                  </span>
                </div>
                <div className="flex justify-between items-center text-xs">
                  <span className="text-[hsl(var(--muted-foreground))] flex items-center gap-1.5"><Star className="w-4 h-4" /> Peak Severity Score:</span>
                  <span className="text-white font-bold">{Math.round(selectedOffender.worst_incident_severity)} / 100</span>
                </div>
              </div>

              <div className="border-t border-[hsl(var(--border))] pt-4">
                <span className="text-xs text-[hsl(var(--muted-foreground))] block mb-3 font-semibold">Violation Breakdown</span>
                {Object.keys(selectedOffender.violation_types || {}).length === 0 ? (
                  <p className="text-xs text-[hsl(var(--muted-foreground))] italic">No violation breakdown available.</p>
                ) : (
                  <div className="space-y-2">
                    {Object.entries(selectedOffender.violation_types).map(([type, count]: [string, any]) => (
                      <div key={type} className="flex justify-between items-center text-xs">
                        <span className="text-[hsl(var(--muted-foreground))] capitalize">{type.replace(/_/g, " ")}</span>
                        <span className="bg-zinc-800 text-zinc-300 font-semibold px-2 py-0.5 rounded">{count}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ) : (
            <div className="h-full flex flex-col items-center justify-center text-[hsl(var(--muted-foreground))] text-center py-20">
              <Users className="w-12 h-12 mb-4 text-cyan-500/20" />
              <p className="text-sm font-medium">Select a violator to view detailed threat profiles.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
