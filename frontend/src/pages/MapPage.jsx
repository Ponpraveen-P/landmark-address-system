import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Maximize2,
  Minimize2,
  MapPin,
  Navigation,
  ShieldCheck,
  Layers,
  Check,
  Info,
} from 'lucide-react';
import { useAnalysis } from '../context/AnalysisContext';
import LeafletMapView from '../components/LeafletMapView';
import { api } from '../services/api';

export default function MapPage() {
  const {
    currentAnalysis,
    selectedCandidate,
    setSelectedCandidate,
    pushToast,
  } = useAnalysis();

  const [fullscreen, setFullscreen] = useState(false);
  const [manualCoord, setManualCoord] = useState(null);
  const [savingCorrection, setSavingCorrection] = useState(false);
  const [layers, setLayers] = useState({
    landmarks: true,
    alternatives: true,
    uncertainty: true,
    distanceLines: true,
    route: true,
  });

  if (!currentAnalysis) {
    return (
      <div className="card-surface p-10 text-center max-w-lg mx-auto space-y-4">
        <MapPin className="h-10 w-10 text-[#2563EB] mx-auto" />
        <h2 className="text-lg font-semibold text-slate-900 font-heading">No Active Map Session</h2>
        <p className="text-sm text-slate-500">
          Analyze an address first to inspect predicted coordinates, OpenStreetMap landmarks,
          uncertainty radius, and candidate rankings.
        </p>
        <Link
          to="/input"
          className="inline-flex items-center gap-2 rounded-lg bg-[#2563EB] hover:bg-[#1D4ED8] text-white px-5 py-2.5 text-sm font-medium"
        >
          Go to Address Input
        </Link>
      </div>
    );
  }

  const {
    address_id,
    candidates = [],
    landmarks = [],
    uncertainty_radius_m,
    route,
    cleaned_address,
  } = currentAnalysis;

  const toggleLayer = (key) => {
    setLayers((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  const handleSaveManualPin = async () => {
    if (!manualCoord || !address_id) return;
    setSavingCorrection(true);
    try {
      await api.verifyAddress(address_id, {
        action: 'correct_location',
        verified_address: cleaned_address,
        verified_lat: manualCoord.lat,
        verified_lng: manualCoord.lng,
        notes: 'Pin adjusted interactively on Map page',
      });
      pushToast('Corrected pin saved separately in verification records.', 'success');
    } catch (err) {
      pushToast(err.message || 'Failed to save corrected location.', 'error');
    } finally {
      setSavingCorrection(false);
    }
  };

  return (
    <div className={fullscreen ? 'fixed inset-0 z-50 bg-white p-4 overflow-auto' : 'space-y-5'}>
      {/* Toolbar */}
      <div className="card-surface p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-3 text-xs">
          <span className="font-semibold text-slate-700 flex items-center gap-1.5">
            <Layers className="h-4 w-4 text-[#2563EB]" />
            Layers:
          </span>
          {[
            { key: 'landmarks', label: 'Landmarks (Teal)' },
            { key: 'alternatives', label: 'Alternatives (Amber)' },
            { key: 'uncertainty', label: 'Uncertainty Circle' },
            { key: 'distanceLines', label: 'Distance Lines' },
            { key: 'route', label: 'Hub Route' },
          ].map((item) => (
            <label
              key={item.key}
              className="inline-flex items-center gap-1.5 cursor-pointer select-none text-slate-700"
            >
              <input
                type="checkbox"
                checked={layers[item.key]}
                onChange={() => toggleLayer(item.key)}
                className="rounded border-slate-300 text-[#2563EB] focus:ring-[#2563EB]"
              />
              {item.label}
            </label>
          ))}
        </div>

        <div className="flex items-center gap-2">
          <Link
            to="/verify"
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#E5E7EB] bg-white hover:bg-[#F8FAFC] px-3 py-1.5 text-xs font-medium text-slate-700"
          >
            <ShieldCheck className="h-4 w-4 text-[#0D9488]" />
            Verify Flow
          </Link>
          <button
            type="button"
            onClick={() => setFullscreen((f) => !f)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#E5E7EB] bg-white hover:bg-[#F8FAFC] px-3 py-1.5 text-xs font-medium text-slate-700"
          >
            {fullscreen ? <Minimize2 className="h-4 w-4" /> : <Maximize2 className="h-4 w-4" />}
            {fullscreen ? 'Exit Fullscreen' : 'Fullscreen'}
          </button>
        </div>
      </div>

      {/* Main Map + Candidate Panel */}
      <div className="grid lg:grid-cols-3 gap-5">
        <div className="lg:col-span-2 space-y-3">
          <LeafletMapView
            selectedCandidate={selectedCandidate}
            candidates={candidates}
            landmarks={landmarks}
            uncertaintyRadiusM={uncertainty_radius_m || 350}
            confirmedLocation={manualCoord}
            route={route}
            layers={layers}
            allowCorrection={true}
            onPickLocation={(lat, lng) => setManualCoord({ lat, lng })}
            heightClass={fullscreen ? 'h-[72vh]' : 'h-[520px]'}
          />

          {/* Legend & Manual Correction Bar */}
          <div className="card-surface p-3.5 flex flex-wrap items-center justify-between gap-3 text-xs">
            <div className="flex flex-wrap items-center gap-4 text-slate-600">
              <span className="inline-flex items-center gap-1.5">
                <span className="h-2.5 w-2.5 rounded-full bg-[#2563EB]" /> Predicted
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="h-2.5 w-2.5 rounded-full bg-[#0D9488]" /> OSM Landmark
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="h-2.5 w-2.5 rounded-full bg-[#F59E0B]" /> Alternative
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="h-2.5 w-2.5 rounded-full bg-[#16A34A]" /> User-Confirmed
              </span>
            </div>

            {manualCoord ? (
              <div className="flex items-center gap-2">
                <span className="text-[#16A34A] font-medium">
                  Picked: {manualCoord.lat.toFixed(5)}, {manualCoord.lng.toFixed(5)}
                </span>
                {address_id && (
                  <button
                    type="button"
                    onClick={handleSaveManualPin}
                    disabled={savingCorrection}
                    className="inline-flex items-center gap-1 rounded-lg bg-[#16A34A] hover:bg-emerald-700 text-white px-3 py-1.5 font-medium"
                  >
                    <Check className="h-3.5 w-3.5" />
                    {savingCorrection ? 'Saving...' : 'Confirm Corrected Pin'}
                  </button>
                )}
              </div>
            ) : (
              <span className="text-slate-500">
                Tip: Click anywhere on the map or drag the pin to correct the delivery location.
              </span>
            )}
          </div>

          {/* Route Status */}
          {route && (
            <div className="rounded-xl border border-[#E5E7EB] bg-[#F8FAFC] px-4 py-3 text-xs flex items-center justify-between gap-2">
              <div className="flex items-center gap-2 text-slate-700">
                <Navigation className="h-4 w-4 text-[#2563EB] shrink-0" />
                <span>{route.message}</span>
              </div>
              {route.available && route.distance_m ? (
                <span className="font-semibold text-slate-900 shrink-0">
                  {(route.distance_m / 1000).toFixed(1)} km &bull;{' '}
                  {Math.round((route.duration_sec || 0) / 60)} min
                </span>
              ) : null}
            </div>
          )}
        </div>

        {/* Ranked Candidate List Panel */}
        <div className="card-surface p-4 space-y-3 h-fit">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-900 font-heading">
              Ranked Candidates ({candidates.length})
            </h3>
            <span className="text-[11px] text-slate-500">Click to fly map</span>
          </div>

          {candidates.length === 0 ? (
            <div className="rounded-lg border border-amber-200 bg-[#FEF3C7]/50 p-4 text-xs text-amber-950 flex items-start gap-2">
              <Info className="h-4 w-4 shrink-0 mt-0.5 text-[#D97706]" />
              <span>
                No Nominatim candidates were found. Click directly on the map to manually drop a
                verified delivery pin.
              </span>
            </div>
          ) : (
            <div className="space-y-2.5 max-h-[500px] overflow-y-auto pr-1">
              {candidates.map((cand) => {
                const isActive =
                  selectedCandidate &&
                  cand.lat === selectedCandidate.lat &&
                  cand.lng === selectedCandidate.lng;
                return (
                  <button
                    key={`${cand.rank_order}-${cand.lat}`}
                    type="button"
                    onClick={() => setSelectedCandidate(cand)}
                    className={`w-full text-left rounded-xl border p-3 transition ${
                      isActive
                        ? 'border-[#2563EB] bg-[#EFF6FF]/60 ring-1 ring-[#2563EB]'
                        : 'border-[#E5E7EB] bg-white hover:bg-[#F8FAFC]'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2 mb-1">
                      <span className="text-xs font-bold text-[#2563EB]">
                        #{cand.rank_order} &bull; {cand.address_type || 'location'}
                      </span>
                      <span className="text-xs font-semibold text-slate-800 bg-slate-100 px-2 py-0.5 rounded">
                        Score {cand.candidate_score}/100
                      </span>
                    </div>
                    <p className="text-xs text-slate-800 line-clamp-2 font-medium">
                      {cand.display_name}
                    </p>
                    <p className="text-[11px] text-slate-500 mt-1">{cand.score_reason}</p>
                    {cand.distance_to_landmarks_m != null && (
                      <p className="text-[11px] text-[#0D9488] font-medium mt-1">
                        Avg distance to landmarks: {Math.round(cand.distance_to_landmarks_m)} m
                      </p>
                    )}
                  </button>
                );
              })}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
