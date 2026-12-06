import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  CheckCircle2,
  MapPin,
  RefreshCw,
  XCircle,
  AlertTriangle,
  ShieldCheck,
} from 'lucide-react';
import { useAnalysis } from '../context/AnalysisContext';
import { api } from '../services/api';
import { ConfidenceBadge } from '../components/ConfidenceGauge';
import LeafletMapView from '../components/LeafletMapView';

export default function VerifyPage() {
  const { currentAnalysis, setAnalysisResult, pushToast } = useAnalysis();
  const [selectedCandId, setSelectedCandId] = useState(
    currentAnalysis?.selected_candidate?.id || null
  );
  const [pickedCoord, setPickedCoord] = useState(
    currentAnalysis?.selected_candidate
      ? {
          lat: currentAnalysis.selected_candidate.lat,
          lng: currentAnalysis.selected_candidate.lng,
        }
      : null
  );
  const [extraAddress, setExtraAddress] = useState(
    currentAnalysis?.cleaned_address || ''
  );
  const [followupAnswers, setFollowupAnswers] = useState({});
  const [notes, setNotes] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [savedRecord, setSavedRecord] = useState(null);

  if (!currentAnalysis) {
    return (
      <div className="card-surface p-10 text-center max-w-lg mx-auto space-y-4">
        <ShieldCheck className="h-10 w-10 text-[#0D9488] mx-auto" />
        <h2 className="text-lg font-semibold text-slate-900 font-heading">
          No Address Selected for Verification
        </h2>
        <p className="text-sm text-slate-500">
          Analyze an address first or pick a pending record from History to verify or correct it.
        </p>
        <div className="flex justify-center gap-3">
          <Link
            to="/input"
            className="rounded-lg bg-[#2563EB] text-white px-4 py-2 text-sm font-medium"
          >
            Analyze Address
          </Link>
          <Link
            to="/history"
            className="rounded-lg border border-[#E5E7EB] px-4 py-2 text-sm font-medium text-slate-700"
          >
            Open History
          </Link>
        </div>
      </div>
    );
  }

  const {
    address_id,
    original_address,
    cleaned_address,
    confidence,
    warnings = [],
    followup_questions = [],
    candidates = [],
    landmarks = [],
  } = currentAnalysis;

  const submitAction = async (action) => {
    if (!address_id) {
      pushToast('This analysis was not saved to DB yet. Run Analyze Address first.', 'warning');
      return;
    }
    setSubmitting(true);
    try {
      const res = await api.verifyAddress(address_id, {
        action,
        verified_address: extraAddress.trim() || cleaned_address,
        verified_lat: pickedCoord?.lat ?? null,
        verified_lng: pickedCoord?.lng ?? null,
        selected_candidate_id: selectedCandId,
        followup_answers: followupAnswers,
        notes: notes.trim() || null,
        verified_by: 'customer',
      });
      setSavedRecord(res);
      if (res.reanalyzed_preview) {
        setAnalysisResult({ ...res.reanalyzed_preview, address_id });
      }
      pushToast(`Verification saved with status: ${res.status}`, 'success');
    } catch (err) {
      pushToast(err.message || 'Verification failed.', 'error');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header Summary */}
      <div className="card-surface p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Original Input (Preserved Immutable)
            </span>
            <ConfidenceBadge label={confidence.label} score={confidence.score} />
          </div>
          <p className="text-sm font-medium text-slate-900">{original_address}</p>
        </div>
        {savedRecord && (
          <span className="inline-flex items-center gap-1.5 rounded-full bg-[#DCFCE7] text-[#16A34A] px-3 py-1 text-xs font-semibold">
            <CheckCircle2 className="h-4 w-4" />
            Saved: {savedRecord.status}
          </span>
        )}
      </div>

      {/* Follow-up Questions & Warnings */}
      {(warnings.length > 0 || followup_questions.length > 0) && (
        <div className="card-surface p-6 space-y-4">
          <h2 className="text-base font-semibold text-slate-900 font-heading flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 text-[#D97706]" />
            Targeted Follow-Up Questions
          </h2>

          {followup_questions.length > 0 ? (
            <div className="space-y-4">
              {followup_questions.map((q) => (
                <div key={q.id} className="rounded-lg border border-[#E5E7EB] bg-[#F8FAFC] p-4 space-y-2">
                  <p className="text-sm font-medium text-slate-900">{q.question}</p>
                  <p className="text-xs text-slate-500">{q.reason}</p>
                  {q.options?.length > 0 ? (
                    <div className="flex flex-wrap gap-2 pt-1">
                      {q.options.map((opt) => (
                        <button
                          key={opt}
                          type="button"
                          onClick={() =>
                            setFollowupAnswers((prev) => ({ ...prev, [q.id]: opt }))
                          }
                          className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
                            followupAnswers[q.id] === opt
                              ? 'border-[#2563EB] bg-[#EFF6FF] text-[#2563EB]'
                              : 'border-[#E5E7EB] bg-white text-slate-700 hover:bg-slate-50'
                          }`}
                        >
                          {opt}
                        </button>
                      ))}
                    </div>
                  ) : (
                    <input
                      type="text"
                      value={followupAnswers[q.id] || ''}
                      onChange={(e) =>
                        setFollowupAnswers((prev) => ({ ...prev, [q.id]: e.target.value }))
                      }
                      placeholder="Type clarification here..."
                      className="w-full sm:max-w-md rounded-lg border border-[#E5E7EB] bg-white px-3 py-1.5 text-sm"
                    />
                  )}
                </div>
              ))}
            </div>
          ) : (
            <ul className="space-y-2 text-xs text-amber-900">
              {warnings.map((w, i) => (
                <li key={i} className="rounded-lg bg-[#FEF3C7]/50 border border-amber-200 px-3 py-2">
                  {w}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      {/* Candidate Selection Cards with Mini Map */}
      <div className="grid lg:grid-cols-2 gap-6">
        <div className="card-surface p-6 space-y-4">
          <h3 className="text-base font-semibold text-slate-900 font-heading">
            1. Select or Adjust Location Pin
          </h3>
          <LeafletMapView
            selectedCandidate={
              candidates.find((c) => c.id === selectedCandId) || candidates[0] || null
            }
            candidates={candidates}
            landmarks={landmarks}
            confirmedLocation={pickedCoord}
            allowCorrection={true}
            onPickLocation={(lat, lng) => setPickedCoord({ lat, lng })}
            heightClass="h-72"
            zoom={15}
          />
          <p className="text-xs text-slate-500">
            Click on the mini map or drag the green marker to set the exact verified location.
            {pickedCoord
              ? ` Selected: ${pickedCoord.lat.toFixed(5)}, ${pickedCoord.lng.toFixed(5)}`
              : ''}
          </p>

          {candidates.length > 0 && (
            <div className="space-y-2 max-h-56 overflow-y-auto">
              {candidates.map((cand) => (
                <button
                  key={`${cand.rank_order}-${cand.lat}`}
                  type="button"
                  onClick={() => {
                    setSelectedCandId(cand.id || null);
                    setPickedCoord({ lat: cand.lat, lng: cand.lng });
                  }}
                  className={`w-full text-left rounded-lg border p-3 text-xs transition ${
                    pickedCoord &&
                    Math.abs(pickedCoord.lat - cand.lat) < 1e-5 &&
                    Math.abs(pickedCoord.lng - cand.lng) < 1e-5
                      ? 'border-[#0D9488] bg-[#F0FDFA]'
                      : 'border-[#E5E7EB] hover:bg-[#F8FAFC]'
                  }`}
                >
                  <div className="font-semibold text-slate-900">
                    Candidate #{cand.rank_order} (Score {cand.candidate_score}/100)
                  </div>
                  <div className="text-slate-600 mt-0.5">{cand.display_name}</div>
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Verified Address Form & Actions */}
        <div className="card-surface p-6 space-y-4">
          <h3 className="text-base font-semibold text-slate-900 font-heading">
            2. Verified Address Record (Stored Separately)
          </h3>

          <div>
            <label className="text-xs font-medium text-slate-700 block mb-1">
              Verified / Corrected Address Text
            </label>
            <textarea
              rows={3}
              value={extraAddress}
              onChange={(e) => setExtraAddress(e.target.value)}
              className="w-full rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2563EB]"
            />
          </div>

          <div>
            <label className="text-xs font-medium text-slate-700 block mb-1">
              Delivery / Verification Notes (optional)
            </label>
            <input
              type="text"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="e.g., Blue gate next to Sri Murugan Temple arch"
              className="w-full rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2563EB]"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2">
            <button
              type="button"
              disabled={submitting}
              onClick={() => submitAction('confirm')}
              className="inline-flex items-center justify-center gap-2 rounded-lg bg-[#16A34A] hover:bg-emerald-700 text-white px-4 py-2.5 text-sm font-medium transition disabled:opacity-50"
            >
              <CheckCircle2 className="h-4 w-4" />
              Confirm Location
            </button>

            <button
              type="button"
              disabled={submitting}
              onClick={() => submitAction('correct_location')}
              className="inline-flex items-center justify-center gap-2 rounded-lg bg-[#2563EB] hover:bg-[#1D4ED8] text-white px-4 py-2.5 text-sm font-medium transition disabled:opacity-50"
            >
              <MapPin className="h-4 w-4" />
              Save Corrected Pin
            </button>

            <button
              type="button"
              disabled={submitting}
              onClick={() => submitAction('add_details')}
              className="inline-flex items-center justify-center gap-2 rounded-lg border border-[#E5E7EB] bg-white hover:bg-[#F8FAFC] text-slate-800 px-4 py-2.5 text-sm font-medium transition disabled:opacity-50"
            >
              <RefreshCw className="h-4 w-4 text-[#0D9488]" />
              Add Details &amp; Re-Run
            </button>

            <button
              type="button"
              disabled={submitting}
              onClick={() => submitAction('reject')}
              className="inline-flex items-center justify-center gap-2 rounded-lg border border-red-200 bg-[#FEE2E2]/50 hover:bg-[#FEE2E2] text-[#DC2626] px-4 py-2.5 text-sm font-medium transition disabled:opacity-50"
            >
              <XCircle className="h-4 w-4" />
              Reject Address
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
