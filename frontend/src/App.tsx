import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "./components/AppShell";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { AuthProvider } from "./context/AuthContext";
import { ThemeProvider } from "./context/ThemeContext";
import { ToastProvider } from "./context/ToastContext";
import { CampusPage } from "./pages/CampusPage";
import { CodingLabPage } from "./pages/CodingLabPage";
import { DashboardPage } from "./pages/DashboardPage";
import { ForgotPasswordPage } from "./pages/ForgotPasswordPage";
import { HrPrepPage } from "./pages/HrPrepPage";
import { LandingPage } from "./pages/LandingPage";
import { LoginPage } from "./pages/LoginPage";
import { MockInterviewPage } from "./pages/MockInterviewPage";
import { OnboardingPage } from "./pages/OnboardingPage";
import { PlacementRoadmapPage } from "./pages/PlacementRoadmapPage";
import { ProjectDefencePage } from "./pages/ProjectDefencePage";
import { RegisterPage } from "./pages/RegisterPage";
import { ReportsPage } from "./pages/ReportsPage";
import { ResumeAnalyzerPage } from "./pages/ResumeAnalyzerPage";
import { SettingsPage } from "./pages/SettingsPage";
import { TechnicalPrepPage } from "./pages/TechnicalPrepPage";

export function App() {
  return (
    <ThemeProvider>
      <ToastProvider>
        <AuthProvider>
          <BrowserRouter>
            <Routes>
              <Route path="/" element={<LandingPage />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />
              <Route path="/forgot-password" element={<ForgotPasswordPage />} />
              <Route path="/interview" element={<MockInterviewPage guestMode />} />
              <Route
                path="/onboarding"
                element={
                  <ProtectedRoute>
                    <OnboardingPage />
                  </ProtectedRoute>
                }
              />

              <Route
                path="/app"
                element={
                  <ProtectedRoute>
                    <AppShell />
                  </ProtectedRoute>
                }
              >
                <Route index element={<DashboardPage />} />
                <Route path="practice" element={<Navigate to="/app/interviews" replace />} />
                <Route path="learning" element={<Navigate to="/app/technical" replace />} />
                <Route path="interviews" element={<MockInterviewPage />} />
                <Route path="reports" element={<ReportsPage />} />
                <Route path="settings" element={<SettingsPage />} />
                <Route path="coding" element={<CodingLabPage />} />
                <Route path="technical" element={<TechnicalPrepPage />} />
                <Route path="hr" element={<HrPrepPage />} />
                <Route path="resume" element={<ResumeAnalyzerPage />} />
                <Route path="project-defence" element={<ProjectDefencePage />} />
                <Route path="roadmap" element={<PlacementRoadmapPage />} />
                <Route path="campus" element={<CampusPage />} />
              </Route>

              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </BrowserRouter>
        </AuthProvider>
      </ToastProvider>
    </ThemeProvider>
  );
}

export default App;
