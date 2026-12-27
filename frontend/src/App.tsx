import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { ConnectionProvider } from './hooks/useConnection';
import { ThemeProvider } from './hooks/useTheme';
import { CommandLayout } from './layouts/CommandLayout';
import { CommandDashboard } from './pages/CommandDashboard';
import { PatientRegistry } from './pages/PatientRegistry';
import { PatientDetails } from './pages/PatientDetails';
import { LabourCareGuide } from './pages/LabourCareGuide';
import { ClinicalAlerts } from './pages/ClinicalAlerts';
import { FollowUpTasks } from './pages/FollowUpTasks';
import { ShiftHandover } from './pages/ShiftHandover';
import { SignalAnalysis } from './pages/SignalAnalysis';
import { SystemSettings } from './pages/SystemSettings';
import { CtgResearch } from './pages/CtgResearch';
import { Landing } from './pages/Landing';
import { WorkspaceGate } from './components/LoadingScreen';

export function App() {
  return (
    <ThemeProvider>
      <ConnectionProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<Landing />} />
            <Route element={<WorkspaceGate><CommandLayout /></WorkspaceGate>}>
              <Route path="/dashboard" element={<CommandDashboard />} />
              <Route path="/patients" element={<PatientRegistry />} />
              <Route path="/patients/:id" element={<PatientDetails />} />
              <Route path="/labour-care-guide" element={<LabourCareGuide />} />
              <Route path="/alerts" element={<ClinicalAlerts />} />
            <Route path="/tasks" element={<FollowUpTasks />} />
              <Route path="/handover" element={<ShiftHandover />} />
              <Route path="/signals" element={<SignalAnalysis />} />
              <Route path="/ctg-research" element={<CtgResearch />} />
              <Route path="/settings" element={<SystemSettings />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </ConnectionProvider>
    </ThemeProvider>
  );
}

export default App;
