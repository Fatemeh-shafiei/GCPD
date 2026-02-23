import { BrowserRouter, Routes, Route, Navigate } from "react-router";
import HomePage from "./pages/home";
import LoginPage from "./pages/login";
import SignupPage from "./pages/signup";
import AntProvider from "./providers/AntProvider";
import { useAuth } from "./store/authStore";

function App() {
  const { isAuthenticated } = useAuth();

  return (
    <AntProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<HomePage />} />
          {isAuthenticated ? (
            <Route path="/dashboard" element={<div>Dashboard</div>} />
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
