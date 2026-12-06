import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Copy,
  Map as MapIcon,
  ShieldCheck,
  Info,
  FileSearch,
} from 'lucide-react';
import { useAnalysis } from '../context/AnalysisContext';
import { ConfidenceBadge, ConfidenceGauge } from '../components/ConfidenceGauge';
import LandmarkChip from '../components/LandmarkChip';

const STATUS_BADGE = {
  found: 'bg-[#DCFCE7] text-[#16A34A] border-emerald-200',
  missing: 'bg-slate-100 text-slate-600 border-slate-200',
  ambiguous: 'bg-[#FEF3C7] text-[#D97706] border-amber-200',
};

export default function ResultsPage() {
  const { currentAnalysis, pushToast } = useAnalysis();
  const [showJson, setShowJson] = useState(false);

  if (!currentAnalysis) {
    return (
      <div className="card-surface p-10 text-center max-w-lg mx-auto space-y-4">
        <div className="mx-auto h-12 w-12 rounded-xl bg-[#EFF6FF] text-[#2563EB] flex items-center justify-center">
          <FileSearch className="h-6 w-6" />
        </div>
        <h2 className="text-lg font-semibold text-slate-900 font-heading">No Address Analyzed Yet</h2>
        <p className="text-sm text-slate-500">
          Run an address through the NLP and OpenStreetMap pipeline to inspect parsed components,
          matched landmarks, and confidence breakdown.
        </p>
        <Link
          to="/input"
          className="inline-flex items-center gap-2 rounded-lg bg-[#2563EB] hover:bg-[#1D4ED8] text-white px-5 py-2.5 text-sm font-medium"
        >
          Analyze an Address
        </Link>
      </div>
    );
  }

  const {
    original_address,
    cleaned_address,
    cleaning,
    parsed,
    landmarks,
    confidence,
    warnings,
    selected_candidate,
    uncertainty_radius_m,
  } = currentAnalysis;

  const componentRows = [
    { label: 'House / Door No.', ...parsed.house_no },
    { label: 'Street / Road', ...parsed.street },
    { label: 'Area / Locality', ...parsed.area },
    { label: 'City / Town', ...parsed.city },
    { label: 'District', ...parsed.district },
    { label: 'State', ...parsed.state },
    { label: 'Postal PIN', ...parsed.pin },
  ];

  const handleCopyJson = () => {
    navigator.clipboard.writeText(JSON.stringify(currentAnalysis, null, 2));
    pushToast('Structured JSON copied to clipboard.', 'success');
  };

  return (
    <div className="space-y-6">
      {/* Top Action Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <ConfidenceBadge label={confidence.label} score={confidence.score} />
          {uncertainty_radius_m ? (
            <span className="text-xs text-slate-500 bg-[#F8FAFC] border border-[#E5E7EB] rounded-full px-3 py-1">
              Est. uncertainty radius: ~{uncertainty_radius_m} m
            </span>
          ) : null}
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          <Link
            to="/map"
            className="inline-flex items-center gap-2 rounded-lg bg-[#2563EB] hover:bg-[#1D4ED8] text-white px-4 py-2 text-sm font-medium shadow-sm transition"
          >
            <MapIcon className="h-4 w-4" />
            View on Map
          </Link>
          <Link
            to="/verify"
            className="inline-flex items-center gap-2 rounded-lg border border-[#E5E7EB] bg-white hover:bg-[#F8FAFC] text-slate-800 px-4 py-2 text-sm font-medium transition"
          >
            <ShieldCheck className="h-4 w-4 text-[#0D9488]" />
            Verify Address
          </Link>
        </div>
      </div>

      {/* Original vs Cleaned Comparison */}
      <div className="card-surface p-6 space-y-4">
        <h2 className="text-base font-semibold text-slate-900 font-heading">
          Original vs. Normalized Address
        </h2>
        <div className="grid md:grid-cols-2 gap-4">
          <div className="rounded-lg border border-[#E5E7EB] bg-[#F8FAFC] p-4">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500 block mb-1">
              Original Input
            </span>
            <p className="text-sm text-slate-800 font-medium">{original_address}</p>
          </div>
          <div className="rounded-lg border border-teal-200 bg-[#F0FDFA]/60 p-4">
            <span className="text-xs font-semibold uppercase tracking-wider text-[#0D9488] block mb-1">
              Cleaned &amp; Normalized
            </span>
            <p className="text-sm text-slate-900 font-medium">{cleaned_address}</p>
          </div>
        </div>

        {cleaning?.diff_items?.length > 0 && (
          <div className="pt-1">
            <span className="text-xs font-medium text-slate-500 block mb-2">
              Normalizations Applied:
            </span>
            <div className="flex flex-wrap gap-2">
              {cleaning.diff_items.map((item, idx) => (
                <span
                  key={idx}
                  className="inline-flex items-center gap-1.5 rounded-md bg-blue-50 border border-blue-100 px-2.5 py-1 text-xs text-blue-900"
                >
                  <CheckCircle2 className="h-3.5 w-3.5 text-[#2563EB]" />
                  {item.reason}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Confidence Breakdown + Warnings */}
      <div className="grid lg:grid-cols-3 gap-6">
        <div className="card-surface p-6 lg:col-span-2 space-y-4">
          <div className="flex flex-col sm:flex-row items-start sm:items-center gap-6">
            <ConfidenceGauge score={confidence.score} label={confidence.label} />
            <div className="space-y-1.5 flex-1">
              <div className="flex items-center gap-2">
                <h3 className="text-base font-semibold text-slate-900 font-heading">
                  Why this score?
                </h3>
                <span className="text-[11px] font-medium text-slate-500 bg-slate-100 px-2 py-0.5 rounded">
                  Heuristic (Uncalibrated)
                </span>
              </div>
              <p className="text-xs text-slate-600 leading-relaxed">{confidence.disclaimer}</p>
              {selected_candidate && (
                <p className="text-xs text-slate-700 pt-1">
                  <strong>Selected OSM Feature:</strong> {selected_candidate.display_name} (
                  {selected_candidate.lat.toFixed(5)}, {selected_candidate.lng.toFixed(5)})
                </p>
              )}
            </div>
          </div>

          <div className="space-y-3 pt-2 border-t border-[#E5E7EB]">
            {confidence.factors.map((f) => {
              const pct = f.max_score ? Math.round((f.score / f.max_score) * 100) : 0;
              return (
                <div key={f.key} className="space-y-1">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-medium text-slate-800">{f.label}</span>
                    <span className="font-semibold text-slate-700">
                      {f.score} / {f.max_score}
                    </span>
                  </div>
                  <div className="h-2 rounded-full bg-slate-100 overflow-hidden">
                    <div
                      className="h-full rounded-full bg-[#2563EB] transition-all duration-500"
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                  <p className="text-xs text-slate-500">{f.explanation}</p>
                </div>
              );
            })}
          </div>
        </div>

        {/* Warnings */}
        <div className="card-surface p-6 space-y-3">
          <h3 className="text-base font-semibold text-slate-900 font-heading flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 text-[#D97706]" />
            Warnings &amp; Flags
          </h3>
          {warnings?.length > 0 ? (
            <ul className="space-y-2.5">
              {warnings.map((w, i) => (
                <li
                  key={i}
                  className="rounded-lg border border-amber-200 bg-[#FEF3C7]/45 px-3 py-2.5 text-xs text-amber-950 leading-relaxed"
                >
                  {w}
                </li>
              ))}
            </ul>
          ) : (
            <div className="rounded-lg border border-emerald-200 bg-[#DCFCE7]/50 px-3 py-3 text-xs text-[#16A34A] flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4 shrink-0" />
              No major inconsistencies detected.
            </div>
          )}

          <div className="pt-2 border-t border-[#E5E7EB] text-xs text-slate-500 flex items-start gap-2">
            <Info className="h-4 w-4 shrink-0 mt-0.5 text-slate-400" />
            <span>
              Low confidence (&lt;60) or approximate-only pins should be confirmed on the Verify page.
            </span>
          </div>
        </div>
      </div>

      {/* Parsed Components & Landmarks */}
      <div className="grid lg:grid-cols-2 gap-6">
        <div className="card-surface p-6 space-y-4">
          <h3 className="text-base font-semibold text-slate-900 font-heading">
            Parsed Address Components
          </h3>
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead>
                <tr className="border-b border-[#E5E7EB] text-xs text-slate-500 uppercase">
                  <th className="py-2 pr-3">Component</th>
                  <th className="py-2 pr-3">Extracted Value</th>
                  <th className="py-2">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E5E7EB]">
                {componentRows.map((row) => (
                  <tr key={row.label}>
                    <td className="py-2.5 pr-3 font-medium text-slate-700">{row.label}</td>
                    <td className="py-2.5 pr-3 text-slate-900">
                      {row.value || <span className="text-slate-400 italic">Not found</span>}
                    </td>
                    <td className="py-2.5">
                      <span
                        className={`inline-block rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize ${
                          STATUS_BADGE[row.status] || STATUS_BADGE.missing
                        }`}
                      >
                        {row.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="card-surface p-6 space-y-4">
          <h3 className="text-base font-semibold text-slate-900 font-heading">
            Extracted Landmarks &amp; OSM Matches
          </h3>
          {landmarks?.length > 0 ? (
            <div className="flex flex-wrap gap-3">
              {landmarks.map((lm, i) => (
                <LandmarkChip key={`${lm.landmark_name}-${i}`} landmark={lm} />
              ))}
            </div>
          ) : (
            <p className="text-sm text-slate-500">
              No explicit landmarks were detected in this address.
            </p>
          )}
        </div>
      </div>

      {/* Raw JSON Viewer */}
      <div className="card-surface overflow-hidden">
        <div className="px-6 py-4 flex items-center justify-between bg-[#F8FAFC] border-b border-[#E5E7EB]">
          <button
            type="button"
            onClick={() => setShowJson((s) => !s)}
            className="flex items-center gap-2 text-sm font-semibold text-slate-800"
          >
            {showJson ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
            Raw Structured JSON Output
          </button>
          <button
            type="button"
            onClick={handleCopyJson}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#E5E7EB] bg-white hover:bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700"
          >
            <Copy className="h-3.5 w-3.5" />
            Copy JSON
          </button>
        </div>
        {showJson && (
          <pre className="p-4 text-xs text-slate-800 bg-white overflow-x-auto max-h-96">
            {JSON.stringify(currentAnalysis, null, 2)}
          </pre>
        )}
      </div>
    </div>
  );
}
