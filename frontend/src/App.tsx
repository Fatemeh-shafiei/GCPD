import { BrowserRouter, Routes, Route, Navigate } from "react-router";
import HomePage from "./pages/home";
import LoginPage from "./pages/login";
import SignupPage from "./pages/signup";
import AntProvider from "./providers/AntProvider";
import { useAuth, useAuthStore } from "./store/authStore";
import { useEffect } from "react";
import { getUserProfile, refreshAccessToken } from "./lib/api";
import DashboardLayout from "./layouts/DashboardLayout";
import DashboardPage from "./pages/dashboard";
import {
  FileComplaintPage,
  ComplaintsPage,
  ComplaintDetailPage,
} from "./pages/complaints";
import { IntensePursuitPage } from "./pages/intensePursuit";
import { CasesListPage, CaseDetailPage } from "./pages/cases";
import { InterrogationsPage } from "./pages/interrogations";
import {
  EvidenceListPage,
  EvidenceTypeSelector,
  WitnessTestimonyForm,
  BiologicalEvidenceForm,
  VehicleEvidenceForm,
  DocumentEvidenceForm,
  OtherEvidenceForm,
  EvidenceDetailPage,
  CoronerEvidencePage,
} from "./pages/evidence";
import { CaseReportPage } from "./pages/report";
import { BoardsPage, DetectiveBoardPage } from "./pages/board";
import { TrialDossierPage, TrialsPage } from "./pages/trials";
import { RewardsPage } from "./pages/rewards";
import AdminIndexPage from "./pages/admin";
import RolesListPage from "./pages/admin/roles/RolesListPage";
import RoleDetailPage from "./pages/admin/roles/RoleDetailPage";
import RoleFormPage from "./pages/admin/roles/RoleFormPage";
import UserRoleManagementPage from "./pages/admin/users/UserRoleManagementPage";
import { hasAnyPermission, hasPermission } from "./lib/permissions";

function App() {
  const { isAuthenticated, setAuth, accessToken, refreshToken, logout, user } =
    useAuth();
  const canViewUsers = hasPermission(user, "accounts.view_user");
  const canManageRoles = hasPermission(user, "accounts.manage_role");
  const canAccessAdmin = hasAnyPermission(user, [
    "accounts.view_user",
    "accounts.assign_role",
    "accounts.manage_role",
  ]);

  useEffect(() => {
    const bootstrapAuth = async () => {
      if (!refreshToken) {
        logout()
        return;
      }
      
      try {
        let nextAccessToken = accessToken;
        if (!nextAccessToken) {
          const { access } = await refreshAccessToken();
          nextAccessToken = access;
        }
        const freshUser = await getUserProfile(nextAccessToken || undefined);
        const latestAccessToken =
          useAuthStore.getState().accessToken || nextAccessToken;
        setAuth(latestAccessToken, refreshToken, freshUser);
      } catch {
        logout();
      }
    };

    bootstrapAuth();
  }, [accessToken, refreshToken]);

  return (
    <AntProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<HomePage />} />
          {isAuthenticated ? (
            <>
              <Route path="/dashboard" element={<DashboardLayout />}>
                <Route index element={<DashboardPage />} />
                <Route path="cases" element={<CasesListPage />} />
                <Route path="complaints/file" element={<FileComplaintPage />} />
                <Route path="complaints" element={<ComplaintsPage />} />
                <Route
                  path="complaints/:id"
                  element={<ComplaintDetailPage />}
                />
                <Route path="cases/:caseId/evidence">
                  <Route index element={<EvidenceListPage />} />
                  <Route path="new" element={<EvidenceTypeSelector />} />
                  <Route
                    path="new/testimony"
                    element={<WitnessTestimonyForm />}
                  />
                  <Route
                    path="new/biological"
                    element={<BiologicalEvidenceForm />}
                  />
                  <Route path="new/vehicle" element={<VehicleEvidenceForm />} />
                  <Route
                    path="new/identification"
                    element={<DocumentEvidenceForm />}
                  />
                  <Route path="new/other" element={<OtherEvidenceForm />} />
                  <Route path=":evidenceId" element={<EvidenceDetailPage />} />
                </Route>
                <Route
                  path="cases/:caseId/report"
                  element={<CaseReportPage />}
                />
                <Route
                  path="coroner/evidence"
                  element={<CoronerEvidencePage />}
                />
                <Route
                  path="intense-pursuit"
                  element={<IntensePursuitPage />}
                />
                <Route
                  path="interrogations"
                  element={<InterrogationsPage />}
                />
                <Route path="rewards" element={<RewardsPage />} />
                <Route path="trials" element={<TrialsPage />} />
                <Route
                  path="trials/:caseId/dossier"
                  element={<TrialDossierPage />}
                />
                <Route path="boards" element={<BoardsPage />} />
                <Route
                  path="cases/:caseId/board"
                  element={<DetectiveBoardPage />}
                />
                <Route path="cases/:caseId" element={<CaseDetailPage />} />
                {canAccessAdmin && (
                  <>
                    <Route path="admin" element={<AdminIndexPage />} />
                    {canViewUsers && (
                      <Route
                        path="admin/users"
                        element={<UserRoleManagementPage />}
                      />
                    )}
                    {canManageRoles && (
                      <>
                        <Route
                          path="admin/roles"
                          element={<RolesListPage />}
                        />
                        <Route
                          path="admin/roles/create"
                          element={<RoleFormPage />}
                        />
                        <Route
                          path="admin/roles/:id"
                          element={<RoleDetailPage />}
                        />
                        <Route
                          path="admin/roles/:id/edit"
                          element={<RoleFormPage />}
                        />
                      </>
                    )}
                  </>
                )}
              </Route>
            </>
          ) : (
            <>
              <Route path="/login" element={<LoginPage />} />
              <Route path="/signup" element={<SignupPage />} />
              <Route path="*" element={<Navigate to="/login" replace />} />
            </>
          )}
        </Routes>
      </BrowserRouter>
    </AntProvider>
  );
}

export default App;
