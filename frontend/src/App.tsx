import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
import { LandingPage } from "./pages/LandingPage";
import { AuthPage } from "./pages/AuthPage";
import { DashboardPage } from "./pages/DashboardPage";
import { AssistantPage } from "./pages/AssistantPage";
import { SchemesPage } from "./pages/SchemesPage";
import { SchemeDetailPage } from "./pages/SchemeDetailPage";
import { PortalsPage } from "./pages/PortalsPage";
import { EligibilityPage } from "./pages/EligibilityPage";
import { DocumentsPage } from "./pages/DocumentsPage";
import { TrackerPage } from "./pages/TrackerPage";
import { InspectorPage } from "./pages/InspectorPage";
import { ProfilePage } from "./pages/ProfilePage";
import { NotificationSettingsPage } from "./pages/NotificationSettingsPage";
import { SettingsPage } from "./pages/SettingsPage";

export const App: React.FC = () => {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/auth" element={<AuthPage />} />
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/assistant" element={<AssistantPage />} />
          <Route path="/schemes" element={<SchemesPage />} />
          <Route path="/schemes/:id" element={<SchemeDetailPage />} />
          <Route path="/portals" element={<PortalsPage />} />
          <Route path="/eligibility" element={<EligibilityPage />} />
          <Route path="/documents" element={<DocumentsPage />} />
          <Route path="/tracker" element={<TrackerPage />} />
          <Route path="/inspector" element={<InspectorPage />} />
          <Route path="/profile" element={<ProfilePage />} />
          <Route path="/notifications/settings" element={<NotificationSettingsPage />} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
};

export default App;
