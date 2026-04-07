import { create } from "zustand";
import { persist } from "zustand/middleware";

interface AuthState {
  token: string | null;
  refreshToken: string | null;
  _hasHydrated: boolean;
  setTokens: (access: string, refresh: string) => void;
  logout: () => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      token: null,
      refreshToken: null,
      _hasHydrated: false,
      setTokens: (access, refresh) => set({ token: access, refreshToken: refresh }),
      logout: () => set({ token: null, refreshToken: null }),
    }),
    {
      name: "vela-builder-auth",
      partialize: (state) => ({ token: state.token, refreshToken: state.refreshToken }),
    }
  )
);

useAuthStore.persist.onFinishHydration(() => {
  useAuthStore.setState({ _hasHydrated: true });
});
if (useAuthStore.persist.hasHydrated()) {
  useAuthStore.setState({ _hasHydrated: true });
}
