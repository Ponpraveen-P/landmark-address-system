import React from 'react';

export function ConfidenceBadge({ label, score }) {
  const palette = {
    High: 'bg-[#DCFCE7] text-[#16A34A] border-emerald-200',
    Medium: 'bg-[#FEF3C7] text-[#D97706] border-amber-200',
    Low: 'bg-[#FEE2E2] text-[#DC2626] border-red-200',
  };
  const cls = palette[label] || palette.Low;

  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${cls}`}>
      <span className="h-1.5 w-1.5 rounded-full bg-current" />
      {label}
      {score !== undefined && score !== null ? ` (${score}/100)` : ''}
    </span>
  );
}

export function ConfidenceGauge({ score = 0, label = 'Low' }) {
  const radius = 44;
  const circumference = 2 * Math.PI * radius;
  const clamped = Math.max(0, Math.min(100, Number(score) || 0));
  const offset = circumference - (clamped / 100) * circumference;

  const strokeColor =
    label === 'High' ? '#16A34A' : label === 'Medium' ? '#D97706' : '#DC2626';

  return (
    <div className="relative inline-flex items-center justify-center w-28 h-28">
      <svg className="w-28 h-28 -rotate-90" viewBox="0 0 104 104">
        <circle
          cx="52"
          cy="52"
          r={radius}
          fill="none"
          stroke="#E5E7EB"
          strokeWidth="9"
        />
        <circle
          cx="52"
          cy="52"
          r={radius}
          fill="none"
          stroke={strokeColor}
          strokeWidth="9"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          className="transition-all duration-500"
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-2xl font-bold text-slate-900 font-heading">{clamped}</span>
        <span className="text-[11px] font-medium text-slate-500">/ 100</span>
      </div>
    </div>
  );
}
