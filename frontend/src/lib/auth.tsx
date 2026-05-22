/**
 * Authentication context for FaceCheck.
 *
 * Holds the signed-in user, persists the JWT in localStorage so a refresh
 * doesn't drop the session, and exposes login / register / logout.
 *
 * On first load, a saved token is validated against /auth/me before the
 * app renders its protected routes (see `loading`).
 */
import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";

import { api, setAuthToken, setUnauthorizedHandler } from "./api";
import type { UserPublic } from "./types";

const TOKEN_KEY = "facecheck_token";

interface AuthState {
  user: UserPublic | null;
  /** True while a saved token is being validated on app load. */
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthState | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserPublic | null>(null);
  const [loading, setLoading] = useState(true);

  /** Push a token to both the API layer and localStorage (null = clear). */
  function applyToken(token: string | null): void {
    setAuthToken(token);
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  }

  // Validate any saved token once, on mount.
  useEffect(() => {
    const saved = localStorage.getItem(TOKEN_KEY);
    if (!saved) {
      setLoading(false);
      return;
    }
    setAuthToken(saved);
    api
      .me()
      .then((u) => setUser(u))
      .catch(() => {
        applyToken(null);
        setUser(null);
      })
      .finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Any 401 from the backend forces a logout.
  useEffect(() => {
    setUnauthorizedHandler(() => {
      applyToken(null);
      setUser(null);
    });
    return () => setUnauthorizedHandler(null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function login(email: string, password: string): Promise<void> {
    const res = await api.login(email, password);
    applyToken(res.access_token);
    setUser(res.user);
  }

  async function register(email: string, password: string): Promise<void> {
    const res = await api.register(email, password);
    applyToken(res.access_token);
    setUser(res.user);
  }

  function logout(): void {
    applyToken(null);
    setUser(null);
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth(): AuthState {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within <AuthProvider>");
  return ctx;
}
