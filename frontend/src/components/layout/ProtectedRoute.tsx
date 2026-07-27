import React from 'react';
import { useAuth } from '../../context/AuthContext';

interface ProtectedRouteProps {
  children: React.ReactNode;
  onRedirectLogin: () => void;
}

export const ProtectedRoute: React.FC<ProtectedRouteProps> = ({ children, onRedirectLogin }) => {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="min-h-screen bg-[#0B0F17] flex items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <div className="w-12 h-12 rounded-2xl bg-gradient-to-tr from-indigo-600 to-purple-500 flex items-center justify-center animate-pulse shadow-xl shadow-indigo-600/30">
            <span className="text-white font-black text-xl">H</span>
          </div>
          <p className="text-slate-400 text-xs font-semibold">Validating Authentication Session...</p>
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    // Schedule clean view transition to Login view without browser reload
    setTimeout(() => {
      if (window.location.pathname !== '/login') {
        window.history.pushState(null, '', '/login');
      }
      onRedirectLogin();
    }, 0);

    return null;
  }

  return <>{children}</>;
};
