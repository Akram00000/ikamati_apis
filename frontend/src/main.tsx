import { StrictMode, type ReactNode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import "./index.css";
import { AuthProvider, useAuth } from "./auth";
import Layout from "./Layout";
import { PageLoader, ToastProvider } from "./ui";
import Login from "./pages/Login";
import Home from "./pages/Home";
import News from "./pages/News";
import Canteen from "./pages/Canteen";
import MyRoom from "./pages/MyRoom";
import Maintenance from "./pages/Maintenance";
import LostFound from "./pages/LostFound";
import ProfilePage from "./pages/Profile";
import Manage from "./pages/Manage";

function Protected({ children }: { children: ReactNode }) {
  const { user, ready } = useAuth();
  if (!ready) return <PageLoader />;
  if (!user) return <Navigate to="/login" replace />;
  if (user.must_change_password && !location.pathname.startsWith("/profile")) return <Navigate to="/profile?first=1" replace />;
  return <>{children}</>;
}

function Only({ roles, children }: { roles: string[]; children: ReactNode }) {
  const { user } = useAuth();
  return user && roles.includes(user.role) ? <>{children}</> : <Navigate to="/" replace />;
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter>
      <ToastProvider>
        <AuthProvider>
          <Routes>
            <Route path="/login" element={<Login />} />
            <Route element={<Protected><Layout /></Protected>}>
              <Route index element={<Home />} />
              <Route path="news" element={<News />} />
              <Route path="canteen" element={<Canteen />} />
              <Route path="room" element={<Only roles={["student"]}><MyRoom /></Only>} />
              <Route path="maintenance" element={<Maintenance />} />
              <Route path="lost-found" element={<LostFound />} />
              <Route path="profile" element={<ProfilePage />} />
              <Route path="manage" element={<Only roles={["director", "administration"]}><Manage /></Only>} />
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </AuthProvider>
      </ToastProvider>
    </BrowserRouter>
  </StrictMode>,
);
