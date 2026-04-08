import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";
import type { UserRole } from "../types/roles";

export interface User {
  id: number;
  username: string;
  email: string;
  phone: string;
  national_id: string;
  first_name: string;
  last_name: string;
  main_role: UserRole;
  permissions: string[];
  is_active: boolean;
  is_staff: boolean;
  created_at: string;
  updated_at: string;
}

interface AuthState {
  accessToken: string | null;
  refreshToken: string | null;
  user: User | null;
  setAuth: (accessToken: string, refreshToken: string, user: User) => void;
  logout: () => void;
  isAuthenticated: () => boolean;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      accessToken: null,
      refreshToken: null,
      user: null,

      setAuth: (accessToken: string, refreshToken: string, user: User) => {
        set({ accessToken, refreshToken, user });
      },

      logout: () => {
        set({ accessToken: null, refreshToken: null, user: null });
      },

      isAuthenticated: () => {
        return !!get().accessToken;
      },
    }),
    {
      name: "auth-storage",
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        accessToken: state.accessToken,
        refreshToken: state.refreshToken,
        user: state.user,
      }),
    },
  ),
);

export const useAuth = () => {
  const store = useAuthStore();
  return {
    accessToken: store.accessToken,
    refreshToken: store.refreshToken,
    user: store.user,
    isAuthenticated: store.isAuthenticated(),
    setAuth: store.setAuth,
    logout: store.logout,
  };
};

export const getAuthToken = () => {
  return useAuthStore.getState().accessToken;
};

export const getRefreshToken = () => {
  return useAuthStore.getState().refreshToken;
};
