import { Outlet, Link, Navigate } from 'react-router-dom';
import { useAuthStore } from '@/stores/authStore';
import { TrendingUp, Loader2 } from 'lucide-react';

/**
 * Auth Layout
 *
 * Layout wrapper for authentication pages (login, register).
 * Redirects to dashboard if already authenticated.
 * Features a split-screen design with branding on one side.
 */
export function AuthLayout() {
  const { isAuthenticated, isLoading } = useAuthStore();

  // Show loading spinner while checking auth state
  if (isLoading) {
    return (
      <div className="flex h-screen w-full items-center justify-center bg-background">
        <div className="flex flex-col items-center gap-4">
          <Loader2 className="h-8 w-8 animate-spin text-primary" />
          <p className="text-sm text-muted-foreground">Loading...</p>
        </div>
      </div>
    );
  }

  // Redirect to dashboard if already authenticated
  if (isAuthenticated) {
    return <Navigate to="/dashboard" replace />;
  }

  return (
    <div className="flex min-h-screen">
      {/* Left side - Branding */}
      <div className="hidden lg:flex lg:w-1/2 bg-primary relative overflow-hidden">
        {/* Background pattern */}
        <div className="absolute inset-0 bg-grid-pattern opacity-10" />

        {/* Content */}
        <div className="relative z-10 flex flex-col justify-between p-12 text-primary-foreground">
          {/* Logo */}
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary-foreground/20 backdrop-blur">
              <TrendingUp className="h-6 w-6" />
            </div>
            <span className="text-2xl font-bold">AI Trading Journal</span>
          </div>

          {/* Main content */}
          <div className="space-y-6">
            <h1 className="text-4xl font-bold leading-tight">
              Track, Analyze, and Improve Your Trading Performance
            </h1>
            <p className="text-lg opacity-90 max-w-md">
              AI-powered insights to help you understand your trading patterns,
              identify weaknesses, and become a more disciplined trader.
            </p>

            {/* Features list */}
            <div className="space-y-4 pt-4">
              {[
                'Comprehensive trade journaling',
                'AI-powered performance analysis',
                'Visual calendar and analytics',
                'Psychology and emotion tracking',
              ].map((feature, index) => (
                <div key={index} className="flex items-center gap-3">
                  <div className="flex h-6 w-6 items-center justify-center rounded-full bg-primary-foreground/20">
                    <svg
                      xmlns="http://www.w3.org/2000/svg"
                      width="14"
                      height="14"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    >
                      <polyline points="20 6 9 17 4 12"></polyline>
                    </svg>
                  </div>
                  <span className="text-sm font-medium">{feature}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Footer */}
          <div className="text-sm opacity-75">
            <p>&copy; {new Date().getFullYear()} AI Trading Journal. All rights reserved.</p>
          </div>
        </div>

        {/* Decorative elements */}
        <div className="absolute -bottom-20 -right-20 h-80 w-80 rounded-full bg-primary-foreground/10 blur-3xl" />
        <div className="absolute -top-20 -right-40 h-60 w-60 rounded-full bg-primary-foreground/5 blur-2xl" />
      </div>

      {/* Right side - Auth form */}
      <div className="flex w-full lg:w-1/2 flex-col">
        {/* Mobile header */}
        <div className="flex lg:hidden items-center justify-center gap-2 p-6 border-b border-border">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary text-primary-foreground">
            <TrendingUp className="h-5 w-5" />
          </div>
          <span className="text-xl font-bold">AI Trading Journal</span>
        </div>

        {/* Form container */}
        <div className="flex flex-1 items-center justify-center p-6 lg:p-12">
          <div className="w-full max-w-md">
            <Outlet />
          </div>
        </div>

        {/* Mobile footer */}
        <div className="lg:hidden text-center text-sm text-muted-foreground p-6 border-t border-border">
          <p>&copy; {new Date().getFullYear()} AI Trading Journal</p>
        </div>
      </div>
    </div>
  );
}

export default AuthLayout;
