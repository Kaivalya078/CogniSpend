"use client";

import { useEffect, useState, type FormEvent } from "react";
import { useAuth } from "@/src/context/AuthContext";
import Navbar from "@/src/components/layout/Navbar";
import { getCurrentProfile, createFinancialProfile } from "@/src/lib/api";
import type { FinancialProfileResponse } from "@/src/lib/types";

export default function ProfilePage() {
  const { userId } = useAuth();
  const [profile, setProfile] = useState<FinancialProfileResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  // Form fields
  const [income, setIncome] = useState("");
  const [fixedExpenses, setFixedExpenses] = useState("");
  const [emergencyFund, setEmergencyFund] = useState("");
  const [savingsTarget, setSavingsTarget] = useState("");
  const [savingsActual, setSavingsActual] = useState("");
  const [discretionary, setDiscretionary] = useState("");

  useEffect(() => {
    if (!userId) return;
    getCurrentProfile(userId)
      .then((p) => {
        setProfile(p);
        // Pre-fill form with existing values
        setIncome(p.monthly_income);
        setFixedExpenses(p.fixed_expenses);
        setEmergencyFund(p.emergency_fund_balance);
        setSavingsTarget(p.monthly_savings_target);
        setSavingsActual(p.monthly_savings_actual);
        setDiscretionary(p.discretionary_spending_avg);
      })
      .catch(() => setShowForm(true))
      .finally(() => setLoading(false));
  }, [userId]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!userId) return;
    setError("");
    setSaving(true);
    try {
      const created = await createFinancialProfile(userId, {
        monthly_income: income,
        fixed_expenses: fixedExpenses,
        emergency_fund_balance: emergencyFund,
        monthly_savings_target: savingsTarget,
        monthly_savings_actual: savingsActual,
        discretionary_spending_avg: discretionary,
      });
      setProfile(created);
      setShowForm(false);
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data
          ?.detail ?? "Failed to save profile";
      setError(msg);
    } finally {
      setSaving(false);
    }
  }

  function StatCard({
    label,
    value,
    suffix,
    color,
  }: {
    label: string;
    value: string;
    suffix?: string;
    color?: string;
  }) {
    return (
      <div className="p-4 rounded-xl bg-slate-800/50 border border-slate-700/50">
        <p className="text-sm text-slate-500 mb-1">{label}</p>
        <p className={`text-xl font-bold ${color ?? "text-white"}`}>
          {value}
          {suffix && <span className="text-sm font-normal text-slate-500 ml-1">{suffix}</span>}
        </p>
      </div>
    );
  }

  return (
    <>
      <Navbar />
      <main className="pt-20 pb-12 px-4 sm:px-6 max-w-4xl mx-auto">
        <h1 className="text-3xl font-bold text-white mb-8">
          Financial Profile
        </h1>

        {loading ? (
          <div className="flex justify-center py-16">
            <div className="w-8 h-8 border-2 border-emerald-500 border-t-transparent rounded-full animate-spin" />
          </div>
        ) : showForm || !profile ? (
          /* Create/Update Form */
          <div className="glass-card p-6 sm:p-8 max-w-lg mx-auto">
            <h2 className="text-xl font-semibold text-white mb-2">
              {profile ? "Update Profile" : "Set Up Your Profile"}
            </h2>
            <p className="text-sm text-slate-400 mb-6">
              {profile
                ? "Creating a new profile will replace the current one"
                : "We need your financial details to give personalized recommendations"}
            </p>

            {error && (
              <div className="mb-4 p-3 rounded-lg bg-red-500/10 border border-red-500/30 text-red-400 text-sm">
                {error}
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-1.5">Monthly Income</label>
                <input type="number" required min="0" step="0.01" value={income} onChange={(e) => setIncome(e.target.value)}
                  className="w-full px-4 py-3 bg-slate-800 border border-slate-700 rounded-xl text-white placeholder-slate-500"
                  placeholder="e.g. 100000" />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-1.5">Fixed Expenses</label>
                <input type="number" required min="0" step="0.01" value={fixedExpenses} onChange={(e) => setFixedExpenses(e.target.value)}
                  className="w-full px-4 py-3 bg-slate-800 border border-slate-700 rounded-xl text-white placeholder-slate-500"
                  placeholder="e.g. 40000" />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-1.5">Emergency Fund Balance</label>
                <input type="number" required min="0" step="0.01" value={emergencyFund} onChange={(e) => setEmergencyFund(e.target.value)}
                  className="w-full px-4 py-3 bg-slate-800 border border-slate-700 rounded-xl text-white placeholder-slate-500"
                  placeholder="e.g. 300000" />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-1.5">Savings Target</label>
                  <input type="number" required min="0" step="0.01" value={savingsTarget} onChange={(e) => setSavingsTarget(e.target.value)}
                    className="w-full px-4 py-3 bg-slate-800 border border-slate-700 rounded-xl text-white placeholder-slate-500"
                    placeholder="e.g. 20000" />
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-300 mb-1.5">Savings Actual</label>
                  <input type="number" required min="0" step="0.01" value={savingsActual} onChange={(e) => setSavingsActual(e.target.value)}
                    className="w-full px-4 py-3 bg-slate-800 border border-slate-700 rounded-xl text-white placeholder-slate-500"
                    placeholder="e.g. 15000" />
                </div>
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-300 mb-1.5">Avg. Discretionary Spending</label>
                <input type="number" required min="0" step="0.01" value={discretionary} onChange={(e) => setDiscretionary(e.target.value)}
                  className="w-full px-4 py-3 bg-slate-800 border border-slate-700 rounded-xl text-white placeholder-slate-500"
                  placeholder="e.g. 10000" />
              </div>

              <div className="flex gap-3 pt-2">
                <button type="submit" disabled={saving}
                  className="flex-1 py-3 rounded-xl font-semibold text-white bg-gradient-to-r from-emerald-600 to-cyan-600 hover:from-emerald-500 hover:to-cyan-500 transition-all disabled:opacity-50 shadow-lg shadow-emerald-500/20">
                  {saving ? "Saving..." : profile ? "Update Profile" : "Create Profile"}
                </button>
                {profile && (
                  <button type="button" onClick={() => setShowForm(false)}
                    className="px-6 py-3 rounded-xl font-medium text-slate-300 border border-slate-700 hover:bg-slate-800/50 transition-all">
                    Cancel
                  </button>
                )}
              </div>
            </form>
          </div>
        ) : (
          /* Profile View */
          <div>
            <div className="glass-card p-6 sm:p-8">
              <div className="flex items-center justify-between mb-6">
                <div>
                  <p className="text-sm text-slate-400">
                    Active since {new Date(profile.effective_date).toLocaleDateString()}
                  </p>
                </div>
                <button
                  onClick={() => setShowForm(true)}
                  className="px-4 py-2 rounded-xl text-sm font-medium text-emerald-400 border border-emerald-500/30 hover:bg-emerald-500/10 transition-all"
                >
                  Update Profile
                </button>
              </div>

              <div className="grid sm:grid-cols-3 gap-4">
                <StatCard label="Monthly Income" value={`₹${Number(profile.monthly_income).toLocaleString()}`} />
                <StatCard label="Fixed Expenses" value={`₹${Number(profile.fixed_expenses).toLocaleString()}`} />
                <StatCard
                  label="Free Cash Flow"
                  value={`₹${Number(profile.monthly_free_cash_flow).toLocaleString()}`}
                  color={Number(profile.monthly_free_cash_flow) >= 0 ? "text-emerald-400" : "text-red-400"}
                />
                <StatCard label="Savings Target" value={`₹${Number(profile.monthly_savings_target).toLocaleString()}`} />
                <StatCard label="Savings Actual" value={`₹${Number(profile.monthly_savings_actual).toLocaleString()}`} />
                <StatCard
                  label="Savings Rate"
                  value={`${(Number(profile.monthly_savings_rate) * 100).toFixed(1)}%`}
                  color="text-cyan-400"
                />
                <StatCard label="Emergency Fund" value={`₹${Number(profile.emergency_fund_balance).toLocaleString()}`} />
                <StatCard
                  label="Emergency Buffer"
                  value={Number(profile.emergency_buffer_months).toFixed(1)}
                  suffix="months"
                  color="text-amber-400"
                />
                <StatCard label="Recurring Commitments" value={`₹${Number(profile.recurring_commitments_total).toLocaleString()}`} />
              </div>
            </div>
          </div>
        )}
      </main>
    </>
  );
}
