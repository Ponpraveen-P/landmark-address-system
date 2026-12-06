import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Search,
  Trash2,
  Sparkles,
  CheckCircle2,
  Loader2,
  AlertTriangle,
  User,
  Phone,
} from 'lucide-react';
import { SAMPLE_ADDRESSES } from '../data/sampleAddresses';
import { api } from '../services/api';
import { useAnalysis } from '../context/AnalysisContext';

const PIPELINE_STAGES = [
  { key: 'clean', label: 'Cleaning & Normalization' },
  { key: 'parse', label: 'NLP Component Parsing' },
  { key: 'landmarks', label: 'OSM Overpass Landmarks' },
  { key: 'geocode', label: 'Nominatim Geocoding' },
  { key: 'score', label: 'Ranking & Confidence Score' },
];

export default function AddressInputPage() {
  const [address, setAddress] = useState('');
  const [customerName, setCustomerName] = useState('');
  const [customerPhone, setCustomerPhone] = useState('');
  const [selectedSampleId, setSelectedSampleId] = useState('');
  const [loading, setLoading] = useState(false);
  const [stageIndex, setStageIndex] = useState(-1);
  const [errorMsg, setErrorMsg] = useState('');

  const navigate = useNavigate();
  const { setAnalysisResult, pushToast } = useAnalysis();

  useEffect(() => {
    if (!loading) return;
    setStageIndex(0);
    const timers = [
      setTimeout(() => setStageIndex(1), 350),
      setTimeout(() => setStageIndex(2), 900),
      setTimeout(() => setStageIndex(3), 1700),
      setTimeout(() => setStageIndex(4), 2600),
    ];
    return () => timers.forEach(clearTimeout);
  }, [loading]);

  const handleLoadSample = (e) => {
    const id = e.target.value;
    setSelectedSampleId(id);
    const sample = SAMPLE_ADDRESSES.find((s) => s.id === id);
    if (sample) {
      setAddress(sample.address);
      setCustomerName(sample.customerName || '');
      setErrorMsg('');
    }
  };

  const handleClear = () => {
    setAddress('');
    setCustomerName('');
    setCustomerPhone('');
    setSelectedSampleId('');
    setErrorMsg('');
  };

  const handleAnalyze = async (e) => {
    e.preventDefault();
    setErrorMsg('');

    const trimmed = address.trim();
    if (trimmed.length < 3) {
      const msg = 'Please enter a valid address (at least 3 characters) before analyzing.';
      setErrorMsg(msg);
      pushToast(msg, 'warning');
      return;
    }

    setLoading(true);
    try {
      const result = await api.analyzeAddress({
        address: trimmed,
        customer_name: customerName.trim() || null,
        customer_phone: customerPhone.trim() || null,
        save_to_db: true,
        is_sample: Boolean(selectedSampleId),
        include_route: true,
      });
      setStageIndex(PIPELINE_STAGES.length);
      setAnalysisResult(result);
      pushToast('Address analyzed and saved successfully.', 'success');
      navigate('/results');
    } catch (err) {
      const msg = err?.message || 'Address analysis failed.';
      setErrorMsg(msg);
      pushToast(msg, 'error');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div className="card-surface p-6 sm:p-8 space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h2 className="text-xl font-bold text-slate-900 font-heading">
              Analyze Unstructured Address
            </h2>
            <p className="text-sm text-slate-500 mt-0.5">
              Enter a free-text Indian or Tamil Nadu delivery address with local landmarks.
            </p>
          </div>

          <div className="w-full sm:w-72">
            <label htmlFor="sample-select" className="sr-only">
              Load sample address
            </label>
            <select
              id="sample-select"
              value={selectedSampleId}
              onChange={handleLoadSample}
              disabled={loading}
              className="w-full rounded-lg border border-[#E5E7EB] bg-[#F8FAFC] px-3 py-2 text-sm text-slate-700 focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#2563EB]"
            >
              <option value="">Load sample Tamil Nadu address...</option>
              {SAMPLE_ADDRESSES.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.label}
                </option>
              ))}
            </select>
          </div>
        </div>

        <form onSubmit={handleAnalyze} className="space-y-5">
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label htmlFor="address-input" className="text-sm font-medium text-slate-800">
                Delivery Address <span className="text-red-500">*</span>
              </label>
              <span className="text-xs text-slate-500">{address.length} / 600 chars</span>
            </div>
            <textarea
              id="address-input"
              rows={4}
              maxLength={600}
              value={address}
              onChange={(e) => {
                setAddress(e.target.value);
                if (errorMsg) setErrorMsg('');
              }}
              disabled={loading}
              placeholder="e.g., No 7B, Kamarajar Rd, near Periyar Bus Stand, behind Meenakshi Temple, Madurai 625001"
              className="w-full rounded-lg border border-[#E5E7EB] bg-white px-4 py-3 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-[#2563EB]"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label htmlFor="customer-name" className="text-xs font-medium text-slate-600 block mb-1">
                Customer Name (optional)
              </label>
              <div className="relative">
                <User className="h-4 w-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  id="customer-name"
                  type="text"
                  value={customerName}
                  onChange={(e) => setCustomerName(e.target.value)}
                  disabled={loading}
                  placeholder="e.g., Karthik S"
                  className="w-full pl-9 pr-3 py-2 text-sm rounded-lg border border-[#E5E7EB] focus:outline-none focus:ring-2 focus:ring-[#2563EB]"
                />
              </div>
            </div>

            <div>
              <label htmlFor="customer-phone" className="text-xs font-medium text-slate-600 block mb-1">
                Phone Number (optional)
              </label>
              <div className="relative">
                <Phone className="h-4 w-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  id="customer-phone"
                  type="tel"
                  value={customerPhone}
                  onChange={(e) => setCustomerPhone(e.target.value)}
                  disabled={loading}
                  placeholder="e.g., +91 98765 43210"
                  className="w-full pl-9 pr-3 py-2 text-sm rounded-lg border border-[#E5E7EB] focus:outline-none focus:ring-2 focus:ring-[#2563EB]"
                />
              </div>
            </div>
          </div>

          {errorMsg && (
            <div
              role="alert"
              className="flex items-start gap-2.5 rounded-lg border border-red-200 bg-[#FEE2E2]/60 px-4 py-3 text-sm text-[#DC2626]"
            >
              <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
              <span>{errorMsg}</span>
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
            <button
              type="button"
              onClick={handleClear}
              disabled={loading}
              className="inline-flex items-center gap-2 rounded-lg border border-[#E5E7EB] bg-white hover:bg-[#F8FAFC] px-4 py-2 text-sm font-medium text-slate-700 transition disabled:opacity-50"
            >
              <Trash2 className="h-4 w-4" />
              Clear
            </button>

            <button
              type="submit"
              disabled={loading}
              className="inline-flex items-center gap-2 rounded-lg bg-[#2563EB] hover:bg-[#1D4ED8] text-white font-medium px-6 py-2.5 text-sm shadow-sm transition disabled:opacity-60 focus:outline-none focus:ring-2 focus:ring-[#2563EB] focus:ring-offset-2"
            >
              {loading ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Analyzing Pipeline...
                </>
              ) : (
                <>
                  <Search className="h-4 w-4" />
                  Analyze Address
                </>
              )}
            </button>
          </div>
        </form>
      </div>

      {/* Live Pipeline Stepper */}
      {loading && (
        <div className="card-surface p-6 space-y-4">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-900">
            <Sparkles className="h-4 w-4 text-[#2563EB]" />
            Running Real-Time NLP &amp; OpenStreetMap Pipeline
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-5 gap-3">
            {PIPELINE_STAGES.map((stage, idx) => {
              const done = stageIndex > idx;
              const active = stageIndex === idx;
              return (
                <div
                  key={stage.key}
                  className={`rounded-lg border p-3 text-xs transition ${
                    done
                      ? 'border-teal-200 bg-[#F0FDFA] text-teal-900'
                      : active
                      ? 'border-blue-300 bg-[#EFF6FF] text-[#2563EB]'
                      : 'border-[#E5E7EB] bg-[#F8FAFC] text-slate-500'
                  }`}
                >
                  <div className="flex items-center gap-1.5 font-semibold mb-1">
                    {done ? (
                      <CheckCircle2 className="h-3.5 w-3.5 text-[#0D9488]" />
                    ) : active ? (
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    ) : (
                      <span className="h-2 w-2 rounded-full bg-slate-300" />
                    )}
                    Step {idx + 1}
                  </div>
                  <div>{stage.label}</div>
                </div>
              );
            })}
          </div>
          <p className="text-xs text-slate-500">
            Note: Respects OpenStreetMap Nominatim 1 request/second rate limit; cached queries return immediately.
          </p>
        </div>
      )}
    </div>
  );
}
