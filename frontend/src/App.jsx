import React from 'react';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { AnalysisProvider } from './context/AnalysisContext';
import Layout from './components/Layout';
import ToastContainer from './components/Toast';
import HomePage from './pages/HomePage';
import AddressInputPage from './pages/AddressInputPage';
import ResultsPage from './pages/ResultsPage';
import MapPage from './pages/MapPage';
import VerifyPage from './pages/VerifyPage';
import AnalyticsPage from './pages/AnalyticsPage';
import HistoryPage from './pages/HistoryPage';

export default function App() {
  return (
    <AnalysisProvider>
      <BrowserRouter basename={import.meta.env.BASE_URL}>
        <Layout>
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/input" element={<AddressInputPage />} />
            <Route path="/results" element={<ResultsPage />} />
            <Route path="/map" element={<MapPage />} />
            <Route path="/verify" element={<VerifyPage />} />
            <Route path="/analytics" element={<AnalyticsPage />} />
            <Route path="/history" element={<HistoryPage />} />
          </Routes>
        </Layout>
        <ToastContainer />
      </BrowserRouter>
    </AnalysisProvider>
  );
}
