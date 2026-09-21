"use client";

import type { RecommendationResponse } from "@/src/lib/types";
import ScoreGauge from "./ScoreGauge";
import VerdictBadge from "./VerdictBadge";
import FactorBreakdown from "./FactorBreakdown";

interface ResultPanelProps {
  recommendation: RecommendationResponse;
  onReset: () => void;
}

export default function ResultPanel({ recommendation, onReset }: ResultPanelProps) {
  return (
    <div className="space-y-8">
      {/* Score + Verdict */}
      <div className="flex flex-col items-center gap-5">
        <ScoreGauge score={recommendation.score} verdict={recommendation.verdict} />
        <VerdictBadge verdict={recommendation.verdict} />
      </div>

      {/* Summary */}
      <div className="glass-card p-5">
        <p className="text-slate-300 leading-relaxed text-center">
          {recommendation.summary}
        </p>
      </div>

      {/* Factor Breakdown */}
      <div className="glass-card p-5">
        <FactorBreakdown
          factorScores={recommendation.factor_scores}
          factorExplanations={recommendation.factor_explanations}
        />
      </div>

      {/* Warnings */}
      {recommendation.warnings.length > 0 && (
        <div className="space-y-2">
          <h3 className="text-lg font-semibold text-amber-400 flex items-center gap-2">
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" strokeWidth={2} stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v3.75m-9.303 3.376c-.866 1.5.217 3.374 1.948 3.374h14.71c1.73 0 2.813-1.874 1.948-3.374L13.949 3.378c-.866-1.5-3.032-1.5-3.898 0L2.697 16.126zM12 15.75h.007v.008H12v-.008z" />
            </svg>
            Warnings
          </h3>
          {recommendation.warnings.map((w, i) => (
            <div
              key={i}
              className="p-3 rounded-lg bg-amber-500/10 border border-amber-500/20 text-amber-300 text-sm"
            >
              {w}
            </div>
          ))}
        </div>
      )}

      {/* Suggestions */}
      {recommendation.suggestions.length > 0 && (
        <div className="space-y-2">
          <h3 className="text-lg font-semibold text-emerald-400 flex items-center gap-2">
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" strokeWidth={2} stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 18v-5.25m0 0a6.01 6.01 0 001.5-.189m-1.5.189a6.01 6.01 0 01-1.5-.189m3.75 7.478a12.06 12.06 0 01-4.5 0m3.75 2.383a14.406 14.406 0 01-3 0M14.25 18v-.192c0-.983.658-1.823 1.508-2.316a7.5 7.5 0 10-7.517 0c.85.493 1.509 1.333 1.509 2.316V18" />
            </svg>
            Suggestions
          </h3>
          {recommendation.suggestions.map((s, i) => (
            <div
              key={i}
              className="p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/20 text-emerald-300 text-sm"
            >
              {s}
            </div>
          ))}
        </div>
      )}

      {/* Evaluate Another */}
      <button
        onClick={onReset}
        className="w-full py-3 rounded-xl font-medium text-slate-300 border border-slate-700 hover:border-slate-600 hover:bg-slate-800/50 transition-all duration-200"
      >
        Evaluate Another Purchase
      </button>
    </div>
  );
}
