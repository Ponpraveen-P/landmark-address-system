import React, { useEffect, useState, useCallback } from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  LineChart,
  Line,
  Legend,
} from 'recharts';
import {
  Download,
  Play,
  Loader2,
  Database,
  CheckCircle2,
  AlertTriangle,
  HelpCircle,
  Activity,
} from 'lucide-react';
import { api } from '../services/api';
import { useAnalysis } from '../context/AnalysisContext';

const CONF_COLORS = {
  High: '#16A34A',
  Medium: '#D97706',
  Low: '#DC2626',
};

const VERIF_COLORS = ['#2563EB', '#16A34A', '#0D9488', '#DC2626'];

export default function AnalyticsPage() {
  const { pushToast } = useAnalysis();
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);

  const [evalReport, setEvalReport] = useState(null);
  const [evalLoading, setEvalLoading] = useState(false);

  const fetchSummary = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.getAnalyticsSummary({ start_date: startDate, end_date: endDate });
      setSummary(data);
    } catch (err) {
      pushToast(err.message || 'Failed to load analytics.', 'error');
    } finally {
      setLoading(false);
    }
  }, [startDate, endDate, pushToast]);

  const handleRunEval = useCallback(
    async (live = false) => {
      setEvalLoading(true);
      try {
        const res = await api.runEvaluation(live, live ? 6 : null);
        setEvalReport(res);
        pushToast(
          live
            ? 'Live OSM + parser evaluation complete (6 sample test cases).'
            : 'Offline NLP component extraction evaluation complete.',
          'success'
        );
      } catch (err) {
        pushToast(err.message || 'Evaluation failed.', 'error');
      } finally {
        setEvalLoading(false);
      }
    },
    [pushToast]
  );

  useEffect(() => {
    fetchSummary();
    handleRunEval(false);
  }, [fetchSummary, handleRunEval]);

  const kpis = summary?.kpis || {};

  return (
    <div className="space-y-6">
      {/* Filter & Export Bar */}
      <div className="card-surface p-4 flex flex-wrap items-end justify-between gap-4">
        <div className="flex flex-wrap items-end gap-3">
          <div>
            <label className="text-xs font-medium text-slate-600 block mb-1">Start Date</label>
            <input
              type="date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="rounded-lg border border-[#E5E7EB] px-3 py-1.5 text-sm"
            />
          </div>
          <div>
            <label className="text-xs font-medium text-slate-600 block mb-1">End Date</label>
            <input
              type="date"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="rounded-lg border border-[#E5E7EB] px-3 py-1.5 text-sm"
            />
          </div>
          <button
            type="button"
            onClick={fetchSummary}
            className="rounded-lg bg-[#2563EB] hover:bg-[#1D4ED8] text-white px-4 py-2 text-sm font-medium"
          >
            Apply Filter
          </button>
        </div>

        <a
          href={api.exportCsvUrl({ start_date: startDate, end_date: endDate })}
          className="inline-flex items-center gap-2 rounded-lg border border-[#E5E7EB] bg-white hover:bg-[#F8FAFC] px-4 py-2 text-sm font-medium text-slate-700"
        >
          <Download className="h-4 w-4" />
          Export CSV
        </a>
      </div>

      {/* KPI Cards */}
      {loading ? (
        <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
          {[...Array(5)].map((_, i) => (
            <div key={i} className="card-surface p-5 h-24 animate-pulse bg-slate-50" />
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
          <div className="card-surface p-5">
            <div className="flex items-center justify-between text-xs text-slate-500">
              <span>Total Processed</span>
              <Database className="h-4 w-4 text-[#2563EB]" />
            </div>
            <div className="text-2xl font-bold text-slate-900 font-heading mt-2">
              {kpis.total_addresses ?? 0}
            </div>
          </div>

          <div className="card-surface p-5">
            <div className="flex items-center justify-between text-xs text-slate-500">
              <span>Geocoded</span>
              <CheckCircle2 className="h-4 w-4 text-[#16A34A]" />
            </div>
            <div className="text-2xl font-bold text-slate-900 font-heading mt-2">
              {kpis.successfully_geocoded ?? 0}
            </div>
          </div>

          <div className="card-surface p-5">
            <div className="flex items-center justify-between text-xs text-slate-500">
              <span>Success Rate</span>
              <Activity className="h-4 w-4 text-[#0D9488]" />
            </div>
            <div className="text-2xl font-bold text-slate-900 font-heading mt-2">
              {kpis.geocoding_success_rate_pct ?? 0}%
            </div>
          </div>

          <div className="card-surface p-5">
            <div className="flex items-center justify-between text-xs text-slate-500">
              <span>Low Confidence</span>
              <AlertTriangle className="h-4 w-4 text-[#DC2626]" />
            </div>
            <div className="text-2xl font-bold text-[#DC2626] font-heading mt-2">
              {kpis.low_confidence_count ?? 0}
            </div>
          </div>

          <div className="card-surface p-5">
            <div className="flex items-center justify-between text-xs text-slate-500">
              <span>Needs Confirmation</span>
              <HelpCircle className="h-4 w-4 text-[#D97706]" />
            </div>
            <div className="text-2xl font-bold text-[#D97706] font-heading mt-2">
              {kpis.needing_customer_confirmation ?? 0}
            </div>
          </div>
        </div>
      )}

      {/* Charts */}
      <div className="grid lg:grid-cols-2 gap-6">
        <div className="card-surface p-6 space-y-3">
          <h3 className="text-sm font-semibold text-slate-900 font-heading">
            Confidence Distribution
          </h3>
          {summary?.confidence_distribution?.length ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={summary.confidence_distribution}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                  <XAxis dataKey="label" tick={{ fontSize: 12, fill: '#475569' }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: '#475569' }} />
                  <Tooltip />
                  <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                    {summary.confidence_distribution.map((entry, idx) => (
                      <Cell key={idx} fill={CONF_COLORS[entry.label] || '#2563EB'} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="text-xs text-slate-500 py-16 text-center">
              No address records yet. Analyze some addresses to populate charts.
            </p>
          )}
        </div>

        <div className="card-surface p-6 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-900 font-heading">
              Landmark Type Frequency &amp; OSM Match
            </h3>
            {kpis.landmark_match_rate_pct != null && (
              <span className="text-xs font-semibold text-[#0D9488] bg-[#F0FDFA] px-2.5 py-0.5 rounded-full">
                Match rate: {kpis.landmark_match_rate_pct}%
              </span>
            )}
          </div>
          {summary?.landmark_type_frequency?.length ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={summary.landmark_type_frequency}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                  <XAxis dataKey="type" tick={{ fontSize: 11, fill: '#475569' }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: '#475569' }} />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="total" name="Extracted" fill="#94A3B8" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="matched" name="OSM Matched" fill="#0D9488" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="text-xs text-slate-500 py-16 text-center">No landmarks recorded yet.</p>
          )}
        </div>

        <div className="card-surface p-6 space-y-3">
          <h3 className="text-sm font-semibold text-slate-900 font-heading">Daily Volume</h3>
          {summary?.daily_volume?.length ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={summary.daily_volume}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" />
                  <XAxis dataKey="day" tick={{ fontSize: 11, fill: '#475569' }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: '#475569' }} />
                  <Tooltip />
                  <Line type="monotone" dataKey="count" stroke="#2563EB" strokeWidth={2.5} dot={{ r: 4 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="text-xs text-slate-500 py-16 text-center">No daily history yet.</p>
          )}
        </div>

        <div className="card-surface p-6 space-y-3">
          <h3 className="text-sm font-semibold text-slate-900 font-heading">
            Verification Outcomes
          </h3>
          {summary?.verification_outcomes?.length ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={summary.verification_outcomes}
                    dataKey="count"
                    nameKey="status"
                    cx="50%"
                    cy="50%"
                    outerRadius={85}
                    label
                  >
                    {summary.verification_outcomes.map((_, idx) => (
                      <Cell key={idx} fill={VERIF_COLORS[idx % VERIF_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="text-xs text-slate-500 py-16 text-center">No verification records yet.</p>
          )}
        </div>
      </div>

      {/* Benchmark Evaluation Section */}
      <div className="card-surface p-6 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-slate-900 font-heading">
              Test Dataset Evaluation (dataset/test_addresses.csv)
            </h2>
            <p className="text-xs text-slate-500">
              Precision, Recall, F1 for NLP component extraction + optional live OSM geocoding distance error.
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              disabled={evalLoading}
              onClick={() => handleRunEval(false)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[#E5E7EB] bg-white hover:bg-[#F8FAFC] px-3 py-2 text-xs font-medium text-slate-700"
            >
              {evalLoading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Play className="h-3.5 w-3.5" />}
              Run Offline Parser Eval
            </button>
            <button
              type="button"
              disabled={evalLoading}
              onClick={() => handleRunEval(true)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-[#2563EB] hover:bg-[#1D4ED8] text-white px-3 py-2 text-xs font-medium"
            >
              {evalLoading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Play className="h-3.5 w-3.5" />}
              Run Live OSM Eval (6 cases)
            </button>
          </div>
        </div>

        {evalReport && (
          <div className="space-y-5">
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
              <div className="rounded-lg bg-[#F8FAFC] border border-[#E5E7EB] p-3.5">
                <span className="text-xs text-slate-500 block">Component Micro F1</span>
                <span className="text-xl font-bold text-slate-900">
                  {(evalReport.component_extraction.micro_f1 * 100).toFixed(1)}%
                </span>
                <span className="text-[11px] text-slate-500 block mt-0.5">
                  P={evalReport.component_extraction.micro_precision} / R={evalReport.component_extraction.micro_recall}
                </span>
              </div>

              <div className="rounded-lg bg-[#F8FAFC] border border-[#E5E7EB] p-3.5">
                <span className="text-xs text-slate-500 block">Landmark Extraction Acc.</span>
                <span className="text-xl font-bold text-[#0D9488]">
                  {evalReport.landmark_extraction_accuracy != null
                    ? `${(evalReport.landmark_extraction_accuracy * 100).toFixed(1)}%`
                    : 'N/A'}
                </span>
              </div>

              <div className="rounded-lg bg-[#F8FAFC] border border-[#E5E7EB] p-3.5">
                <span className="text-xs text-slate-500 block">Mean / Median Error</span>
                <span className="text-xl font-bold text-slate-900">
                  {evalReport.mean_distance_error_m != null
                    ? `${evalReport.mean_distance_error_m}m / ${evalReport.median_distance_error_m}m`
                    : 'Not run (offline)'}
                </span>
              </div>

              <div className="rounded-lg bg-[#F8FAFC] border border-[#E5E7EB] p-3.5">
                <span className="text-xs text-slate-500 block">Manual Verification %</span>
                <span className="text-xl font-bold text-slate-900">
                  {evalReport.manual_verification_pct != null
                    ? `${evalReport.manual_verification_pct}%`
                    : 'Not run (offline)'}
                </span>
              </div>
            </div>

            {/* Honest Delivery Failure Reduction Card */}
            <div className="rounded-xl border border-[#E5E7EB] bg-[#F8FAFC] p-4 space-y-1.5 text-xs">
              <div className="font-semibold text-slate-900">
                Delivery Failure Reduction (Dataset Estimate Only)
              </div>
              {evalReport.delivery_failure_reduction_estimate?.status === 'computed' ? (
                <div className="space-y-1 text-slate-700">
                  <p>
                    Estimated preventable failure coverage:{' '}
                    <strong className="text-[#0D9488]">
                      {evalReport.delivery_failure_reduction_estimate.estimated_preventable_failure_rate_pct}%
                    </strong>
                  </p>
                  <p className="text-slate-500">
                    Formula: <code>{evalReport.delivery_failure_reduction_estimate.formula}</code>
                  </p>
                  <ul className="list-disc pl-4 text-slate-500">
                    {evalReport.delivery_failure_reduction_estimate.assumptions.map((a, i) => (
                      <li key={i}>{a}</li>
                    ))}
                  </ul>
                </div>
              ) : (
                <p className="text-slate-600">
                  {evalReport.delivery_failure_reduction_estimate?.message || 'Not enough data'}
                </p>
              )}
            </div>

            {/* Per-Field Table */}
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead>
                  <tr className="border-b border-[#E5E7EB] text-slate-500 uppercase">
                    <th className="py-2 pr-4">Field</th>
                    <th className="py-2 pr-4">Precision</th>
                    <th className="py-2 pr-4">Recall</th>
                    <th className="py-2 pr-4">F1</th>
                    <th className="py-2">TP / FP / FN</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E5E7EB]">
                  {Object.entries(evalReport.component_extraction.per_field).map(([field, s]) => (
                    <tr key={field}>
                      <td className="py-2 pr-4 font-medium text-slate-800 capitalize">
                        {field.replace('_', ' ')}
                      </td>
                      <td className="py-2 pr-4">{s.precision.toFixed(3)}</td>
                      <td className="py-2 pr-4">{s.recall.toFixed(3)}</td>
                      <td className="py-2 pr-4 font-semibold text-[#2563EB]">{s.f1.toFixed(3)}</td>
                      <td className="py-2 text-slate-500">
                        {s.tp} / {s.fp} / {s.fn}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
