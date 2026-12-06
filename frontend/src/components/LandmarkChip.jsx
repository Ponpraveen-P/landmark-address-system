import React from 'react';
import {
  Bus,
  GraduationCap,
  Cross,
  Landmark,
  TrainFront,
  Store,
  Shield,
  Fuel,
  Building2,
  MapPin,
  CheckCircle2,
  HelpCircle,
} from 'lucide-react';

const TYPE_META = {
  bus_stand: { label: 'Bus Stand', Icon: Bus },
  school: { label: 'School / College', Icon: GraduationCap },
  hospital: { label: 'Hospital', Icon: Cross },
  bank: { label: 'Bank / ATM', Icon: Landmark },
  temple: { label: 'Temple / Worship', Icon: Building2 },
  railway_station: { label: 'Railway Station', Icon: TrainFront },
  market: { label: 'Market', Icon: Store },
  police_station: { label: 'Police Station', Icon: Shield },
  petrol_bunk: { label: 'Petrol Bunk', Icon: Fuel },
  government: { label: 'Govt Office', Icon: Building2 },
  other: { label: 'Landmark', Icon: MapPin },
};

export default function LandmarkChip({ landmark }) {
  const meta = TYPE_META[landmark.landmark_type] || TYPE_META.other;
  const Icon = meta.Icon;

  return (
    <div
      className={`inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-sm transition ${
        landmark.osm_matched
          ? 'border-teal-200 bg-[#F0FDFA] text-teal-900'
          : 'border-slate-200 bg-slate-50 text-slate-700'
      }`}
    >
      <span
        className={`flex h-7 w-7 items-center justify-center rounded-md ${
          landmark.osm_matched ? 'bg-[#0D9488] text-white' : 'bg-slate-200 text-slate-600'
        }`}
      >
        <Icon className="h-4 w-4" />
      </span>
      <div className="flex flex-col leading-tight">
        <span className="font-medium text-slate-900">
          {landmark.relation ? (
            <span className="text-xs uppercase tracking-wide text-slate-500 mr-1">
              {landmark.relation}
            </span>
          ) : null}
          {landmark.landmark_name}
        </span>
        <span className="text-xs text-slate-500 flex items-center gap-1 mt-0.5">
          {meta.label}
          {landmark.osm_matched ? (
            <span className="inline-flex items-center gap-0.5 text-[#0D9488] font-medium ml-1">
              <CheckCircle2 className="h-3.5 w-3.5" />
              OSM Matched
              {landmark.distance_to_candidate_m != null
                ? ` (${Math.round(landmark.distance_to_candidate_m)}m)`
                : ''}
            </span>
          ) : (
            <span className="inline-flex items-center gap-0.5 text-amber-700 ml-1">
              <HelpCircle className="h-3.5 w-3.5" />
              Unmatched in OSM
            </span>
          )}
        </span>
      </div>
    </div>
  );
}
