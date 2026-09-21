"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/src/context/AuthContext";
import Navbar from "@/src/components/layout/Navbar";
import VerdictBadge from "@/src/components/decision/VerdictBadge";
import {
  getLatestRecommendations,
  getCurrentProfile,
  getUnreadAlertCount,
} from "@/src/lib/api";
import type {
  RecommendationResponse,
  FinancialProfileResponse,
} from "@/src/lib/types";

export default function DashboardPage() {
  const { user, userId } = useAuth();
  const [recs, setRecs] = useState<RecommendationResponse[]>([]);
  const [profile, setProfile] = useState<FinancialProfileResponse | null>(null);
  const [unread, setUnread] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!userId) return;
    Promise.allSettled([
      getLatestRecommendations(userId).then(setRecs),
      getCurrentProfile(userId).then(setProfile),
      getUnreadAlertCount(userId).then(setUnread),
    ]).finally(() => setLoading(false));
  }, [userId]);

  function getScoreColor(score: number) {
    if (score < 25) return "text-red-400";
    if (score < 45) return "text-orange-400";
    if (score < 65) return "text-yellow-400";
    if (score < 85) return "text-emerald-400";
    return "text-green-400";
  }

  return (
    <>
      <Navbar />
      <main className="pt-20 pb-12 px-4 sm:px-6 max-w-6xl mx-auto">
        {/* Welcome */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-white">
            Welcome back, {user?.display_name ?? "User"}
          </h1>
          <p className="text-slate-400 mt-1">
            Here&apos;s your financial decision overview
          </p>
        </div>

        {/* Quick Actions */}
        <div className="grid sm:grid-cols-3 gap-4 mb-8">
          <Link
            href="/decide"
            className="glass-card p-5 hover:border-emerald-500/30 transition-all duration-200 group"
          >
            <div className="w-10 h-10 rounded-xl bg-emerald-500/15 flex items-center justify-center mb-3 group-hover:bg-emerald-500/25 transition-colors">
              <svg className="w-5 h-5 text-emerald-400" fill="none" viewBox="0 0 24 24" strokeWidth={2} stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" d="M12 4.5v15m7.5-7.5h-15" />
              </svg>
            </div>
            <h3 className="font-semibold text-white">Evaluate Purchase</h3>
            <p className="text-sm text-slate-400 mt-1">
              Should I buy this? Find out now
            </p>
          </Link>

          <Link
            href="/profile"
            className="glass-card p-5 hover:border-cyan-500/30 transition-all duration-200 group"
          >
            <div className="w-10 h-10 rounded-xl bg-cyan-500/15 flex items-center justify-center mb-3 group-hover:bg-cyan-500/25 transition-colors">
              <svg className="w-5 h-5 text-cyan-400" fill="none" viewBox="0 0 24 24" strokeWidth={2} stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" d="M2.25 18.75a60.07 60.07 0 0115.797 2.101c.727.198 1.453-.342 1.453-1.096V18.75M3.75 4.5v.75A.75.75 0 013 6h-.75m0 0v-.375c0-.621.504-1.125 1.125-1.125H20.25M2.25 6v9m18-10.5v.75c0 .414.336.75.75.75h.75m-1.5-1.5h.375c.621 0 1.125.504 1.125 1.125v9.75c0 .621-.504 1.125-1.125 1.125h-.375m1.5-1.5H21a.75.75 0 00-.75.75v.75m0 0H3.75m0 0h-.375a1.125 1.125 0 01-1.125-1.125V15m1.5 1.5v-.75A.75.75 0 003 15h-.75M15 10.5a3 3 0 11-6 0 3 3 0 016 0zm3 0h.008v.008H18V10.5zm-12 0h.008v.008H6V10.5z" />
              </svg>
            </div>
            <h3 className="font-semibold text-white">Financial Profile</h3>
            <p className="text-sm text-slate-400 mt-1">
              {profile ? "View your profile" : "Set up your profile"}
            </p>
          </Link>

          <Link
            href="/alerts"
            className="glass-card p-5 hover:border-amber-500/30 transition-all duration-200 group relative"
          >
            <div className="w-10 h-10 rounded-xl bg-amber-500/15 flex items-center justify-center mb-3 group-hover:bg-amber-500/25 transition-colors">
              <svg className="w-5 h-5 text-amber-400" fill="none" viewBox="0 0 24 24" strokeWidth={2} stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" d="M14.857 17.082a23.848 23.848 0 005.454-1.31A8.967 8.967 0 0118 9.75v-.7V9A6 6 0 006 9v.75a8.967 8.967 0 01-2.312 6.022c1.733.64 3.56 1.085 5.455 1.31m5.714 0a24.255 24.255 0 01-5.714 0m5.714 0a3 3 0 11-5.714 0" />
              </svg>
            </div>
            {unread > 0 && (
              <span className="absolute top-3 right-3 w-6 h-6 bg-red-500 text-white text-xs font-bold rounded-full flex items-center justify-center">
                {unread > 9 ? "9+" : unread}
              </span>
            )}
            <h3 className="font-semibold text-white">Alerts</h3>
            <p className="text-sm text-slate-400 mt-1">
              {unread > 0
                ? `${unread} unread notification${unread > 1 ? "s" : ""}`
                : "No new alerts"}
            </p>
          </Link>
        </div>

        {/* Financial Snapshot */}
        {profile && (
          <div className="glass-card p-6 mb-8">
            <h2 className="text-lg font-semibold text-white mb-4">
              Financial Snapshot
            </h2>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
              <div>
                <p className="text-sm text-slate-500">Monthly Income</p>
                <p className="text-xl font-bold text-white">
                  ₹{Number(profile.monthly_income).toLocaleString()}
                </p>
              </div>
              <div>
                <p className="text-sm text-slate-500">Free Cash Flow</p>
                <p className={`text-xl font-bold ${Number(profile.monthly_free_cash_flow) >= 0 ? "text-emerald-400" : "text-red-400"}`}>
                  ₹{Number(profile.monthly_free_cash_flow).toLocaleString()}
                </p>
              </div>
              <div>
                <p className="text-sm text-slate-500">Savings Rate</p>
                <p className="text-xl font-bold text-cyan-400">
                  {(Number(profile.monthly_savings_rate) * 100).toFixed(1)}%
                </p>
              </div>
              <div>
                <p className="text-sm text-slate-500">Emergency Buffer</p>
                <p className="text-xl font-bold text-amber-400">
                  {Number(profile.emergency_buffer_months).toFixed(1)} mo
                </p>
              </div>
            </div>
          </div>
        )}

        {/* Latest Recommendations */}
        <div className="glass-card p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-white">
              Recent Evaluations
            </h2>
            <Link
              href="/decide"
              className="text-sm text-emerald-400 hover:text-emerald-300 transition-colors"
            >
              New evaluation →
            </Link>
          </div>

          {loading ? (
            <div className="flex justify-center py-12">
              <div className="w-8 h-8 border-2 border-emerald-500 border-t-transparent rounded-full animate-spin" />
            </div>
          ) : recs.length === 0 ? (
            <div className="text-center py-12">
              <p className="text-slate-500 mb-4">
                No purchases evaluated yet
              </p>
              <Link
                href="/decide"
                className="inline-block px-6 py-2.5 rounded-xl font-medium text-white bg-gradient-to-r from-emerald-600 to-cyan-600 hover:from-emerald-500 hover:to-cyan-500 transition-all shadow-lg shadow-emerald-500/20"
              >
                Evaluate Your First Purchase
              </Link>
            </div>
          ) : (
            <div className="space-y-3">
              {recs.map((rec) => (
                <div
                  key={rec.id}
                  className="flex items-center justify-between p-4 rounded-xl bg-slate-800/50 border border-slate-700/50 hover:border-slate-600 transition-all duration-200"
                >
                  <div className="flex-1 min-w-0">
                    <p className="font-medium text-white truncate">
                      {rec.summary?.split(".")[0] ?? "Purchase"}
                    </p>
                    <p className="text-sm text-slate-500 mt-0.5">
                      {new Date(rec.created_at).toLocaleDateString()}
                    </p>
                  </div>
                  <div className="flex items-center gap-4 ml-4">
                    <span className={`text-2xl font-bold tabular-nums ${getScoreColor(rec.score)}`}>
                      {rec.score}
                    </span>
                    <VerdictBadge verdict={rec.verdict} />
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </main>
    </>
  );
}
