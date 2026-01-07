import React, { createContext, useContext, useEffect, useCallback } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api, tokenManager, getErrorMessage } from '@/services/api';
import { useAuthStore } from '@/stores/authStore';
import type {
  LoginRequest,
  LoginResponse,
  RegisterRequest,
  RegisterResponse,
  RefreshTokenResponse,
  User,
  UserInfo,
  ChangePasswordRequest,
} from '@/types';

// ============================================================================
// Types
// ============================================================================

interface AuthContextValue {
  // State
  user: UserInfo | null;
  isAuthenticated: boolean;
  isLoading: boolean;

  // Auth actions
  login: (data: LoginRequest) => Promise<void>;
  register: (data: RegisterRequest) => Promise<RegisterResponse>;
  logout: () => void;
  refreshToken: () => Promise<void>;

  // User actions
  updateProfile: (data: Partial<User>) => Promise<User>;
  changePassword: (data: ChangePasswordRequest) => Promise<void>;

  // Loading states
  isLoginLoading: boolean;
  isRegisterLoading: boolean;
  isProfileLoading: boolean;

  // Errors
  loginError: string | null;
  registerError: string | null;
}

// ============================================================================
// Context
// ============================================================================

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

// ============================================================================
// Provider Component
// ============================================================================

interface AuthProviderProps {
  children: React.ReactNode;
}

export function AuthProvider({ children }: AuthProviderProps) {
  const navigate = useNavigate();
  const location = useLocation();
  const queryClient = useQueryClient();

  // Zustand store
  const {
    user,
    isAuthenticated,
    isLoading: storeLoading,
    setAuth,
    setUser,
    setLoading,
    logout: storeLogout,
  } = useAuthStore();

  // -------------------------------------------------------------------------
  // Login Mutation
  // -------------------------------------------------------------------------
  const loginMutation = useMutation({
    mutationFn: async (data: LoginRequest) => {
      const response = await api.post<LoginResponse>('/auth/login', data);
      return response;
    },
    onSuccess: (data) => {
      // Store tokens
      tokenManager.setTokens(data.access_token, data.refresh_token);

      // Update auth store
      setAuth({
        user: data.user,
        accessToken: data.access_token,
        refreshToken: data.refresh_token,
      });

      // Invalidate any cached user data
      queryClient.invalidateQueries({ queryKey: ['user'] });

      // Navigate to intended destination or dashboard
      const from = (location.state as any)?.from?.pathname || '/dashboard';
      navigate(from, { replace: true });
    },
  });

  // -------------------------------------------------------------------------
  // Register Mutation
  // -------------------------------------------------------------------------
  const registerMutation = useMutation({
    mutationFn: async (data: RegisterRequest) => {
      const response = await api.post<RegisterResponse>('/auth/register', data);
      return response;
    },
    onSuccess: () => {
      // After registration, navigate to login
      navigate('/login', {
        state: { message: 'Registration successful! Please log in.' },
      });
    },
  });

  // -------------------------------------------------------------------------
  // Logout
  // -------------------------------------------------------------------------
  const logout = useCallback(() => {
    // Call logout endpoint (fire and forget)
    api.post('/auth/logout').catch(() => {
      // Ignore errors on logout
    });

    // Clear tokens
    tokenManager.clearTokens();

    // Clear store
    storeLogout();

    // Clear all queries
    queryClient.clear();

    // Navigate to login
    navigate('/login', { replace: true });
  }, [navigate, queryClient, storeLogout]);

  // -------------------------------------------------------------------------
  // Token Refresh
  // -------------------------------------------------------------------------
  const refreshToken = useCallback(async () => {
    const currentRefreshToken = tokenManager.getRefreshToken();

    if (!currentRefreshToken) {
      throw new Error('No refresh token available');
    }

    try {
      const response = await api.post<RefreshTokenResponse>('/auth/refresh', {
        refresh_token: currentRefreshToken,
      });

      tokenManager.setTokens(response.access_token, response.refresh_token);

      // Update store tokens
      useAuthStore.getState().setTokens(
        response.access_token,
        response.refresh_token
      );
    } catch (error) {
      // If refresh fails, log out
      logout();
      throw error;
    }
  }, [logout]);

  // -------------------------------------------------------------------------
  // Get Current User Query
  // -------------------------------------------------------------------------
  const userQuery = useQuery({
    queryKey: ['user', 'me'],
    queryFn: async () => {
      const response = await api.get<User>('/auth/me');
      return response;
    },
    enabled: isAuthenticated && !!tokenManager.getAccessToken(),
    staleTime: 1000 * 60 * 5, // 5 minutes
    retry: false,
  });

  // Update store when user data changes
  useEffect(() => {
    if (userQuery.data) {
      setUser({
        id: userQuery.data.id,
        email: userQuery.data.email,
        username: userQuery.data.username,
        full_name: userQuery.data.full_name,
      });
    }
  }, [userQuery.data, setUser]);

  // -------------------------------------------------------------------------
  // Update Profile Mutation
  // -------------------------------------------------------------------------
  const updateProfileMutation = useMutation({
    mutationFn: async (data: Partial<User>) => {
      const response = await api.put<User>('/auth/me', data);
      return response;
    },
    onSuccess: (data) => {
      setUser({
        id: data.id,
        email: data.email,
        username: data.username,
        full_name: data.full_name,
      });
      queryClient.invalidateQueries({ queryKey: ['user'] });
    },
  });

  // -------------------------------------------------------------------------
  // Change Password Mutation
  // -------------------------------------------------------------------------
  const changePasswordMutation = useMutation({
    mutationFn: async (data: ChangePasswordRequest) => {
      await api.post('/auth/change-password', data);
    },
  });

  // -------------------------------------------------------------------------
  // Initialize auth state on mount
  // -------------------------------------------------------------------------
  useEffect(() => {
    const initAuth = async () => {
      const hasToken = tokenManager.hasTokens();

      if (!hasToken) {
        setLoading(false);
        return;
      }

      // Token exists, try to validate by fetching user
      try {
        await userQuery.refetch();
        setLoading(false);
      } catch (error) {
        // Token invalid, clear auth
        tokenManager.clearTokens();
        storeLogout();
        setLoading(false);
      }
    };

    initAuth();
  }, []);

  // -------------------------------------------------------------------------
  // Context Value
  // -------------------------------------------------------------------------
  const value: AuthContextValue = {
    // State
    user,
    isAuthenticated,
    isLoading: storeLoading || userQuery.isLoading,

    // Auth actions
    login: async (data) => {
      await loginMutation.mutateAsync(data);
    },
    register: async (data) => {
      return await registerMutation.mutateAsync(data);
    },
    logout,
    refreshToken,

    // User actions
    updateProfile: async (data) => {
      return await updateProfileMutation.mutateAsync(data);
    },
    changePassword: async (data) => {
      await changePasswordMutation.mutateAsync(data);
    },

    // Loading states
    isLoginLoading: loginMutation.isPending,
    isRegisterLoading: registerMutation.isPending,
    isProfileLoading: updateProfileMutation.isPending,

    // Errors
    loginError: loginMutation.error ? getErrorMessage(loginMutation.error) : null,
    registerError: registerMutation.error ? getErrorMessage(registerMutation.error) : null,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

// ============================================================================
// Hook
// ============================================================================

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);

  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }

  return context;
}

// ============================================================================
// Additional Hooks
// ============================================================================

/**
 * Hook for checking if user is authenticated
 * Returns early without all the auth context
 */
export function useIsAuthenticated(): boolean {
  return useAuthStore((state) => state.isAuthenticated);
}

/**
 * Hook for getting the current user
 */
export function useCurrentUser(): UserInfo | null {
  return useAuthStore((state) => state.user);
}

/**
 * Hook for requiring authentication
 * Redirects to login if not authenticated
 */
export function useRequireAuth(redirectTo = '/login'): void {
  const navigate = useNavigate();
  const location = useLocation();
  const isAuthenticated = useIsAuthenticated();
  const isLoading = useAuthStore((state) => state.isLoading);

  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      navigate(redirectTo, {
        replace: true,
        state: { from: location },
      });
    }
  }, [isAuthenticated, isLoading, navigate, location, redirectTo]);
}

export default useAuth;
