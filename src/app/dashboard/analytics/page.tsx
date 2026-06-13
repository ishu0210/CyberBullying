"use client";
import { useEffect, useState } from "react";
import { analyticsApi } from "@/services/api";
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, BarChart, Bar, Legend
} from "recharts";
import { BarChart3, PieChart as PieIcon, LineChart as LineIcon, Users, RefreshCw } from "lucide-react";

const COLORS = ["#06b6d4", "#f59e0b", "#ef4444", "#a855f7", "#10b981", "#6366f1"];

export default function AnalyticsPage() {
  const [trends, setTrends] = useState<any>({
    toxicity_trend: [],
    category_distribution: [],
    severity_distribution: [],
    top_violators: []
  });
  const [loading, setLoading] = useState(true);

  const fetchTrends = async () => {
    setLoading(true);
    try {
      const res = await analyticsApi.trends();
      setTrends(res.data.data);
    } catch (err) {
      console.error("Failed to load analytics trends:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTrends();
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full text-[hsl(var(--muted-foreground))]">
        <RefreshCw className="w-6 h-6 animate-spin mr-2" /> Loading analytics data...
      </div>
    );
  }

  // Pre-process category data for Recharts Pie
  const categoryData = trends.category_distribution.map((item: any) => ({
    name: item.category.replace(/_/g, " "),
    value: item.count
  }));

  // Pre-process severity data for Recharts Bar
  const severityData = trends.severity_distribution.map((item: any) => ({
    name: item.severity,
    count: item.count
  }));

  return (
    <div className="space-y-8 max-w-7xl mx-auto">
      {/* Heading */}
      <div className="flex justify-between items-center border-b border-[hsl(var(--border))] pb-6">
        <div>
          <h1 className="text-3xl font-bold text-white tracking-tight">Threat Intelligence</h1>
          <p className="text-[hsl(var(--muted-foreground))] text-sm mt-1">AI-driven classification metrics and historical trends.</p>
        </div>
        <button onClick={fetchTrends}
          className="flex items-center gap-2 bg-[hsl(var(--muted))] border border-[hsl(var(--border))] hover:bg-white/5 text-white text-sm px-4 py-2 rounded-lg transition-all">
          <RefreshCw className="w-4 h-4" /> Refresh
        </button>
      </div>

      {/* Line Chart: Toxicity Trend */}
      <div className="p-6 rounded-2xl border border-[hsl(var(--border))] bg-[hsl(var(--card))]">
        <h2 className="text-white font-semibold text-lg mb-6 flex items-center gap-2">
          <LineIcon className="w-5 h-5 text-cyan-400" /> Toxicity Level Trend (Last 30 Days)
        </h2>
        <div className="h-[300px]">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={trends.toxicity_trend}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255, 255, 255, 0.05)" />
              <XAxis dataKey="date" stroke="#888888" fontSize={11} tickLine={false} />
              <YAxis stroke="#888888" fontSize={11} tickLine={false} domain={[0, 1]} />
              <Tooltip
                contentStyle={{ background: "#0a0b10", border: "1px solid rgba(255, 255, 255, 0.1)", borderRadius: "8px" }}
                labelClassName="text-[hsl(var(--muted-foreground))]"
              />
              <Line type="monotone" dataKey="value" stroke="#06b6d4" strokeWidth={2.5} dot={false} activeDot={{ r: 6 }} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Pie Chart: Category Distribution */}
        <div className="p-6 rounded-2xl border border-[hsl(var(--border))] bg-[hsl(var(--card))]">
          <h2 className="text-white font-semibold text-lg mb-6 flex items-center gap-2">
            <PieIcon className="w-5 h-5 text-cyan-400" /> Category Breakdown
          </h2>
          <div className="h-[260px] flex items-center justify-center">
            {categoryData.length === 0 ? (
              <p className="text-[hsl(var(--muted-foreground))] text-sm italic">No data collected yet.</p>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={categoryData} cx="50%" cy="50%" innerRadius={60} outerRadius={80} paddingAngle={5} dataKey="value">
                    {categoryData.map((entry: any, index: number) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{ background: "#0a0b10", border: "1px solid rgba(255, 255, 255, 0.1)", borderRadius: "8px" }}
                    labelClassName="text-white"
                  />
                  <Legend iconType="circle" wrapperStyle={{ fontSize: "11px" }} />
                </PieChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

        {/* Bar Chart: Severity Distribution */}
        <div className="p-6 rounded-2xl border border-[hsl(var(--border))] bg-[hsl(var(--card))]">
          <h2 className="text-white font-semibold text-lg mb-6 flex items-center gap-2">
            <BarChart3 className="w-5 h-5 text-cyan-400" /> Incident Severity Distribution
          </h2>
          <div className="h-[260px]">
            {severityData.length === 0 ? (
              <p className="text-[hsl(var(--muted-foreground))] text-sm italic">No data collected yet.</p>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={severityData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(255, 255, 255, 0.05)" />
                  <XAxis dataKey="name" stroke="#888888" fontSize={11} tickLine={false} />
                  <YAxis stroke="#888888" fontSize={11} tickLine={false} />
                  <Tooltip
                    contentStyle={{ background: "#0a0b10", border: "1px solid rgba(255, 255, 255, 0.1)", borderRadius: "8px" }}
                    labelClassName="text-white"
                  />
                  <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                    {severityData.map((entry: any, index: number) => {
                      const color =
                        entry.name === "critical" ? "#ef4444" :
                        entry.name === "high" ? "#f59e0b" :
                        entry.name === "moderate" ? "#eab308" : "#10b981";
                      return <Cell key={`cell-${index}`} fill={color} />;
                    })}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>
      </div>

      {/* Top Offenders table */}
      <div className="p-6 rounded-2xl border border-[hsl(var(--border))] bg-[hsl(var(--card))]">
        <h2 className="text-white font-semibold text-lg mb-6 flex items-center gap-2">
          <Users className="w-5 h-5 text-cyan-400" /> Top Repeat Offenders
        </h2>
        {trends.top_violators.length === 0 ? (
          <p className="text-[hsl(var(--muted-foreground))] text-sm italic">No repeat offenders detected.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-[hsl(var(--border))] text-xs text-[hsl(var(--muted-foreground))] uppercase font-semibold">
                  <th className="pb-3">Username</th>
                  <th className="pb-3">Total Violations</th>
                  <th className="pb-3">Recent Violations</th>
                  <th className="pb-3">Average Severity</th>
                  <th className="pb-3 text-right">Offender Level</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[hsl(var(--border))] text-sm">
                {trends.top_violators.map((violator: any) => (
                  <tr key={violator.user_identifier} className="hover:bg-white/5 transition-colors">
                    <td className="py-4 text-white font-semibold">@{violator.user_identifier}</td>
                    <td className="py-4 text-white">{violator.total_violations}</td>
                    <td className="py-4 text-[hsl(var(--muted-foreground))]">{violator.recent_violations}</td>
                    <td className="py-4 text-[hsl(var(--muted-foreground))]">{Math.round(violator.average_severity)} / 100</td>
                    <td className="py-4 text-right">
                      <span className={`px-2.5 py-1 text-xs font-semibold rounded-full capitalize
                        ${violator.offender_level === "critical" ? "bg-red-500/10 text-red-400" :
                          violator.offender_level === "high" ? "bg-amber-500/10 text-amber-400" :
                          violator.offender_level === "medium" ? "bg-yellow-500/10 text-yellow-400" :
                          "bg-zinc-500/10 text-zinc-400"}`}>
                        {violator.offender_level}
                      </span>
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
