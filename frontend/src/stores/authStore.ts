import { create } from "zustand";
import { persist, createJSONStorage } from "zustand/middleware";
import type { User, UserInfo } from "@/types";

interface AuthState {
  // State
  user: UserInfo | null;
  accessToken: string | null;
  refreshToken: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;

  // Actions
  setAuth: (data: {
    user: UserInfo;
    accessToken: string;
    refreshToken: string;
  }) => void;
  setTokens: (accessToken: string, refreshToken: string) => void;
  setUser: (user: UserInfo) => void;
  setLoading: (isLoading: boolean) => void;
  logout: () => void;
  clearAuth: () => void;
}

const initialState = {
  user: null,
  accessToken: null,
  refreshToken: null,
  isAuthenticated: false,
  isLoading: true,
};

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      ...initialState,

      setAuth: ({ user, accessToken, refreshToken }) => {
        set({
          user,
          accessToken,
          refreshToken,
          isAuthenticated: true,
          isLoading: false,
        });
      },

      setTokens: (accessToken, refreshToken) => {
        set({
          accessToken,
          refreshToken,
        });
      },

      setUser: (user) => {
        set({ user });
      },

      setLoading: (isLoading) => {
        set({ isLoading });
      },

      logout: () => {
        set({
          ...initialState,
          isLoading: false,
        });
      },

      clearAuth: () => {
        set({
          ...initialState,
          isLoading: false,
        });
      },
    }),
    {
      name: "auth-storage",
      storage: createJSONStorage(() => localStorage),
      partialize: (state) => ({
        user: state.user,
        accessToken: state.accessToken,
        refreshToken: state.refreshToken,
        isAuthenticated: state.isAuthenticated,
      }),
      onRehydrateStorage: () => (state, error) => {
        // When storage is rehydrated, set loading to false
        // This runs after zustand attempts to restore from localStorage
        if (state) {
          state.isLoading = false;
        } else {
          // If state is undefined (first load, no stored data),
          // manually set loading to false via the store
          useAuthStore.setState({ isLoading: false });
        }
      },
    },
  ),
);

// Selectors for optimized re-renders
export const selectUser = (state: AuthState) => state.user;
export const selectIsAuthenticated = (state: AuthState) =>
  state.isAuthenticated;
export const selectAccessToken = (state: AuthState) => state.accessToken;
export const selectIsLoading = (state: AuthState) => state.isLoading;

// Helper function to get token without subscribing to store
export const getAccessToken = () => useAuthStore.getState().accessToken;
export const getRefreshToken = () => useAuthStore.getState().refreshToken;
export const getIsAuthenticated = () => useAuthStore.getState().isAuthenticated;
