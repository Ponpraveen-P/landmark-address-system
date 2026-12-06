import React, { createContext, useContext, useEffect, useState, useCallback } from 'react';
import { api } from '../services/api';

const AnalysisContext = createContext(null);

export function AnalysisProvider({ children }) {
  const [currentAnalysis, setCurrentAnalysis] = useState(null);
  const [selectedCandidate, setSelectedCandidate] = useState(null);
  const [toasts, setToasts] = useState([]);
  const [health, setHealth] = useState(null);

  const pushToast = useCallback((message, type = 'info') => {
    const id = `${Date.now()}_${Math.random().toString(36).slice(2, 7)}`;
    setToasts((prev) => [...prev, { id, message, type }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 4500);
  }, []);

  const dismissToast = useCallback((id) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const refreshHealth = useCallback(async () => {
    try {
      const h = await api.getHealth();
      setHealth(h);
    } catch {
      setHealth({ status: 'offline' });
    }
  }, []);

  useEffect(() => {
    refreshHealth();
  }, [refreshHealth]);

  const setAnalysisResult = useCallback((data) => {
    setCurrentAnalysis(data);
    setSelectedCandidate(data?.selected_candidate || data?.candidates?.[0] || null);
  }, []);

  return (
    <AnalysisContext.Provider
      value={{
        currentAnalysis,
        setAnalysisResult,
        selectedCandidate,
        setSelectedCandidate,
        toasts,
        pushToast,
        dismissToast,
        health,
        refreshHealth,
      }}
    >
      {children}
    </AnalysisContext.Provider>
  );
}

export function useAnalysis() {
  const ctx = useContext(AnalysisContext);
  if (!ctx) throw new Error('useAnalysis must be used within AnalysisProvider');
  return ctx;
}
