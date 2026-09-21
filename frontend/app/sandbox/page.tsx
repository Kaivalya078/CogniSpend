"use client";

import { useState, type FormEvent } from "react";
import Navbar from "@/src/components/layout/Navbar";
import ScoreGauge from "@/src/components/decision/ScoreGauge";
import VerdictBadge from "@/src/components/decision/VerdictBadge";
import FactorBreakdown from "@/src/components/decision/FactorBreakdown";
import { runSandbox } from "@/src/lib/api";
import type { SandboxResponse } from "@/src/lib/types";

const URGENCY_OPTIONS = ["low", "medium", "high", "critical"];
const TREND_OPTIONS = ["falling_steeply", "falling", "stable", "rising", "rising_steeply"];

export default function SandboxPage() {
  const [result, setResult] = useState<SandboxResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  // Pre-filled defaults
  const [income, setIncome] = useState("100000");
  const [fixedExpenses, setFixedExpenses] = useState("40000");
  const [commitments, setCommitments] = useState("10000");
  const [emergencyFund, setEmergencyFund] = useState("300000");
  const [savingsTarget, setSavingsTarget] = useState("20000");
  const [savingsActual, setSavingsActual] = useState("15000");
  const [discretionary, setDiscretionary] = useState("10000");
  const [itemPrice, setItemPrice] = useState("50000");
  const [priority, setPriority] = useState("3");
  const [urgency, setUrgency] = useState("medium");
  const [trend, setTrend] = useState("stable");
  const [competingGoals, setCompetingGoals] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await runSandbox({
        monthly_income: Number(income),
        fixed_expenses: Number(fixedExpenses),
        recurring_commitments_total: Number(commitments),
        emergency_fund_balance: Number(emergencyFund),
        monthly_savings_target: Number(savingsTarget),
        monthly_savings_actual: Number(savingsActual),
        discretionary_spending_avg: Number(discretionary),
        item_price: Number(itemPrice),
        user_priority: Number(priority),
        urgency,
        price_trend_direction: trend,
        has_competing_goals: competingGoals,
      });
      setResult(res);
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data
          ?.detail ?? "Sandbox scoring failed";
      setError(msg);
    } finally {
      setLoading(false);
    }
  }

  const inputClass =
    "w-full px-4 py-2.5 bg-slate-800 border border-slate-700 rounded-xl text-white placeholder-slate-500 text-sm transition-all duration-200";
  const labelClass = "block text-xs font-medium text-slate-400 mb-1.5";

  return (
    <>
      <Navbar />
      <main className="pt-20 pb-12 px-4 sm:px-6 max-w-6xl mx-auto">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-white">Scoring Sandbox</h1>
          <p className="text-slate-400 mt-1">
            Test the 7-factor scoring engine with custom inputs — no login required
          </p>
        </div>

        <div className="grid lg:grid-cols-2 gap-8">
          {/* Left: Form */}
          <div className="glass-card p-6">
            <form onSubmit={handleSubmit} className="space-y-5">
              {/* Financial section */}
              <div>
                <h3 className="text-sm font-semibold text-emerald-400 uppercase tracking-wide mb-3">
                  Financial Profile
                </h3>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className={labelClass}>Monthly Income</label>
                    <input type="number" required min="0" value={income} onChange={(e) => setIncome(e.target.value)} className={inputClass} />
                  </div>
                  <div>
                    <label className={labelClass}>Fixed Expenses</label>
                    <input type="number" required min="0" value={fixedExpenses} onChange={(e) => setFixedExpenses(e.target.value)} className={inputClass} />
                  </div>
                  <div>
                    <label className={labelClass}>Recurring Commitments</label>
                    <input type="number" required min="0" value={commitments} onChange={(e) => setCommitments(e.target.value)} className={inputClass} />
                  </div>
                  <div>
                    <label className={labelClass}>Emergency Fund</label>
                    <input type="number" required min="0" value={emergencyFund} onChange={(e) => setEmergencyFund(e.target.value)} className={inputClass} />
                  </div>
                  <div>
                    <label className={labelClass}>Savings Target</label>
                    <input type="number" required min="0" value={savingsTarget} onChange={(e) => setSavingsTarget(e.target.value)} className={inputClass} />
                  </div>
                  <div>
                    <label className={labelClass}>Savings Actual</label>
                    <input type="number" required min="0" value={savingsActual} onChange={(e) => setSavingsActual(e.target.value)} className={inputClass} />
                  </div>
                  <div className="col-span-2">
                    <label className={labelClass}>Discretionary Spending Avg</label>
                    <input type="number" required min="0" value={discretionary} onChange={(e) => setDiscretionary(e.target.value)} className={inputClass} />
                  </div>
                </div>
              </div>

              {/* Item section */}
              <div>
                <h3 className="text-sm font-semibold text-cyan-400 uppercase tracking-wide mb-3">
                  Item Details
                </h3>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className={labelClass}>Item Price</label>
                    <input type="number" required min="1" value={itemPrice} onChange={(e) => setItemPrice(e.target.value)} className={inputClass} />
                  </div>
                  <div>
                    <label className={labelClass}>Priority (1-5)</label>
                    <input type="number" required min="1" max="5" value={priority} onChange={(e) => setPriority(e.target.value)} className={inputClass} />
                  </div>
                  <div>
                    <label className={labelClass}>Urgency</label>
                    <select value={urgency} onChange={(e) => setUrgency(e.target.value)} className={inputClass}>
                      {URGENCY_OPTIONS.map((u) => (
                        <option key={u} value={u}>{u.charAt(0).toUpperCase() + u.slice(1)}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className={labelClass}>Price Trend</label>
                    <select value={trend} onChange={(e) => setTrend(e.target.value)} className={inputClass}>
                      {TREND_OPTIONS.map((t) => (
                        <option key={t} value={t}>{t.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase())}</option>
                      ))}
                    </select>
                  </div>
                </div>
                <label className="flex items-center gap-2 mt-3 text-sm text-slate-300 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={competingGoals}
                    onChange={(e) => setCompetingGoals(e.target.checked)}
                    className="accent-emerald-500 w-4 h-4"
                  />
                  Has competing savings goals
                </label>
              </div>

              {error && (
                <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/30 text-red-400 text-sm">
                  {error}
                </div>
              )}

              <button
                type="submit"
                disabled={loading}
                className="w-full py-3 rounded-xl font-semibold text-white bg-gradient-to-r from-emerald-600 to-cyan-600 hover:from-emerald-500 hover:to-cyan-500 transition-all disabled:opacity-50 shadow-lg shadow-emerald-500/20"
              >
                {loading ? "Scoring..." : "Run Scoring Engine"}
              </button>
            </form>
          </div>

          {/* Right: Results */}
          <div>
            {result ? (
              <div className="glass-card p-6 space-y-6">
                <div className="flex flex-col items-center gap-4">
                  <ScoreGauge score={result.score} verdict={result.verdict} />
                  <VerdictBadge verdict={result.verdict} />
                </div>

                <div className="glass-card p-4">
                  <FactorBreakdown
                    factorScores={result.factor_scores}
                    factorExplanations={result.factor_explanations}
                  />
                </div>

                {result.warnings.length > 0 && (
                  <div className="space-y-2">
                    <h3 className="text-sm font-semibold text-amber-400">Warnings</h3>
                    {result.warnings.map((w, i) => (
                      <p key={i} className="text-sm text-amber-300 p-2 rounded-lg bg-amber-500/10">{w}</p>
                    ))}
                  </div>
                )}

                {result.suggestions.length > 0 && (
                  <div className="space-y-2">
                    <h3 className="text-sm font-semibold text-emerald-400">Suggestions</h3>
                    {result.suggestions.map((s, i) => (
                      <p key={i} className="text-sm text-emerald-300 p-2 rounded-lg bg-emerald-500/10">{s}</p>
                    ))}
                  </div>
                )}

                {/* Weights used */}
                <div className="p-4 rounded-xl bg-slate-800/50 border border-slate-700/50">
                  <h3 className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2">
                    Weights Used
                  </h3>
                  <div className="grid grid-cols-2 gap-1.5 text-xs">
                    {Object.entries(result.weights_used).map(([k, v]) => (
                      <div key={k} className="flex justify-between text-slate-400">
                        <span>{k.replace(/_/g, " ")}</span>
                        <span className="text-slate-300 font-mono">{(v * 100).toFixed(0)}%</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            ) : (
              <div className="glass-card p-8 flex flex-col items-center justify-center min-h-[400px] text-center">
                <div className="w-20 h-20 rounded-full bg-slate-800 flex items-center justify-center mb-4">
                  <svg className="w-10 h-10 text-slate-600" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" d="M9.75 3.104v5.714a2.25 2.25 0 01-.659 1.591L5 14.5M9.75 3.104c-.251.023-.501.05-.75.082m.75-.082a24.301 24.301 0 014.5 0m0 0v5.714c0 .597.237 1.17.659 1.591L19.8 15.3M14.25 3.104c.251.023.501.05.75.082M19.8 15.3l-1.57.393A9.065 9.065 0 0112 15a9.065 9.065 0 00-6.23.693L5 14.5m14.8.8l1.402 1.402c1.232 1.232.65 3.318-1.067 3.611A48.309 48.309 0 0112 21c-2.773 0-5.491-.235-8.135-.687-1.718-.293-2.3-2.379-1.067-3.61L5 14.5" />
                  </svg>
                </div>
                <h3 className="text-lg font-semibold text-slate-400 mb-2">
                  Sandbox Ready
                </h3>
                <p className="text-slate-500 text-sm max-w-sm">
                  Adjust the inputs and run the scoring engine to see results.
                  No account needed — this is a pure computation tool.
                </p>
              </div>
            )}
          </div>
        </div>
      </main>
    </>
  );
}
