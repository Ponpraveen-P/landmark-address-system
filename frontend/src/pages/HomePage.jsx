import React from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  AlertCircle,
  Sparkles,
  MapPin,
  Layers,
  Compass,
  Gauge,
  ShieldCheck,
  Database,
  BarChart3,
  CheckCircle2,
  Info,
} from 'lucide-react';

const STEPS = [
  { num: '01', title: 'Input', desc: 'Free-text Indian address with local landmarks & typos' },
  { num: '02', title: 'Parse', desc: 'spaCy + regex extracts house, street, area, city & PIN' },
  { num: '03', title: 'Landmarks', desc: 'Overpass API matches nearby POIs on OpenStreetMap' },
  { num: '04', title: 'Geocode', desc: 'Structured & free-text Nominatim lookup with caching' },
  { num: '05', title: 'Confidence', desc: 'Heuristic 0-100 score + transparent factor breakdown' },
  { num: '06', title: 'Verify', desc: 'Customer confirms or corrects low-confidence pins' },
];

const MODULES = [
  { icon: Sparkles, title: 'Text Normalization', desc: 'Expands abbreviations (opp, nr, D.No, TN) and fixes Tamil transliterations like kovil/salai.' },
  { icon: Layers, title: 'spaCy + Regex Parser', desc: 'Extracts house no., street, area, city, district, state & 6-digit PIN with found/missing status.' },
  { icon: MapPin, title: 'Landmark Extractor', desc: 'Identifies spatial cues (near, opposite, behind) and classifies temples, bus stands, banks & hospitals.' },
  { icon: Compass, title: 'Overpass OSM Matcher', desc: 'Cross-references extracted landmarks against real OpenStreetMap POIs within the candidate zone.' },
  { icon: Database, title: 'Nominatim Geocoder', desc: 'Rate-limited (1 req/s), SQLite-cached structured and fallback geocoding queries.' },
  { icon: Gauge, title: 'Candidate Ranker', desc: 'Ranks candidate coordinates by landmark proximity, city/PIN agreement, and OSM feature rank.' },
  { icon: ShieldCheck, title: 'Confidence & Warnings', desc: 'Uncalibrated 0-100 heuristic score explaining completeness, PIN mismatches, and uncertainty.' },
  { icon: BarChart3, title: 'Verification & Analytics', desc: 'Stores verified pins separately from original input and tracks extraction P/R/F1 metrics.' },
];

export default function HomePage() {
  return (
    <div className="space-y-10">
      {/* Hero */}
      <section className="card-surface p-6 sm:p-10 bg-gradient-to-br from-white via-white to-[#EFF6FF]/60">
        <div className="max-w-3xl space-y-5">
          <div className="inline-flex items-center gap-2 rounded-full bg-[#EFF6FF] border border-blue-200 px-3 py-1 text-xs font-semibold text-[#2563EB]">
            <Compass className="h-3.5 w-3.5" />
            Landmark-Aware Last-Mile Geocoding for Indian Addresses
          </div>
          <h2 className="text-3xl sm:text-4xl font-bold tracking-tight text-[#0F172A] font-heading leading-tight">
            Deliver to the right door, even without a perfect address
          </h2>
          <p className="text-base sm:text-lg text-[#334155] leading-relaxed">
            Indian last-mile delivery addresses rely on local landmarks like{' '}
            <span className="font-medium text-slate-900">&ldquo;near bus stand&rdquo;</span>,{' '}
            <span className="font-medium text-slate-900">&ldquo;opposite Sri Murugan Temple&rdquo;</span>, or{' '}
            <span className="font-medium text-slate-900">&ldquo;behind SBI Bank&rdquo;</span>.
            LandmarkLocate parses unstructured text, matches landmarks on OpenStreetMap, ranks
            Nominatim candidates, and flags uncertain pins for customer confirmation.
          </p>
          <div className="flex flex-wrap items-center gap-3 pt-1">
            <Link
              to="/input"
              className="inline-flex items-center gap-2 rounded-lg bg-[#2563EB] hover:bg-[#1D4ED8] text-white font-medium px-5 py-2.5 text-sm shadow-sm transition focus:outline-none focus:ring-2 focus:ring-[#2563EB] focus:ring-offset-2"
            >
              Try Address Analysis
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              to="/analytics"
              className="inline-flex items-center gap-2 rounded-lg bg-white hover:bg-[#F8FAFC] text-slate-700 border border-[#E5E7EB] font-medium px-5 py-2.5 text-sm transition focus:outline-none focus:ring-2 focus:ring-[#2563EB] focus:ring-offset-2"
            >
              View Dashboard
            </Link>
          </div>
        </div>
      </section>

      {/* Honest Disclaimer Banner */}
      <div className="flex items-start gap-3 rounded-xl border border-amber-200 bg-[#FEF3C7]/50 px-4 py-3 text-sm text-amber-950">
        <Info className="h-5 w-5 text-[#D97706] shrink-0 mt-0.5" />
        <p>
          <strong className="font-semibold">Accuracy note:</strong> Results are estimates derived from
          OpenStreetMap Nominatim and Overpass data, not guaranteed house-level locations. Confidence
          scores are documented heuristics (0&ndash;100), not calibrated probabilities.
        </p>
      </div>

      {/* The Problem */}
      <section className="grid md:grid-cols-2 gap-6">
        <div className="card-surface p-6 space-y-3">
          <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-[#DC2626]">
            <AlertCircle className="h-4 w-4" />
            The Problem
          </div>
          <h3 className="text-xl font-semibold text-slate-900 font-heading">
            Why standard geocoders fail on Indian addresses
          </h3>
          <p className="text-sm text-slate-600 leading-relaxed">
            Conventional geocoders expect rigid house numbers and standardized street names. In Tamil
            Nadu and across India, customer inputs mix abbreviations, Tamil transliterations (kovil,
            salai, theru), missing PIN codes, and landmark-relative directions. Standard parsers drop
            the landmarks and return either no result or a broad city centroid.
          </p>
        </div>

        <div className="card-surface p-6 space-y-3 bg-[#F8FAFC]">
          <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-[#0D9488]">
            <CheckCircle2 className="h-4 w-4" />
            The LandmarkLocate Approach
          </div>
          <h3 className="text-xl font-semibold text-slate-900 font-heading">
            Landmark-grounded ranking + human-in-the-loop verification
          </h3>
          <p className="text-sm text-slate-600 leading-relaxed">
            Instead of discarding landmark clauses, LandmarkLocate extracts them separately, verifies
            nearby POIs via Overpass API, scores candidate coordinates by landmark proximity and PIN
            consistency, and prompts the customer to confirm or drag the pin whenever confidence is low.
          </p>
        </div>
      </section>

      {/* 6-step How It Works */}
      <section className="space-y-4">
        <div>
          <h3 className="text-xl font-bold text-slate-900 font-heading">How It Works</h3>
          <p className="text-sm text-slate-500">End-to-end 6-stage NLP &amp; GIS pipeline</p>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3">
          {STEPS.map((s) => (
            <div key={s.num} className="card-surface p-4 flex flex-col justify-between">
              <div>
                <span className="text-xs font-bold text-[#2563EB] bg-[#EFF6FF] px-2 py-0.5 rounded">
                  {s.num}
                </span>
                <h4 className="mt-2 font-semibold text-slate-900 text-sm">{s.title}</h4>
                <p className="mt-1 text-xs text-slate-600 leading-relaxed">{s.desc}</p>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* 8 Modules */}
      <section className="space-y-4">
        <div>
          <h3 className="text-xl font-bold text-slate-900 font-heading">Core System Modules</h3>
          <p className="text-sm text-slate-500">Modular architecture built for transparency and auditability</p>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {MODULES.map(({ icon: Icon, title, desc }) => (
            <div key={title} className="card-surface p-5 hover:border-blue-200 transition">
              <div className="h-9 w-9 rounded-lg bg-[#EFF6FF] text-[#2563EB] flex items-center justify-center mb-3">
                <Icon className="h-5 w-5" />
              </div>
              <h4 className="font-semibold text-slate-900 text-sm">{title}</h4>
              <p className="mt-1.5 text-xs text-slate-600 leading-relaxed">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Tech Stack Strip & Footer */}
      <section className="card-surface p-5 bg-[#F8FAFC] flex flex-wrap items-center justify-between gap-4">
        <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
          Powered By
        </span>
        <div className="flex flex-wrap gap-2">
          {['React + Vite', 'Tailwind CSS', 'FastAPI (Python)', 'spaCy NLP', 'OpenStreetMap (Nominatim & Overpass)', 'Leaflet', 'SQLite'].map((tech) => (
            <span
              key={tech}
              className="rounded-lg bg-white border border-[#E5E7EB] px-3 py-1 text-xs font-medium text-slate-700"
            >
              {tech}
            </span>
          ))}
        </div>
      </section>

      <footer className="border-t border-[#E5E7EB] pt-6 pb-4 flex flex-col sm:flex-row items-center justify-between gap-2 text-xs text-slate-500">
        <span>LandmarkLocate &mdash; Landmark-Aware Address Parsing &amp; Geocoding System</span>
        <span>OpenStreetMap data &copy; OpenStreetMap contributors &bull; Results are estimates</span>
      </footer>
    </div>
  );
}
