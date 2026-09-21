"use client";

import { useState, type FormEvent } from "react";
import type { DecisionRequest } from "@/src/lib/types";

const CATEGORIES = [
  { value: "electronics", label: "Electronics" },
  { value: "furniture", label: "Furniture" },
  { value: "travel", label: "Travel" },
  { value: "clothing", label: "Clothing" },
  { value: "health", label: "Health" },
  { value: "education", label: "Education" },
  { value: "other", label: "Other" },
];

const URGENCY_OPTIONS = [
  { value: "low", label: "Low" },
  { value: "medium", label: "Medium" },
  { value: "high", label: "High" },
  { value: "critical", label: "Critical" },
];

interface DecisionFormProps {
  onSubmit: (data: DecisionRequest) => void;
  isLoading: boolean;
}

export default function DecisionForm({ onSubmit, isLoading }: DecisionFormProps) {
  const [name, setName] = useState("");
  const [category, setCategory] = useState("electronics");
  const [price, setPrice] = useState("");
  const [url, setUrl] = useState("");
  const [priority, setPriority] = useState(3);
  const [urgency, setUrgency] = useState("medium");

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    onSubmit({
      name: name.trim(),
      category,
      price,
      url: url.trim() || undefined,
      user_priority: priority,
      urgency,
    });
  }

  const priorityLabels = ["", "Low", "Below Avg", "Medium", "High", "Critical"];

  return (
    <form onSubmit={handleSubmit} className="space-y-5">
      {/* Item name */}
      <div>
        <label className="block text-sm font-medium text-slate-300 mb-2">
          What do you want to buy?
        </label>
        <input
          id="decide-name"
          type="text"
          required
          value={name}
          onChange={(e) => setName(e.target.value)}
          className="w-full px-4 py-3 bg-slate-800 border border-slate-700 rounded-xl text-white placeholder-slate-500 transition-all duration-200"
          placeholder="e.g. MacBook Pro M5"
        />
      </div>

      {/* Category + Price row */}
      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-slate-300 mb-2">
            Category
          </label>
          <select
            id="decide-category"
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="w-full px-4 py-3 bg-slate-800 border border-slate-700 rounded-xl text-white transition-all duration-200"
          >
            {CATEGORIES.map((c) => (
              <option key={c.value} value={c.value}>
                {c.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-300 mb-2">
            Price
          </label>
          <div className="relative">
            <span className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-500 text-sm">
              ₹
            </span>
            <input
              id="decide-price"
              type="number"
              required
              min="1"
              step="0.01"
              value={price}
              onChange={(e) => setPrice(e.target.value)}
              className="w-full pl-8 pr-4 py-3 bg-slate-800 border border-slate-700 rounded-xl text-white placeholder-slate-500 transition-all duration-200"
              placeholder="0.00"
            />
          </div>
        </div>
      </div>

      {/* URL (optional) */}
      <div>
        <label className="block text-sm font-medium text-slate-300 mb-2">
          URL <span className="text-slate-500">(optional)</span>
        </label>
        <input
          id="decide-url"
          type="url"
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          className="w-full px-4 py-3 bg-slate-800 border border-slate-700 rounded-xl text-white placeholder-slate-500 transition-all duration-200"
          placeholder="https://..."
        />
      </div>

      {/* Priority slider */}
      <div>
        <label className="block text-sm font-medium text-slate-300 mb-2">
          Priority:{" "}
          <span className="text-emerald-400 font-semibold">
            {priorityLabels[priority]}
          </span>
        </label>
        <input
          id="decide-priority"
          type="range"
          min={1}
          max={5}
          value={priority}
          onChange={(e) => setPriority(Number(e.target.value))}
          className="w-full accent-emerald-500"
        />
        <div className="flex justify-between text-xs text-slate-500 mt-1">
          <span>1</span>
          <span>2</span>
          <span>3</span>
          <span>4</span>
          <span>5</span>
        </div>
      </div>

      {/* Urgency */}
      <div>
        <label className="block text-sm font-medium text-slate-300 mb-2">
          Urgency
        </label>
        <div className="grid grid-cols-4 gap-2">
          {URGENCY_OPTIONS.map((opt) => (
            <button
              key={opt.value}
              type="button"
              onClick={() => setUrgency(opt.value)}
              className={`py-2 rounded-lg text-sm font-medium transition-all duration-200 border
                ${
                  urgency === opt.value
                    ? "bg-emerald-500/15 text-emerald-400 border-emerald-500/30"
                    : "bg-slate-800 text-slate-400 border-slate-700 hover:border-slate-600"
                }`}
            >
              {opt.label}
            </button>
          ))}
        </div>
      </div>

      {/* Submit */}
      <button
        id="decide-submit"
        type="submit"
        disabled={isLoading || !name.trim() || !price}
        className="w-full py-4 rounded-xl font-semibold text-white text-lg bg-gradient-to-r from-emerald-600 to-cyan-600 hover:from-emerald-500 hover:to-cyan-500 transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed shadow-lg shadow-emerald-500/25"
      >
        {isLoading ? (
          <span className="flex items-center justify-center gap-2">
            <span className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
            Analyzing...
          </span>
        ) : (
          "Evaluate Purchase"
        )}
      </button>
    </form>
  );
}
