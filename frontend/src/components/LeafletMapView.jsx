import React, { useEffect, useMemo } from 'react';
import L from 'leaflet';
import {
  MapContainer,
  TileLayer,
  Marker,
  Popup,
  Polyline,
  Circle,
  Tooltip,
  useMap,
  useMapEvents,
} from 'react-leaflet';

function createPinIcon(color, label = '') {
  const html = `
    <div style="display:flex;flex-direction:column;align-items:center;">
      <div style="
        width:26px;height:26px;border-radius:50% 50% 50% 0;
        background:${color};transform:rotate(-45deg);
        border:2.5px solid #ffffff;box-shadow:0 2px 6px rgba(15,23,42,0.35);
        display:flex;align-items:center;justify-content:center;
      ">
        <span style="transform:rotate(45deg);color:#fff;font-size:10px;font-weight:700;font-family:Inter,sans-serif;">
          ${label}
        </span>
      </div>
    </div>
  `;
  return L.divIcon({
    html,
    className: '',
    iconSize: [26, 30],
    iconAnchor: [13, 28],
    popupAnchor: [0, -24],
  });
}

const ICONS = {
  predicted: createPinIcon('#2563EB', 'P'),
  landmark: createPinIcon('#0D9488', 'L'),
  alternative: createPinIcon('#F59E0B', 'A'),
  confirmed: createPinIcon('#16A34A', 'V'),
  hub: createPinIcon('#475569', 'H'),
};

function haversineMeters(lat1, lng1, lat2, lng2) {
  const R = 6371000;
  const toRad = (d) => (d * Math.PI) / 180;
  const dLat = toRad(lat2 - lat1);
  const dLng = toRad(lng2 - lng1);
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLng / 2) ** 2;
  return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

function formatDistance(m) {
  if (m == null) return '';
  return m >= 1000 ? `${(m / 1000).toFixed(2)} km` : `${Math.round(m)} m`;
}

function MapFlyController({ center, zoom }) {
  const map = useMap();
  useEffect(() => {
    if (center && center[0] != null && center[1] != null) {
      map.flyTo(center, zoom || 15, { duration: 0.7 });
    }
  }, [center, zoom, map]);
  return null;
}

function MapClickHandler({ enabled, onPickLocation }) {
  useMapEvents({
    click(e) {
      if (enabled && onPickLocation) {
        onPickLocation(e.latlng.lat, e.latlng.lng);
      }
    },
  });
  return null;
}

export default function LeafletMapView({
  selectedCandidate,
  candidates = [],
  landmarks = [],
  uncertaintyRadiusM = 300,
  confirmedLocation = null,
  route = null,
  layers = {
    landmarks: true,
    alternatives: true,
    uncertainty: true,
    distanceLines: true,
    route: true,
  },
  allowCorrection = false,
  onPickLocation = null,
  heightClass = 'h-[520px]',
  zoom = 15,
}) {
  const activePoint = confirmedLocation || selectedCandidate;

  const center = useMemo(() => {
    if (activePoint?.lat != null && activePoint?.lng != null) {
      return [activePoint.lat, activePoint.lng];
    }
    const firstLm = landmarks.find((l) => l.lat != null && l.lng != null);
    if (firstLm) return [firstLm.lat, firstLm.lng];
    return [9.9252, 78.1198]; // Tamil Nadu (Madurai) default center
  }, [activePoint, landmarks]);

  const matchedLandmarks = useMemo(
    () => landmarks.filter((l) => l.osm_matched && l.lat != null && l.lng != null),
    [landmarks]
  );

  const alternativeCandidates = useMemo(
    () =>
      candidates.filter(
        (c) =>
          c.lat != null &&
          c.lng != null &&
          (!selectedCandidate ||
            c.lat !== selectedCandidate.lat ||
            c.lng !== selectedCandidate.lng)
      ),
    [candidates, selectedCandidate]
  );

  return (
    <div className={`w-full ${heightClass} rounded-xl overflow-hidden border border-[#E5E7EB]`}>
      <MapContainer center={center} zoom={zoom} className="w-full h-full">
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        <MapFlyController center={center} zoom={zoom} />
        <MapClickHandler enabled={allowCorrection} onPickLocation={onPickLocation} />

        {/* Uncertainty Circle */}
        {layers.uncertainty && activePoint?.lat != null && uncertaintyRadiusM ? (
          <Circle
            center={[activePoint.lat, activePoint.lng]}
            radius={uncertaintyRadiusM}
            pathOptions={{
              color: confirmedLocation ? '#16A34A' : '#2563EB',
              fillColor: confirmedLocation ? '#16A34A' : '#2563EB',
              fillOpacity: 0.1,
              weight: 1.5,
              dashArray: '5 5',
            }}
          />
        ) : null}

        {/* Predicted Location Marker */}
        {selectedCandidate?.lat != null && (
          <Marker
            position={[selectedCandidate.lat, selectedCandidate.lng]}
            icon={ICONS.predicted}
            draggable={allowCorrection && !confirmedLocation}
            eventHandlers={{
              dragend: (e) => {
                if (allowCorrection && onPickLocation) {
                  const pos = e.target.getLatLng();
                  onPickLocation(pos.lat, pos.lng);
                }
              },
            }}
          >
            <Popup>
              <div className="text-xs space-y-1">
                <div className="font-semibold text-[#2563EB]">Predicted Location</div>
                <div className="text-slate-700">{selectedCandidate.display_name}</div>
                <div className="text-slate-500">
                  {selectedCandidate.lat.toFixed(5)}, {selectedCandidate.lng.toFixed(5)}
                </div>
              </div>
            </Popup>
          </Marker>
        )}

        {/* User-Confirmed / Corrected Pin */}
        {confirmedLocation?.lat != null && (
          <Marker
            position={[confirmedLocation.lat, confirmedLocation.lng]}
            icon={ICONS.confirmed}
            draggable={allowCorrection}
            eventHandlers={{
              dragend: (e) => {
                if (allowCorrection && onPickLocation) {
                  const pos = e.target.getLatLng();
                  onPickLocation(pos.lat, pos.lng);
                }
              },
            }}
          >
            <Popup>
              <div className="text-xs space-y-1">
                <div className="font-semibold text-[#16A34A]">User-Confirmed Location</div>
                <div className="text-slate-600">
                  {confirmedLocation.lat.toFixed(5)}, {confirmedLocation.lng.toFixed(5)}
                </div>
              </div>
            </Popup>
          </Marker>
        )}

        {/* Alternative Candidates */}
        {layers.alternatives &&
          alternativeCandidates.map((cand, idx) => (
            <Marker
              key={`alt-${cand.rank_order || idx}`}
              position={[cand.lat, cand.lng]}
              icon={ICONS.alternative}
            >
              <Popup>
                <div className="text-xs space-y-1">
                  <div className="font-semibold text-amber-700">
                    Alternative Candidate #{cand.rank_order}
                  </div>
                  <div>{cand.display_name}</div>
                  <div className="text-slate-500">Rank score: {cand.candidate_score}/100</div>
                </div>
              </Popup>
            </Marker>
          ))}

        {/* Matched OSM Landmarks + Distance Lines */}
        {layers.landmarks &&
          matchedLandmarks.map((lm, idx) => {
            const distM =
              activePoint?.lat != null
                ? haversineMeters(activePoint.lat, activePoint.lng, lm.lat, lm.lng)
                : null;
            return (
              <React.Fragment key={`lm-${idx}`}>
                <Marker position={[lm.lat, lm.lng]} icon={ICONS.landmark}>
                  <Popup>
                    <div className="text-xs space-y-1">
                      <div className="font-semibold text-[#0D9488]">
                        {lm.osm_name || lm.landmark_name}
                      </div>
                      <div className="text-slate-600 capitalize">
                        Type: {lm.landmark_type?.replace('_', ' ')}
                      </div>
                      {distM != null && (
                        <div className="text-slate-700 font-medium">
                          Distance to pin: {formatDistance(distM)}
                        </div>
                      )}
                    </div>
                  </Popup>
                </Marker>
                {layers.distanceLines && activePoint?.lat != null && (
                  <Polyline
                    positions={[
                      [activePoint.lat, activePoint.lng],
                      [lm.lat, lm.lng],
                    ]}
                    pathOptions={{ color: '#0D9488', weight: 2, dashArray: '4 6' }}
                  >
                    <Tooltip permanent direction="center" className="text-[11px] font-semibold">
                      {lm.osm_name || lm.landmark_name}: {formatDistance(distM)}
                    </Tooltip>
                  </Polyline>
                )}
              </React.Fragment>
            );
          })}

        {/* Delivery Hub & OSRM Route */}
        {layers.route && route?.hub_lat != null && (
          <Marker position={[route.hub_lat, route.hub_lng]} icon={ICONS.hub}>
            <Popup>
              <div className="text-xs">
                <div className="font-semibold">{route.hub_name || 'Delivery Hub'}</div>
                {route.distance_m ? (
                  <div>Route distance: {formatDistance(route.distance_m)}</div>
                ) : null}
              </div>
            </Popup>
          </Marker>
        )}

        {layers.route && route?.available && route?.geometry?.length > 1 && (
          <Polyline
            positions={route.geometry}
            pathOptions={{ color: '#2563EB', weight: 3.5, opacity: 0.75 }}
          />
        )}
      </MapContainer>
    </div>
  );
}
