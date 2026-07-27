import React, { createContext, useContext, useState, useEffect } from 'react';
import { apiClient, type UserProfile } from '../api/client';

interface AuthContextType {
  user: UserProfile | null;
  token: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (data: { email: string; password: string; full_name: string; organization?: string }) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<UserProfile | null>(() => {
    try {
      const savedUser = localStorage.getItem('hiresense_user');
      return savedUser ? JSON.parse(savedUser) : null;
    } catch {
      return null;
    }
  });

  const [token, setToken] = useState<string | null>(() => {
    return localStorage.getItem('hiresense_token');
  });

  const [isLoading, setIsLoading] = useState<boolean>(true);

  // Listen for unauthorized 401 events dispatched by Axios interceptor
  useEffect(() => {
    const handleUnauthorized = () => {
      setToken(null);
      setUser(null);
      localStorage.removeItem('hiresense_token');
      localStorage.removeItem('hiresense_user');
    };

    window.addEventListener('hiresense_unauthorized', handleUnauthorized);
    return () => window.removeEventListener('hiresense_unauthorized', handleUnauthorized);
  }, []);

  useEffect(() => {
    const fetchMe = async () => {
      if (token) {
        try {
          const res = await apiClient.get<UserProfile>('/auth/me');
          setUser(res.data);
          localStorage.setItem('hiresense_user', JSON.stringify(res.data));
        } catch (err) {
          console.error('Failed to fetch user profile:', err);
          logout();
        }
      }
      setIsLoading(false);
    };

    fetchMe();
  }, [token]);

  const login = async (email: string, password: string) => {
    const res = await apiClient.post<{ access_token: string }>('/auth/login', { email, password });
    const newToken = res.data.access_token;
    setToken(newToken);
    localStorage.setItem('hiresense_token', newToken);

    // Fetch user details
    const userRes = await apiClient.get<UserProfile>('/auth/me', {
      headers: { Authorization: `Bearer ${newToken}` },
    });
    setUser(userRes.data);
    localStorage.setItem('hiresense_user', JSON.stringify(userRes.data));
  };

  const register = async (data: { email: string; password: string; full_name: string; organization?: string }) => {
    await apiClient.post('/auth/register', data);
    await login(data.email, data.password);
  };

  const logout = () => {
    setToken(null);
    setUser(null);
    localStorage.removeItem('hiresense_token');
    localStorage.removeItem('hiresense_user');
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated: !!token && !!user,
        isLoading,
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
