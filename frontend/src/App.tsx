import React from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { DashboardPage } from "./pages/DashboardPage";
import { LandingPage } from "./pages/LandingPage";
import { LoginPage } from "./pages/LoginPage";
import { MyReportsPage } from "./pages/MyReportsPage";
import { ProfileSettingsPage } from "./pages/ProfileSettingsPage";
import { RegisterPage } from "./pages/RegisterPage";
import { ReportDetailPage } from "./pages/ReportDetailPage";
import { TrendsPage } from "./pages/TrendsPage";
import { UploadReportPage } from "./pages/UploadReportPage";
import { VerifyExtractionPage } from "./pages/VerifyExtractionPage";
import { AdminAuditLogsPage } from "./pages/admin/AdminAuditLogsPage";
import { AdminDashboardPage } from "./pages/admin/AdminDashboardPage";
import { AdminModelsPage } from "./pages/admin/AdminModelsPage";
import { AdminParsersPage } from "./pages/admin/AdminParsersPage";
import { AdminSettingsPage } from "./pages/admin/AdminSettingsPage";
import { AdminUploadsPage } from "./pages/admin/AdminUploadsPage";
import { AdminUsersPage } from "./pages/admin/AdminUsersPage";

export const App: React.FC = () => (
  <Routes>
    <Route path="/" element={<LandingPage />} />
    <Route path="/login" element={<LoginPage />} />
    <Route path="/register" element={<RegisterPage />} />

    {/* User Portal Routes */}
    <Route
      path="/dashboard"
      element={
        <ProtectedRoute>
          <Layout>
            <DashboardPage />
          </Layout>
        </ProtectedRoute>
      }
    />
    <Route
      path="/upload"
      element={
        <ProtectedRoute>
          <Layout>
            <UploadReportPage />
          </Layout>
        </ProtectedRoute>
      }
    />
    <Route
      path="/reports"
      element={
        <ProtectedRoute>
          <Layout>
            <MyReportsPage />
          </Layout>
        </ProtectedRoute>
      }
    />
    <Route
      path="/reports/:id"
      element={
        <ProtectedRoute>
          <Layout>
            <ReportDetailPage />
          </Layout>
        </ProtectedRoute>
      }
    />
    <Route
      path="/reports/:id/verify"
      element={
        <ProtectedRoute>
          <Layout>
            <VerifyExtractionPage />
          </Layout>
        </ProtectedRoute>
      }
    />
    <Route
      path="/trends"
      element={
        <ProtectedRoute>
          <Layout>
            <TrendsPage />
          </Layout>
        </ProtectedRoute>
      }
    />
    <Route
      path="/settings"
      element={
        <ProtectedRoute>
          <Layout>
            <ProfileSettingsPage />
          </Layout>
        </ProtectedRoute>
      }
    />

    {/* Admin Portal Routes */}
    <Route
      path="/admin"
      element={
        <ProtectedRoute requiredRole="ADMIN">
          <Layout>
            <AdminDashboardPage />
          </Layout>
        </ProtectedRoute>
      }
    />
    <Route
      path="/admin/users"
      element={
        <ProtectedRoute requiredRole="ADMIN">
          <Layout>
            <AdminUsersPage />
          </Layout>
        </ProtectedRoute>
      }
    />
    <Route
      path="/admin/uploads"
      element={
        <ProtectedRoute requiredRole="ADMIN">
          <Layout>
            <AdminUploadsPage />
          </Layout>
        </ProtectedRoute>
      }
    />
    <Route
      path="/admin/parsers"
      element={
        <ProtectedRoute requiredRole="ADMIN">
          <Layout>
            <AdminParsersPage />
          </Layout>
        </ProtectedRoute>
      }
    />
    <Route
      path="/admin/models"
      element={
        <ProtectedRoute requiredRole="ADMIN">
          <Layout>
            <AdminModelsPage />
          </Layout>
        </ProtectedRoute>
      }
    />
    <Route
      path="/admin/audit-logs"
      element={
        <ProtectedRoute requiredRole="ADMIN">
          <Layout>
            <AdminAuditLogsPage />
          </Layout>
        </ProtectedRoute>
      }
    />
    <Route
      path="/admin/settings"
      element={
        <ProtectedRoute requiredRole="ADMIN">
          <Layout>
            <AdminSettingsPage />
          </Layout>
        </ProtectedRoute>
      }
    />

    <Route path="*" element={<Navigate to="/" replace />} />
  </Routes>
);

export default App;
