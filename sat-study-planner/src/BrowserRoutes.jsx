import { useState, useEffect } from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { Layout } from './components/Layout';
import { Dashboard } from './components/Dashboard';
import { Schedule } from './components/Schedule';
import { PracticeTests } from './components/PracticeTests';
import { ProgressTracker } from './components/ProgressTracker';
import { ErrorLog } from './components/ErrorLog';
import { Settings } from './components/Settings';
import { useAppState } from './hooks/useAppState';

const PAGE_COMPONENTS = {
  dashboard: Dashboard,
  schedule: Schedule,
  practice: PracticeTests,
  progress: ProgressTracker,
  errors: ErrorLog,
  settings: Settings,
};

function BrowserRoutes() {
  const { state, dispatch } = useAppState();
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
  }, []);

  if (!mounted) {
    return null;
  }

  const ActiveComponent = PAGE_COMPONENTS[state.activeTab] || Dashboard;

  return (
    <Routes>
      <Route path="/" element={<Layout />}>
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="dashboard" element={<ActiveComponent />} />
        <Route path="schedule" element={<ActiveComponent />} />
        <Route path="practice" element={<ActiveComponent />} />
        <Route path="progress" element={<ActiveComponent />} />
        <Route path="errors" element={<ActiveComponent />} />
        <Route path="settings" element={<ActiveComponent />} />
      </Route>
    </Routes>
  );
}

export { BrowserRoutes };