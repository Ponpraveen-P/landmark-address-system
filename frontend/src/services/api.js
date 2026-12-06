const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api';

export class ApiError extends Error {
  constructor(message, code = 'API_ERROR', status = 500, details = null) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
    this.status = status;
    this.details = details;
  }
}

async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      headers: {
        'Content-Type': 'application/json',
        ...(options.headers || {}),
      },
      ...options,
    });
  } catch (networkErr) {
    throw new ApiError(
      'Unable to connect to the LandmarkLocate backend server. Please verify FastAPI is running on port 8000.',
      'BACKEND_UNREACHABLE',
      0,
      networkErr?.message
    );
  }

  const contentType = response.headers.get('content-type') || '';
  const data = contentType.includes('application/json') ? await response.json() : await response.text();

  if (!response.ok) {
    const errObj = data?.error || {};
    let msg = errObj.message || `Request failed with HTTP ${response.status}`;
    if (response.status === 429) {
      msg = errObj.message || 'OpenStreetMap Nominatim rate limit reached. Please wait a moment and retry.';
    } else if (response.status === 504) {
      msg = errObj.message || 'Geocoding request timed out. Please retry in a few seconds.';
    }
    throw new ApiError(msg, errObj.code || 'HTTP_ERROR', response.status, errObj.details);
  }

  return data;
}

export const api = {
  getHealth: () => request('/health'),

  analyzeAddress: (payload) =>
    request('/analyze', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  parseAddress: (address) =>
    request('/parse', {
      method: 'POST',
      body: JSON.stringify({ address }),
    }),

  matchLandmarks: (payload) =>
    request('/landmarks/match', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  geocode: (payload) =>
    request('/geocode', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  getRoute: (destLat, destLng) =>
    request(`/route?dest_lat=${encodeURIComponent(destLat)}&dest_lng=${encodeURIComponent(destLng)}`),

  listAddresses: (params = {}) => {
    const sp = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') sp.set(k, String(v));
    });
    return request(`/addresses?${sp.toString()}`);
  },

  getAddressDetail: (id) => request(`/addresses/${id}`),

  deleteAddress: (id) =>
    request(`/addresses/${id}`, {
      method: 'DELETE',
    }),

  reanalyzeAddress: (id) =>
    request(`/addresses/${id}/reanalyze`, {
      method: 'POST',
    }),

  verifyAddress: (id, payload) =>
    request(`/verify/${id}`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  getAnalyticsSummary: (params = {}) => {
    const sp = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v) sp.set(k, String(v));
    });
    const qs = sp.toString();
    return request(`/analytics/summary${qs ? `?${qs}` : ''}`);
  },

  exportCsvUrl: (params = {}) => {
    const sp = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v) sp.set(k, String(v));
    });
    const qs = sp.toString();
    return `${API_BASE}/analytics/export${qs ? `?${qs}` : ''}`;
  },

  runEvaluation: (runGeocoding = false, limit = null) => {
    const sp = new URLSearchParams({ run_geocoding: String(runGeocoding) });
    if (limit) sp.set('limit', String(limit));
    return request(`/evaluation/run?${sp.toString()}`);
  },
};
