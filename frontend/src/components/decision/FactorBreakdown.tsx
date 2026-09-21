"use client";

import { useState, useEffect } from "react";

interface FactorBreakdownProps {
  factorScores: Record<string, number>;
  factorExplanations: Record<string, string>;
}

const FACTOR_LABELS: Record<string, string> = {
  affordability: "Affordability",
  savings_health: "Savings Health",
  emergency_buffer: "Emergency Buffer",
  price_trend: "Price Trend",
  priority: "Priority & Need",
  discretionary: "Discretionary Fit",
  timing: "Timing",
};

const FACTOR_ORDER = [
  "affordability",
  "savings_health",
  "emergency_buffer",
  "priority",
  "discretionary",
  "price_trend",
  "timing",
];

function getBarColor(score: number): string {
  if (score < 30) return "bg-red-500";
  if (score < 50) return "bg-orange-500";
  if (score < 65) return "bg-yellow-500";
  if (score < 85) return "bg-emerald-500";
  return "bg-green-500";
}

function getBarGlow(score: number): string {
  if (score < 30) return "shadow-red-500/20";
  if (score < 50) return "shadow-orange-500/20";
  if (score < 65) return "shadow-yellow-500/20";
  if (score < 85) return "shadow-emerald-500/20";
  return "shadow-green-500/20";
}

function getScoreTextColor(score: number): string {
  if (score < 30) return "text-red-400";
  if (score < 50) return "text-orange-400";
  if (score < 65) return "text-yellow-400";
  if (score < 85) return "text-emerald-400";
  return "text-green-400";
}

export default function FactorBreakdown({
  factorScores,
  factorExplanations,
}: FactorBreakdownProps) {
  const [expandedFactor, setExpandedFactor] = useState<string | null>(null);
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    const timer = setTimeout(() => setMounted(true), 200);
    return () => clearTimeout(timer);
  }, []);

  // Sort factors based on defined order, put any extras at the end
  const sortedFactors = Object.keys(factorScores).sort((a, b) => {
    const ai = FACTOR_ORDER.indexOf(a);
    const bi = FACTOR_ORDER.indexOf(b);
    return (ai === -1 ? 999 : ai) - (bi === -1 ? 999 : bi);
  });

  return (
    <div className="space-y-3">
      <h3 className="text-lg font-semibold text-white flex items-center gap-2">
        <svg className="w-5 h-5 text-emerald-400" fill="none" viewBox="0 0 24 24" strokeWidth={2} stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" d="M3 13.125C3 12.504 3.504 12 4.125 12h2.25c.621 0 1.125.504 1.125 1.125v6.75C7.5 20.496 6.996 21 6.375 21h-2.25A1.125 1.125 0 013 19.875v-6.75zM9.75 8.625c0-.621.504-1.125 1.125-1.125h2.25c.621 0 1.125.504 1.125 1.125v11.25c0 .621-.504 1.125-1.125 1.125h-2.25a1.125 1.125 0 01-1.125-1.125V8.625zM16.5 4.125c0-.621.504-1.125 1.125-1.125h2.25C20.496 3 21 3.504 21 4.125v15.75c0 .621-.504 1.125-1.125 1.125h-2.25a1.125 1.125 0 01-1.125-1.125V4.125z" />
        </svg>
        Factor Breakdown
      </h3>

      <div className="space-y-2">
        {sortedFactors.map((factor, index) => {
          const score = factorScores[factor];
          const explanation = factorExplanations[factor];
          const isExpanded = expandedFactor === factor;
          const label = FACTOR_LABELS[factor] ?? factor;

          return (
            <div key={factor} className="group">
              {/* Factor row */}
              <button
                onClick={() =>
                  setExpandedFactor(isExpanded ? null : factor)
                }
                className="w-full text-left focus:outline-none focus-visible:ring-2 focus-visible:ring-emerald-500 rounded-lg"
              >
                <div className="flex items-center justify-between mb-1.5">
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-medium text-slate-300 group-hover:text-white transition-colors">
                      {label}
                    </span>
                    {explanation && (
                      <svg
                        className={`w-4 h-4 text-slate-500 transition-transform duration-200 ${
                          isExpanded ? "rotate-180" : ""
                        }`}
                        fill="none"
                        viewBox="0 0 24 24"
                        strokeWidth={2}
                        stroke="currentColor"
                      >
                        <path strokeLinecap="round" strokeLinejoin="round" d="M19.5 8.25l-7.5 7.5-7.5-7.5" />
                      </svg>
                    )}
                  </div>
                  <span
                    className={`text-sm font-bold tabular-nums ${getScoreTextColor(
                      score
                    )}`}
                  >
                    {score}
                  </span>
                </div>

                {/* Bar */}
                <div className="h-2.5 bg-slate-800 rounded-full overflow-hidden">
                  <div
                    className={`h-full rounded-full transition-all duration-1000 ease-out shadow-lg ${getBarColor(
                      score
                    )} ${getBarGlow(score)}`}
                    style={{
                      width: mounted ? `${score}%` : "0%",
                      transitionDelay: `${index * 100}ms`,
                    }}
                  />
                </div>
              </button>

              {/* Expandable explanation */}
              <div
                className={`overflow-hidden transition-all duration-300 ease-in-out ${
                  isExpanded ? "max-h-40 opacity-100 mt-2" : "max-h-0 opacity-0"
                }`}
              >
                {explanation && (
                  <p className="text-sm text-slate-400 pl-1 pr-4 pb-1 leading-relaxed">
                    {explanation}
                  </p>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
