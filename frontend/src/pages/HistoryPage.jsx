import React, { useEffect, useState, useCallback } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  Search,
  Trash2,
  RefreshCw,
  Download,
  X,
  ChevronLeft,
  ChevronRight,
  ExternalLink,
} from 'lucide-react';
import { api } from '../services/api';
import { useAnalysis } from '../context/AnalysisContext';
import { ConfidenceBadge } from '../components/ConfidenceGauge';
import LeafletMapView from '../components/LeafletMapView';

export default function HistoryPage() {
  const [searchParams] = useSearchParams();
  const { pushToast, setAnalysisResult } = useAnalysis();

  const [search, setSearch] = useState(searchParams.get('q') || '');
  const [statusFilter, setStatusFilter] = useState('All');
  const [confFilter, setConfFilter] = useState('All');
  const [sortBy, setSortBy] = useState('created_at');
  const [sortDir, setSortDir] = useState('desc');
  const [page, setPage] = useState(1);
  const [data, setData] = useState({ total: 0, items: [] });
  const [loading, setLoading] = useState(true);

  const [drawerDetail, setDrawerDetail] = useState(null);
  const [drawerLoading, setDrawerLoading] = useState(false);

  const loadHistory = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.listAddresses({
        search,
        status: statusFilter,
        confidence_label: confFilter,
        sort_by: sortBy,
        sort_dir: sortDir,
        page,
        page_size: 12,
      });
      setData(res);
    } catch (err) {
      pushToast(err.message || 'Failed to load history.', 'error');
    } finally {
      setLoading(false);
    }
  }, [search, statusFilter, confFilter, sortBy, sortDir, page, pushToast]);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  const openDetail = async (id) => {
    setDrawerLoading(true);
    try {
      const detail = await api.getAddressDetail(id);
      setDrawerDetail(detail);
    } catch (err) {
      pushToast(err.message || 'Failed to load record details.', 'error');
    } finally {
      setDrawerLoading(false);
    }
  };

  const handleDelete = async (e, id) => {
    e.stopPropagation();
    try {
      await api.deleteAddress(id);
      pushToast(`Address #${id} deleted.`, 'success');
      if (drawerDetail?.address?.id === id) setDrawerDetail(null);
      loadHistory();
    } catch (err) {
      pushToast(err.message || 'Delete failed.', 'error');
    }
  };

  const handleReanalyze = async (e, id) => {
    e.stopPropagation();
    try {
      const res = await api.reanalyzeAddress(id);
      setAnalysisResult(res);
      pushToast(`Re-analyzed address #${id} into new record #${res.address_id}.`, 'success');
      loadHistory();
    } catch (err) {
      pushToast(err.message || 'Re-analyze failed.', 'error');
    }
  };

  const totalPages = Math.max(1, Math.ceil((data.total || 0) / 12));

  return (
    <div className="space-y-5">
      {/* Filters */}
      <div className="card-surface p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-3 flex-1">
          <div className="relative min-w-[220px] flex-1 max-w-sm">
            <Search className="h-4 w-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              placeholder="Search address, city, PIN..."
              className="w-full pl-9 pr-3 py-2 text-sm rounded-lg border border-[#E5E7EB] focus:outline-none focus:ring-2 focus:ring-[#2563EB]"
            />
          </div>

          <select
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              setPage(1);
            }}
            className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm bg-white"
          >
            <option value="All">All Statuses</option>
            <option value="Pending">Pending</option>
            <option value="Confirmed">Confirmed</option>
            <option value="Corrected">Corrected</option>
            <option value="Rejected">Rejected</option>
          </select>

          <select
            value={confFilter}
            onChange={(e) => {
              setConfFilter(e.target.value);
              setPage(1);
            }}
            className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm bg-white"
          >
            <option value="All">All Confidence</option>
            <option value="High">High</option>
            <option value="Medium">Medium</option>
            <option value="Low">Low</option>
          </select>

          <select
            value={`${sortBy}:${sortDir}`}
            onChange={(e) => {
              const [sb, sd] = e.target.value.split(':');
              setSortBy(sb);
              setSortDir(sd);
            }}
            className="rounded-lg border border-[#E5E7EB] px-3 py-2 text-sm bg-white"
          >
            <option value="created_at:desc">Newest first</option>
            <option value="created_at:asc">Oldest first</option>
            <option value="confidence_score:desc">Confidence high-low</option>
            <option value="confidence_score:asc">Confidence low-high</option>
          </select>
        </div>

        <a
          href={api.exportCsvUrl()}
          className="inline-flex items-center gap-2 rounded-lg border border-[#E5E7EB] bg-white hover:bg-[#F8FAFC] px-3.5 py-2 text-sm font-medium text-slate-700"
        >
          <Download className="h-4 w-4" />
          Export CSV
        </a>
      </div>

      {/* Table */}
      <div className="card-surface overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="bg-[#F8FAFC] border-b border-[#E5E7EB] text-xs text-slate-500 uppercase">
              <tr>
                <th className="py-3 px-4">Date</th>
                <th className="py-3 px-4">Original Address</th>
                <th className="py-3 px-4">City / PIN</th>
                <th className="py-3 px-4">Confidence</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">Provider</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E5E7EB]">
              {loading ? (
                <tr>
                  <td colSpan={7} className="py-10 text-center text-slate-500">
                    Loading address history...
                  </td>
                </tr>
              ) : data.items?.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-10 text-center text-slate-500">
                    No matching address records found.
                  </td>
                </tr>
              ) : (
                data.items.map((row) => (
                  <tr
                    key={row.id}
                    onClick={() => openDetail(row.id)}
                    className="hover:bg-[#F8FAFC] cursor-pointer transition"
                  >
                    <td className="py-3 px-4 text-xs text-slate-500 whitespace-nowrap">
                      {row.created_at?.slice(0, 10)}
                    </td>
                    <td className="py-3 px-4 max-w-xs truncate font-medium text-slate-900">
                      {row.original_address}
                    </td>
                    <td className="py-3 px-4 text-xs text-slate-600 whitespace-nowrap">
                      {[row.city, row.pin].filter(Boolean).join(' • ') || '—'}
                    </td>
                    <td className="py-3 px-4 whitespace-nowrap">
                      <ConfidenceBadge label={row.confidence_label} score={row.confidence_score} />
                    </td>
                    <td className="py-3 px-4 whitespace-nowrap">
                      <span className="rounded-full border border-[#E5E7EB] bg-white px-2.5 py-0.5 text-xs font-medium text-slate-700">
                        {row.verification_status}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-xs text-slate-500 whitespace-nowrap">
                      {row.provider}
                    </td>
                    <td className="py-3 px-4 text-right whitespace-nowrap space-x-1">
                      <button
                        type="button"
                        title="Re-analyze"
                        onClick={(e) => handleReanalyze(e, row.id)}
                        className="p-1.5 rounded-lg text-slate-500 hover:bg-blue-50 hover:text-[#2563EB]"
                      >
                        <RefreshCw className="h-4 w-4" />
                      </button>
                      <button
                        type="button"
                        title="Delete"
                        onClick={(e) => handleDelete(e, row.id)}
                        className="p-1.5 rounded-lg text-slate-500 hover:bg-red-50 hover:text-[#DC2626]"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        <div className="px-4 py-3 border-t border-[#E5E7EB] bg-[#F8FAFC] flex items-center justify-between text-xs text-slate-600">
          <span>
            Showing {data.items?.length || 0} of {data.total || 0} records
          </span>
          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="p-1.5 rounded border border-[#E5E7EB] bg-white disabled:opacity-40"
            >
              <ChevronLeft className="h-4 w-4" />
            </button>
            <span>
              Page {page} / {totalPages}
            </span>
            <button
              type="button"
              disabled={page >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              className="p-1.5 rounded border border-[#E5E7EB] bg-white disabled:opacity-40"
            >
              <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      </div>

      {/* Detail Drawer */}
      {(drawerDetail || drawerLoading) && (
        <div className="fixed inset-0 z-50 flex justify-end">
          <div
            className="fixed inset-0 bg-slate-900/30"
            onClick={() => setDrawerDetail(null)}
          />
          <div className="relative w-full max-w-xl bg-white h-full shadow-2xl border-l border-[#E5E7EB] p-6 overflow-y-auto space-y-5">
            <div className="flex items-center justify-between border-b border-[#E5E7EB] pb-3">
              <h3 className="text-base font-bold text-slate-900 font-heading">
                Address Record #{drawerDetail?.address?.id}
              </h3>
              <button
                type="button"
                onClick={() => setDrawerDetail(null)}
                className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-600"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            {drawerLoading ? (
              <p className="text-sm text-slate-500">Loading details...</p>
            ) : (
              drawerDetail && (
                <div className="space-y-5 text-sm">
                  <div className="space-y-2">
                    <div className="text-xs font-semibold uppercase text-slate-500">
                      Original Address
                    </div>
                    <p className="font-medium text-slate-900">
                      {drawerDetail.address.original_address}
                    </p>
                    <div className="text-xs font-semibold uppercase text-[#0D9488] pt-2">
                      Cleaned Address
                    </div>
                    <p className="text-slate-700">{drawerDetail.address.cleaned_address}</p>
                  </div>

                  {drawerDetail.address.lat != null && (
                    <LeafletMapView
                      selectedCandidate={{
                        lat: drawerDetail.address.lat,
                        lng: drawerDetail.address.lng,
                        display_name: drawerDetail.address.parsed_address || drawerDetail.address.cleaned_address,
                      }}
                      landmarks={drawerDetail.landmarks || []}
                      uncertaintyRadiusM={drawerDetail.address.uncertainty_radius_m || 300}
                      heightClass="h-56"
                      zoom={15}
                    />
                  )}

                  <div>
                    <div className="text-xs font-semibold uppercase text-slate-500 mb-2">
                      Verification Records ({drawerDetail.verification_records?.length || 0})
                    </div>
                    {drawerDetail.verification_records?.length ? (
                      <div className="space-y-2">
                        {drawerDetail.verification_records.map((vr) => (
                          <div
                            key={vr.id}
                            className="rounded-lg border border-[#E5E7EB] bg-[#F8FAFC] p-3 text-xs space-y-1"
                          >
                            <div className="flex items-center justify-between font-semibold text-slate-900">
                              <span>
                                {vr.status} ({vr.action_taken})
                              </span>
                              <span className="text-slate-500">{vr.created_at?.slice(0, 10)}</span>
                            </div>
                            <div className="text-slate-700">Verified: {vr.verified_address}</div>
                            {vr.notes && <div className="text-slate-500">Note: {vr.notes}</div>}
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-xs text-slate-500">
                        Not yet verified by customer or operator.
                      </p>
                    )}
                  </div>

                  <button
                    type="button"
                    onClick={() => {
                      window.location.href = '/input';
                    }}
                    className="inline-flex items-center gap-1.5 text-xs font-medium text-[#2563EB]"
                  >
                    <ExternalLink className="h-3.5 w-3.5" />
                    Analyze another address
                  </button>
                </div>
              )
            )}
          </div>
        </div>
      )}
    </div>
  );
}
