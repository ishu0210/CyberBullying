"use client";
import { useEffect, useState } from "react";
import { conversationApi } from "@/services/api";
import { MessageSquare, AlertTriangle, Shield, ShieldAlert, RefreshCw, Send } from "lucide-react";

export default function ConversationsPage() {
  const [conversations, setConversations] = useState<any[]>([]);
  const [selectedConvoId, setSelectedConvoId] = useState<number | null>(null);
  const [convoDetail, setConvoDetail] = useState<any>(null);
  const [loadingList, setLoadingList] = useState(true);
  const [loadingDetail, setLoadingDetail] = useState(false);

  const fetchConversations = async () => {
    setLoadingList(true);
    try {
      const res = await conversationApi.list();
      setConversations(res.data.data.conversations);
      if (res.data.data.conversations.length > 0 && !selectedConvoId) {
        setSelectedConvoId(res.data.data.conversations[0].conversation_id);
      }
    } catch (err) {
      console.error("Failed to load conversations:", err);
    } finally {
      setLoadingList(false);
    }
  };

  const fetchDetail = async (id: number) => {
    setLoadingDetail(true);
    try {
      const res = await conversationApi.detail(id);
      setConvoDetail(res.data.data);
    } catch (err) {
      console.error("Failed to load conversation details:", err);
    } finally {
      setLoadingDetail(false);
    }
  };

  useEffect(() => {
    fetchConversations();
  }, []);

  useEffect(() => {
    if (selectedConvoId) {
      fetchDetail(selectedConvoId);
    }
  }, [selectedConvoId]);

  return (
    <div className="space-y-8 max-w-7xl mx-auto h-[calc(100vh-140px)] flex flex-col">
      {/* Top Banner */}
      <div className="flex justify-between items-center border-b border-[hsl(var(--border))] pb-6 shrink-0">
        <div>
          <h1 className="text-3xl font-bold text-white tracking-tight">Conversation Intelligence</h1>
          <p className="text-[hsl(var(--muted-foreground))] text-sm mt-1">Direct message risk tracking and text classification logs.</p>
        </div>
        <button onClick={fetchConversations}
          className="flex items-center gap-2 bg-[hsl(var(--muted))] border border-[hsl(var(--border))] hover:bg-white/5 text-white text-sm px-4 py-2 rounded-lg transition-all">
          <RefreshCw className="w-4 h-4" /> Refresh
        </button>
      </div>

      {/* Main Content Area */}
      <div className="flex-1 flex gap-6 min-h-0">
        {/* Left Pane: Conversations List */}
        <div className="w-80 border border-[hsl(var(--border))] rounded-2xl bg-[hsl(var(--card))] flex flex-col overflow-hidden shrink-0">
          <div className="p-4 border-b border-[hsl(var(--border))]">
            <h2 className="text-white font-semibold text-sm flex items-center gap-2">
              <MessageSquare className="w-4 h-4 text-cyan-400" /> Monitored Threads
            </h2>
          </div>
          <div className="flex-1 overflow-y-auto divide-y divide-[hsl(var(--border))]">
            {loadingList ? (
              <div className="flex items-center justify-center h-full text-[hsl(var(--muted-foreground))] text-xs">
                <RefreshCw className="w-4 h-4 animate-spin mr-2" /> Loading threads...
              </div>
            ) : conversations.length === 0 ? (
              <p className="text-[hsl(var(--muted-foreground))] text-xs italic text-center p-6">No threads monitored yet.</p>
            ) : (
              conversations.map((convo) => (
                <button key={convo.conversation_id}
                  onClick={() => setSelectedConvoId(convo.conversation_id)}
                  className={`w-full text-left p-4 hover:bg-white/5 transition-colors flex flex-col gap-1.5
                    ${selectedConvoId === convo.conversation_id ? "bg-cyan-500/5 border-l-2 border-cyan-500" : ""}`}>
                  <div className="flex justify-between items-start">
                    <span className="text-white font-semibold text-sm">@{convo.participant}</span>
                    <span className={`px-2 py-0.5 text-[10px] font-bold rounded-full capitalize
                      ${convo.risk_level === "critical" ? "bg-red-500/10 text-red-400" :
                        convo.risk_level === "high" ? "bg-amber-500/10 text-amber-400" :
                        convo.risk_level === "moderate" ? "bg-yellow-500/10 text-yellow-400" :
                        "bg-emerald-500/10 text-emerald-400"}`}>
                      Risk: {Math.round(convo.risk_score)}
                    </span>
                  </div>
                  <div className="flex justify-between text-xs text-[hsl(var(--muted-foreground))]">
                    <span>{convo.total_messages} messages</span>
                    <span>{convo.flagged_messages} flagged</span>
                  </div>
                </button>
              ))
            )}
          </div>
        </div>

        {/* Right Pane: Message Log & Metrics */}
        <div className="flex-1 border border-[hsl(var(--border))] rounded-2xl bg-[hsl(var(--card))] flex flex-col overflow-hidden min-w-0">
          {selectedConvoId && convoDetail ? (
            <>
              {/* Convo Metrics Header */}
              <div className="p-4 border-b border-[hsl(var(--border))] bg-zinc-900/40 flex justify-between items-center shrink-0">
                <div>
                  <h3 className="text-white font-bold text-base">@{convoDetail.metrics.participant}</h3>
                  <p className="text-[hsl(var(--muted-foreground))] text-xs mt-0.5">Risk Score: {convoDetail.metrics.risk_score} / 100 ({convoDetail.metrics.risk_level})</p>
                </div>
                <div className="flex gap-6 text-xs font-semibold text-right">
                  <div>
                    <span className="text-white block">{convoDetail.metrics.flagged_percentage}%</span>
                    <span className="text-[hsl(var(--muted-foreground))] text-[10px]">Flagged Ratio</span>
                  </div>
                  <div>
                    <span className="text-white block">{convoDetail.metrics.max_toxicity}</span>
                    <span className="text-[hsl(var(--muted-foreground))] text-[10px]">Peak Toxicity</span>
                  </div>
                </div>
              </div>

              {/* Message History */}
              <div className="flex-1 overflow-y-auto p-6 space-y-4 bg-zinc-950/20">
                {loadingDetail ? (
                  <div className="flex items-center justify-center h-full text-[hsl(var(--muted-foreground))]">
                    <RefreshCw className="w-5 h-5 animate-spin mr-2" /> Loading chat logs...
                  </div>
                ) : convoDetail.messages.length === 0 ? (
                  <p className="text-[hsl(var(--muted-foreground))] text-sm italic text-center py-20">No messages in this chat logs.</p>
                ) : (
                  convoDetail.messages.map((msg: any) => {
                    const isOutgoing = msg.sender.toLowerCase() !== convoDetail.metrics.participant.toLowerCase();
                    const mod = msg.moderation;
                    const isToxic = mod && mod.severity !== "safe";

                    return (
                      <div key={msg.id} className={`flex ${isOutgoing ? "justify-end" : "justify-start"}`}>
                        <div className={`max-w-[70%] rounded-2xl px-4 py-2.5 text-sm flex flex-col gap-1 shadow-sm
                          ${isOutgoing
                            ? "bg-zinc-800 text-white rounded-br-none"
                            : isToxic
                              ? mod.severity === "critical"
                                ? "bg-red-500/10 border border-red-500/30 text-white rounded-bl-none"
                                : "bg-amber-500/10 border border-amber-500/30 text-white rounded-bl-none"
                              : "bg-[hsl(var(--muted))] border border-[hsl(var(--border))] text-zinc-100 rounded-bl-none"}`}>
                          
                          {/* Chat body */}
                          <p className="leading-relaxed">{msg.content}</p>
                          
                          {/* Meta line */}
                          <div className="flex items-center justify-between gap-6 text-[10px] opacity-65 mt-1">
                            <span>{new Date(msg.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
                            {!isOutgoing && isToxic && (
                              <span className={`font-bold uppercase tracking-wider
                                ${mod.severity === "critical" ? "text-red-400" : "text-amber-400"}`}>
                                [{mod.category.replace(/_/g, " ")}]
                              </span>
                            )}
                          </div>
                        </div>
                      </div>
                    );
                  })
                )}
              </div>
            </>
          ) : (
            <div className="flex-1 flex flex-col items-center justify-center text-[hsl(var(--muted-foreground))] p-8">
              <Shield className="w-12 h-12 mb-4 text-cyan-500/20" />
              <p className="text-sm font-medium">Select a thread to audit conversation logs and AI ratings.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
