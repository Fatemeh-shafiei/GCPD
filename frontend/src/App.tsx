import { BrowserRouter, Routes, Route, Navigate } from "react-router";
import HomePage from "./pages/home";
import LoginPage from "./pages/login";
import SignupPage from "./pages/signup";
import AntProvider from "./providers/AntProvider";
import { useAuth } from "./store/authStore";
import DashboardLayout from "./layouts/DashboardLayout";
import {
  FileComplaintPage,
  ComplaintsPage,
  ComplaintDetailPage,
} from "./pages/complaints";

function App() {
  const { isAuthenticated } = useAuth();

  return (
    <AntProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<HomePage />} />
          {isAuthenticated ? (
            <>
              <Route path="/dashboard" element={<DashboardLayout />}>
                <Route index element={<div>Dashboard</div>} />
                <Route path="complaints/file" element={<FileComplaintPage />} />
                <Route path="complaints" element={<ComplaintsPage />} />
                <Route
                  path="complaints/:id"
                  element={<ComplaintDetailPage />}
                />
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
