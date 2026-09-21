"use client";

import { useEffect, useState } from "react";
import { useAuth } from "@/src/context/AuthContext";
import Navbar from "@/src/components/layout/Navbar";
import { getAlerts, markAlertRead, markAllAlertsRead } from "@/src/lib/api";
import type { AlertResponse } from "@/src/lib/types";

const ALERT_TYPE_LABELS: Record<string, string> = {
  price_drop: "Price Drop",
  verdict_change: "Verdict Change",
  budget_warning: "Budget Warning",
  goal_milestone: "Goal Milestone",
  general: "General",
};

const SEVERITY_STYLES: Record<string, string> = {
  info: "bg-blue-500/10 text-blue-400 border-blue-500/30",
  warning: "bg-amber-500/10 text-amber-400 border-amber-500/30",
  critical: "bg-red-500/10 text-red-400 border-red-500/30",
};

const TYPE_ICONS: Record<string, React.ReactNode> = {
  price_drop: (
    <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" strokeWidth={2} stroke="currentColor">
      <path strokeLinecap="round" strokeLinejoin="round" d="M2.25 6L9 12.75l4.286-4.286a11.948 11.948 0 014.306 6.43l.776 2.898M2.25 6l3 1.5M2.25 6v3m18-3l-3 1.5m3-1.5v3" />
    </svg>
  ),
  verdict_change: (
    <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" strokeWidth={2} stroke="currentColor">
      <path strokeLinecap="round" strokeLinejoin="round" d="M16.023 9.348h4.992v-.001M2.985 19.644v-4.992m0 0h4.992m-4.993 0l3.181 3.183a8.25 8.25 0 0013.803-3.7M4.031 9.865a8.25 8.25 0 0113.803-3.7l3.181 3.182" />
    </svg>
  ),
  budget_warning: (
    <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" strokeWidth={2} stroke="currentColor">
      <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v3.75m-9.303 3.376c-.866 1.5.217 3.374 1.948 3.374h14.71c1.73 0 2.813-1.874 1.948-3.374L13.949 3.378c-.866-1.5-3.032-1.5-3.898 0L2.697 16.126zM12 15.75h.007v.008H12v-.008z" />
    </svg>
  ),
  goal_milestone: (
    <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" strokeWidth={2} stroke="currentColor">
      <path strokeLinecap="round" strokeLinejoin="round" d="M16.5 18.75h-9m9 0a3 3 0 013 3h-15a3 3 0 013-3m9 0v-3.375c0-.621-.503-1.125-1.125-1.125h-.871M7.5 18.75v-3.375c0-.621.504-1.125 1.125-1.125h.872m5.007 0H9.497m5.007 0a7.454 7.454 0 01-.982-3.172M9.497 14.25a7.454 7.454 0 00.981-3.172M5.25 4.236c-.982.143-1.954.317-2.916.52A6.003 6.003 0 007.73 9.728M5.25 4.236V4.5c0 2.108.966 3.99 2.48 5.228M5.25 4.236V2.721C7.456 2.41 9.71 2.25 12 2.25c2.291 0 4.545.16 6.75.47v1.516M18.75 4.236c.982.143 1.954.317 2.916.52A6.003 6.003 0 0016.27 9.728M18.75 4.236V4.5c0 2.108-.966 3.99-2.48 5.228m0 0a6.003 6.003 0 01-5.54 0" />
    </svg>
  ),
  general: (
    <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" strokeWidth={2} stroke="currentColor">
      <path strokeLinecap="round" strokeLinejoin="round" d="M14.857 17.082a23.848 23.848 0 005.454-1.31A8.967 8.967 0 0118 9.75v-.7V9A6 6 0 006 9v.75a8.967 8.967 0 01-2.312 6.022c1.733.64 3.56 1.085 5.455 1.31m5.714 0a24.255 24.255 0 01-5.714 0m5.714 0a3 3 0 11-5.714 0" />
    </svg>
  ),
};

const FILTER_TABS = [
  { value: "all", label: "All" },
  { value: "price_drop", label: "Price Drops" },
  { value: "verdict_change", label: "Verdicts" },
  { value: "budget_warning", label: "Budget" },
  { value: "goal_milestone", label: "Goals" },
];

export default function AlertsPage() {
  const { userId } = useAuth();
  const [alerts, setAlerts] = useState<AlertResponse[]>([]);
  const [filter, setFilter] = useState("all");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!userId) return;
    getAlerts(userId)
      .then(setAlerts)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [userId]);

  const filteredAlerts =
    filter === "all"
      ? alerts
      : alerts.filter((a) => a.alert_type === filter);

  const unreadCount = alerts.filter((a) => !a.is_read).length;

  async function handleMarkRead(alertId: string) {
    if (!userId) return;
    try {
      const updated = await markAlertRead(userId, alertId);
      setAlerts((prev) => prev.map((a) => (a.id === alertId ? updated : a)));
    } catch {}
  }

  async function handleMarkAllRead() {
    if (!userId) return;
    try {
      await markAllAlertsRead(userId);
      setAlerts((prev) => prev.map((a) => ({ ...a, is_read: true })));
    } catch {}
  }

  function timeAgo(dateStr: string) {
    const diff = Date.now() - new Date(dateStr).getTime();
    const mins = Math.floor(diff / 60000);
    if (mins < 60) return `${mins}m ago`;
    const hrs = Math.floor(mins / 60);
    if (hrs < 24) return `${hrs}h ago`;
    const days = Math.floor(hrs / 24);
    return `${days}d ago`;
  }

  return (
    <>
      <Navbar />
      <main className="pt-20 pb-12 px-4 sm:px-6 max-w-4xl mx-auto">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-3xl font-bold text-white flex items-center gap-3">
              Alerts
              {unreadCount > 0 && (
                <span className="px-2.5 py-0.5 bg-red-500 text-white text-sm font-bold rounded-full">
                  {unreadCount}
                </span>
              )}
            </h1>
          </div>
          {unreadCount > 0 && (
            <button
              onClick={handleMarkAllRead}
              className="text-sm text-emerald-400 hover:text-emerald-300 font-medium transition-colors"
            >
              Mark all as read
            </button>
          )}
        </div>

        {/* Filter tabs */}
        <div className="flex gap-2 mb-6 overflow-x-auto pb-2">
          {FILTER_TABS.map((tab) => (
            <button
              key={tab.value}
              onClick={() => setFilter(tab.value)}
              className={`px-4 py-2 rounded-lg text-sm font-medium whitespace-nowrap transition-all duration-200
                ${
                  filter === tab.value
                    ? "bg-emerald-500/15 text-emerald-400 border border-emerald-500/30"
                    : "text-slate-400 border border-slate-700 hover:border-slate-600"
                }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Alert list */}
        {loading ? (
          <div className="flex justify-center py-16">
            <div className="w-8 h-8 border-2 border-emerald-500 border-t-transparent rounded-full animate-spin" />
          </div>
        ) : filteredAlerts.length === 0 ? (
          <div className="text-center py-16 glass-card">
            <p className="text-slate-500 text-lg">No alerts</p>
            <p className="text-slate-600 text-sm mt-1">
              Alerts appear when prices drop, verdicts change, or financial thresholds are hit
            </p>
          </div>
        ) : (
          <div className="space-y-3">
            {filteredAlerts.map((alert) => (
              <button
                key={alert.id}
                onClick={() => !alert.is_read && handleMarkRead(alert.id)}
                className={`w-full text-left p-4 rounded-xl border transition-all duration-200
                  ${
                    alert.is_read
                      ? "bg-slate-900/30 border-slate-800/50 opacity-60"
                      : "glass-card hover:border-slate-600 border-l-4 border-l-emerald-500"
                  }`}
              >
                <div className="flex items-start gap-3">
                  {/* Icon */}
                  <div className={`mt-0.5 ${alert.is_read ? "text-slate-600" : "text-slate-300"}`}>
                    {TYPE_ICONS[alert.alert_type] ?? TYPE_ICONS.general}
                  </div>

                  {/* Content */}
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1">
                      <span className={`font-semibold ${alert.is_read ? "text-slate-500" : "text-white"}`}>
                        {alert.title}
                      </span>
                      <span
                        className={`text-xs px-2 py-0.5 rounded-full border font-medium ${
                          SEVERITY_STYLES[alert.severity] ?? SEVERITY_STYLES.info
                        }`}
                      >
                        {alert.severity}
                      </span>
                    </div>
                    <p className={`text-sm ${alert.is_read ? "text-slate-600" : "text-slate-400"}`}>
                      {alert.message}
                    </p>
                    <div className="flex items-center gap-3 mt-2 text-xs text-slate-600">
                      <span>{ALERT_TYPE_LABELS[alert.alert_type]}</span>
                      <span>·</span>
                      <span>{timeAgo(alert.created_at)}</span>
                    </div>
                  </div>

                  {/* Unread dot */}
                  {!alert.is_read && (
                    <div className="w-2.5 h-2.5 rounded-full bg-emerald-500 mt-2 flex-shrink-0" />
                  )}
                </div>
              </button>
            ))}
          </div>
        )}
      </main>
    </>
  );
}
