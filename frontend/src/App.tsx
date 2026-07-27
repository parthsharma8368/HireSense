import React, { useState, useEffect } from 'react';
import { AuthProvider, useAuth } from './context/AuthContext';
import { Sidebar } from './components/layout/Sidebar';
import { Navbar } from './components/layout/Navbar';
import { CommandPalette } from './components/layout/CommandPalette';
import { ProtectedRoute } from './components/layout/ProtectedRoute';
import { ErrorBoundary } from './components/layout/ErrorBoundary';
import { AICopilotFloatingWidget } from './components/layout/AICopilotFloatingWidget';

import { LandingPage } from './pages/LandingPage';
import { LoginPage } from './pages/LoginPage';
import { RegisterPage } from './pages/RegisterPage';
import { DashboardPage } from './pages/DashboardPage';
import { CampaignsPage } from './pages/CampaignsPage';
import { CandidatesPage } from './pages/CandidatesPage';
import { InterviewsPage } from './pages/InterviewsPage';
import { InsightsPage } from './pages/InsightsPage';
import { SettingsPage } from './pages/SettingsPage';

const parseInitialState = (): { view: 'landing' | 'login' | 'register' | 'app'; tab: string } => {
  const path = window.location.pathname.toLowerCase();
  if (path === '/login') return { view: 'login', tab: 'dashboard' };
  if (path === '/register') return { view: 'register', tab: 'dashboard' };
  if (path === '/insights' || path === '/analytics' || path === '/reports') return { view: 'app', tab: 'insights' };
  if (path === '/interviews' || path === '/copilot') return { view: 'app', tab: 'interviews' };
  if (path === '/candidates') return { view: 'app', tab: 'candidates' };
  if (path === '/jobs' || path === '/campaigns') return { view: 'app', tab: 'jobs' };
  if (path === '/settings' || path === '/integrations') return { view: 'app', tab: 'settings' };
  if (path === '/dashboard') return { view: 'app', tab: 'dashboard' };
  return { view: 'landing', tab: 'dashboard' };
};

const AppContent: React.FC = () => {
  const { isAuthenticated, isLoading } = useAuth();
  const initialState = parseInitialState();
  const [currentView, setCurrentView] = useState<'landing' | 'login' | 'register' | 'app'>(initialState.view);
  const [activeTab, setActiveTab] = useState<string>(initialState.tab);
  const [sidebarCollapsed, setSidebarCollapsed] = useState<boolean>(false);
  const [darkMode, setDarkMode] = useState<boolean>(true);
  const [showCommandPalette, setShowCommandPalette] = useState<boolean>(false);

  // Sync Day / Night (Light / Dark) mode class to document.documentElement
  useEffect(() => {
    if (darkMode) {
      document.documentElement.classList.add('dark');
      document.documentElement.classList.remove('light');
    } else {
      document.documentElement.classList.add('light');
      document.documentElement.classList.remove('dark');
    }
  }, [darkMode]);

  // Sync browser back/forward history navigation
  useEffect(() => {
    const handlePopState = () => {
      const parsed = parseInitialState();
      setCurrentView(parsed.view);
      setActiveTab(parsed.tab);
    };
    window.addEventListener('popstate', handlePopState);
    return () => window.removeEventListener('popstate', handlePopState);
  }, []);

  // Update browser URL path cleanly when view or tab changes
  const navigateView = (view: 'landing' | 'login' | 'register' | 'app', tab?: string) => {
    setCurrentView(view);
    if (tab) setActiveTab(tab);

    let targetPath = '/';
    if (view === 'login') targetPath = '/login';
    else if (view === 'register') targetPath = '/register';
    else if (view === 'app') targetPath = `/${tab || activeTab}`;

    if (window.location.pathname !== targetPath) {
      window.history.pushState(null, '', targetPath);
    }
  };

  const handleTabChange = (tab: string) => {
    setActiveTab(tab);
    let targetPath = `/${tab}`;
    if (tab === 'analytics' || tab === 'reports') targetPath = '/insights';
    if (tab === 'campaigns') targetPath = '/jobs';
    if (tab === 'copilot') targetPath = '/interviews';

    if (window.location.pathname !== targetPath) {
      window.history.pushState(null, '', targetPath);
    }
  };

  // Keyboard shortcut listener for ⌘K / Ctrl+K
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault();
        setShowCommandPalette(prev => !prev);
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  if (isLoading) {
    return (
      <div className="min-h-screen bg-[#0B0F17] flex items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <div className="w-12 h-12 rounded-2xl bg-gradient-to-tr from-indigo-600 to-purple-500 flex items-center justify-center animate-pulse shadow-xl shadow-indigo-600/30">
            <span className="text-white font-black text-xl">H</span>
          </div>
          <p className="text-slate-400 text-xs font-semibold">Loading HireSense AI...</p>
        </div>
      </div>
    );
  }

  // 1. Render Public Landing Page
  if (currentView === 'landing' && !isAuthenticated) {
    return (
      <LandingPage
        onNavigateLogin={() => navigateView('login')}
        onNavigateRegister={() => navigateView('register')}
        onNavigateDashboard={() => {
          if (isAuthenticated) navigateView('app', 'dashboard');
          else navigateView('login');
        }}
      />
    );
  }

  // 2. Render Login Page
  if (currentView === 'login' && !isAuthenticated) {
    return (
      <LoginPage
        onNavigateRegister={() => navigateView('register')}
        onSuccessLogin={() => navigateView('app', 'dashboard')}
      />
    );
  }

  // 3. Render Register Page
  if (currentView === 'register' && !isAuthenticated) {
    return (
      <RegisterPage
        onNavigateLogin={() => navigateView('login')}
        onSuccessRegister={() => navigateView('app', 'dashboard')}
      />
    );
  }

  // 4. Main Authenticated Enterprise Application Shell
  return (
    <ProtectedRoute onRedirectLogin={() => navigateView('login')}>
      <div className={`min-h-screen flex transition-colors duration-300 ${darkMode ? 'bg-[#0B0F17] text-slate-100' : 'bg-slate-50 text-slate-900'}`}>
        {/* Streamlined Sidebar Navigation (6 Core Modules) */}
        <Sidebar
          activeTab={activeTab}
          setActiveTab={handleTabChange}
          collapsed={sidebarCollapsed}
          setCollapsed={setSidebarCollapsed}
          darkMode={darkMode}
          setDarkMode={setDarkMode}
        />

        {/* Main App Content Container */}
        <div className={`flex-1 flex flex-col transition-all duration-300 ${sidebarCollapsed ? 'pl-20' : 'pl-64'}`}>
          {/* Top Navbar */}
          <Navbar
            sidebarCollapsed={sidebarCollapsed}
            onOpenCommandPalette={() => setShowCommandPalette(true)}
          />

          {/* Dynamic Page Views Wrapped in Error Boundaries */}
          <main className="flex-1 pt-20 px-8">
            <ErrorBoundary>
              {activeTab === 'dashboard' && (
                <DashboardPage
                  onNavigateCandidates={() => handleTabChange('candidates')}
                  onNavigateCampaigns={() => handleTabChange('jobs')}
                />
              )}

              {(activeTab === 'jobs' || activeTab === 'campaigns') && <CampaignsPage />}

              {activeTab === 'candidates' && <CandidatesPage />}

              {(activeTab === 'interviews' || activeTab === 'copilot') && <InterviewsPage />}

              {(activeTab === 'insights' || activeTab === 'analytics' || activeTab === 'reports') && <InsightsPage />}

              {(activeTab === 'settings' || activeTab === 'integrations') && <SettingsPage />}
            </ErrorBoundary>
          </main>
        </div>

        {/* Global Floating AI Copilot Widget (RecruiterGPT Assistant) */}
        <AICopilotFloatingWidget />

        {/* Global Command Palette Modal */}
        <CommandPalette
          isOpen={showCommandPalette}
          onClose={() => setShowCommandPalette(false)}
          onNavigate={(tab) => handleTabChange(tab)}
        />
      </div>
    </ProtectedRoute>
  );
};

export function App() {
  return (
    <ErrorBoundary>
      <AuthProvider>
        <AppContent />
      </AuthProvider>
    </ErrorBoundary>
  );
}

export default App;
