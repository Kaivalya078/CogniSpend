"use client";

import { useEffect, useState } from "react";

interface ScoreGaugeProps {
  score: number;
  verdict: string;
  size?: number;
}

function getScoreColor(score: number): string {
  if (score < 25) return "#ef4444";   // red-500
  if (score < 45) return "#f97316";   // orange-500
  if (score < 65) return "#eab308";   // yellow-500
  if (score < 85) return "#10b981";   // emerald-500
  return "#22c55e";                   // green-500
}

function getScoreColorClass(score: number): string {
  if (score < 25) return "text-red-500";
  if (score < 45) return "text-orange-500";
  if (score < 65) return "text-yellow-500";
  if (score < 85) return "text-emerald-500";
  return "text-green-500";
}

function getScoreLabel(score: number): string {
  if (score < 25) return "Poor";
  if (score < 45) return "Below Average";
  if (score < 65) return "Fair";
  if (score < 85) return "Good";
  return "Excellent";
}

export default function ScoreGauge({ score, verdict, size = 220 }: ScoreGaugeProps) {
  const [animatedScore, setAnimatedScore] = useState(0);
  const [mounted, setMounted] = useState(false);

  const strokeWidth = 14;
  const radius = (size - strokeWidth) / 2;
  const circumference = 2 * Math.PI * radius;
  const center = size / 2;

  useEffect(() => {
    setMounted(true);
    // Animate the number counting up
    const duration = 1200;
    const startTime = performance.now();

    const animate = (currentTime: number) => {
      const elapsed = currentTime - startTime;
      const progress = Math.min(elapsed / duration, 1);
      // Ease-out cubic
      const eased = 1 - Math.pow(1 - progress, 3);
      setAnimatedScore(Math.round(eased * score));

      if (progress < 1) {
        requestAnimationFrame(animate);
      }
    };

    requestAnimationFrame(animate);
  }, [score]);

  const strokeDashoffset = circumference - (animatedScore / 100) * circumference;
  const color = getScoreColor(score);
  const colorClass = getScoreColorClass(score);
  const label = getScoreLabel(score);

  return (
    <div className="flex flex-col items-center gap-3">
      {/* SVG Gauge */}
      <div
        className={`relative transition-opacity duration-500 ${
          mounted ? "opacity-100" : "opacity-0"
        }`}
        style={{ width: size, height: size }}
      >
        <svg
          width={size}
          height={size}
          className="transform -rotate-90"
          viewBox={`0 0 ${size} ${size}`}
        >
          {/* Background track */}
          <circle
            cx={center}
            cy={center}
            r={radius}
            fill="none"
            stroke="currentColor"
            className="text-slate-800"
            strokeWidth={strokeWidth}
            strokeLinecap="round"
          />
          {/* Animated score arc */}
          <circle
            cx={center}
            cy={center}
            r={radius}
            fill="none"
            stroke={color}
            strokeWidth={strokeWidth}
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={strokeDashoffset}
            className="transition-[stroke-dashoffset] duration-1000 ease-out"
            style={{
              filter: `drop-shadow(0 0 8px ${color}40)`,
            }}
          />
        </svg>
        {/* Center content */}
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span
            className={`text-6xl font-bold tabular-nums tracking-tight ${colorClass}`}
            style={{ textShadow: `0 0 20px ${color}30` }}
          >
            {animatedScore}
          </span>
          <span className="text-sm font-medium text-slate-400 mt-1">
            out of 100
          </span>
        </div>
      </div>
      {/* Label below */}
      <span className={`text-lg font-semibold ${colorClass}`}>{label}</span>
    </div>
  );
}
