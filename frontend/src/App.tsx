import { BrowserRouter, Routes, Route } from "react-router";
import HomePage from "./pages/home";
import LoginPage from "./pages/login";
import SignupPage from "./pages/signup";
import { Navigate } from "react-router";
import AntProvider from "./providers/AntProvider";

function App() {
  const isAuthed = false; // TODO

  return (
    <AntProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<HomePage />} />
          {isAuthed ? (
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
