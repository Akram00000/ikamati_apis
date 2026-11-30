import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { api, session, type Profile } from "./api";

interface AuthState {
  user: Profile | null;
  ready: boolean;
  login: (id: string, password: string) => Promise<Profile>;
  logout: () => void;
  refresh: () => Promise<void>;
}

const Ctx = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<Profile | null>(null);
  const [ready, setReady] = useState(false);
  const refresh = useCallback(async () => {
    if (!session.get()) { setUser(null); return; }
    try { setUser(await api<Profile>("/profile/getProfile")); } catch { session.set(null); setUser(null); }
  }, []);
  useEffect(() => { refresh().finally(() => setReady(true)); }, [refresh]);

  const login = async (id: string, password: string) => {
    const r = await api<{ access_token: string; refresh_token: string; user: Profile }>("/auth/login", { body: { id, password } });
    session.set({ access: r.access_token, refresh: r.refresh_token });
    setUser(r.user);
    return r.user;
  };
  const logout = () => { session.set(null); setUser(null); };
  return <Ctx.Provider value={{ user, ready, login, logout, refresh }}>{children}</Ctx.Provider>;
}

export function useAuth() {
  const c = useContext(Ctx);
  if (!c) throw new Error("useAuth outside provider");
  return c;
}
