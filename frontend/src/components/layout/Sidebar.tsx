import React from 'react';
import { 
  LayoutDashboard, 
  Briefcase, 
  Users, 
  Sparkles, 
  LineChart, 
  Settings, 
  ChevronLeft,
  ChevronRight,
  Sun,
  Moon,
  Crown
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

interface SidebarProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
  collapsed: boolean;
  setCollapsed: (collapsed: boolean) => void;
  darkMode: boolean;
  setDarkMode: (darkMode: boolean) => void;
}

export const Sidebar: React.FC<SidebarProps> = ({
  activeTab,
  setActiveTab,
  collapsed,
  setCollapsed,
  darkMode,
  setDarkMode,
}) => {
  const { user } = useAuth();

  // Streamlined 6 Core Enterprise Navigation Items
  const navItems = [
    { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { id: 'jobs', label: 'Jobs', icon: Briefcase },
    { id: 'candidates', label: 'Candidates', icon: Users },
    { id: 'interviews', label: 'Interviews', icon: Sparkles },
    { id: 'insights', label: 'Insights', icon: LineChart },
    { id: 'settings', label: 'Settings', icon: Settings },
  ];

  return (
    <aside 
      className={`fixed left-0 top-0 h-screen z-30 transition-all duration-300 flex flex-col justify-between glass-panel border-r border-slate-200 dark:border-slate-800 ${
        collapsed ? 'w-20' : 'w-64'
      }`}
    >
      {/* Top Header / Profile Info */}
      <div className="p-4 border-b border-slate-200 dark:border-slate-800/80">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-indigo-600 to-purple-500 flex items-center justify-center font-bold text-white shadow-lg shadow-indigo-500/30 shrink-0">
            {user?.full_name?.charAt(0) || 'P'}
          </div>
          {!collapsed && (
            <div className="overflow-hidden">
              <div className="flex items-center gap-2">
                <span className="font-semibold text-sm text-slate-800 dark:text-slate-100 truncate">{user?.full_name || 'Parth Sharma'}</span>
              </div>
              <div className="flex items-center gap-1.5 mt-0.5">
                <span className="text-xs text-slate-400">Recruiter</span>
                <span className="text-[10px] font-semibold bg-indigo-500/20 text-indigo-400 px-1.5 py-0.5 rounded-md border border-indigo-500/30">
                  PRO
                </span>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Navigation Items */}
      <div className="px-3 py-4 flex-1 overflow-y-auto space-y-1">
        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = activeTab === item.id || (item.id === 'jobs' && activeTab === 'campaigns') || (item.id === 'insights' && (activeTab === 'analytics' || activeTab === 'reports'));
          return (
            <button
              key={item.id}
              onClick={() => setActiveTab(item.id)}
              className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all duration-200 group ${
                isActive
                  ? 'bg-indigo-600 text-white shadow-md shadow-indigo-600/30 font-semibold'
                  : 'text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-100 hover:bg-slate-100 dark:hover:bg-slate-800/50'
              }`}
            >
              <Icon className={`w-5 h-5 shrink-0 ${isActive ? 'text-white' : 'text-slate-400 group-hover:text-slate-600 dark:group-hover:text-slate-200'}`} />
              {!collapsed && (
                <span className="flex-1 text-left truncate">
                  {item.label}
                </span>
              )}
            </button>
          );
        })}
      </div>

      {/* Bottom Upgrade Banner & Controls */}
      <div className="p-3 space-y-3 border-t border-slate-200 dark:border-slate-800/80">
        {!collapsed && (
          <div className="bg-gradient-to-b from-slate-50 to-indigo-50/20 dark:from-slate-900 dark:to-indigo-950/40 border border-indigo-500/20 p-3.5 rounded-2xl relative overflow-hidden group">
            <div className="absolute -right-4 -bottom-4 w-16 h-16 bg-indigo-500/10 rounded-full blur-xl group-hover:bg-indigo-500/20 transition-all"></div>
            <div className="flex items-center gap-2 mb-1.5">
              <Crown className="w-4 h-4 text-amber-400" />
              <span className="text-xs font-semibold text-slate-800 dark:text-slate-100">Enterprise AI</span>
            </div>
            <p className="text-[11px] text-slate-500 dark:text-slate-400 mb-3 leading-relaxed">
              Global AI Copilot active & ready across all pages.
            </p>
          </div>
        )}

        {/* Dark Mode Toggle & Collapse Controls */}
        <div className="flex items-center justify-between gap-2 px-1">
          <div className="flex items-center bg-slate-100 dark:bg-slate-900 p-1 rounded-xl border border-slate-200 dark:border-slate-800">
            <button
              onClick={() => setDarkMode(false)}
              className={`p-1.5 rounded-lg text-xs transition-colors ${!darkMode ? 'bg-white dark:bg-slate-800 text-amber-500 dark:text-amber-400 shadow-sm' : 'text-slate-500 hover:text-slate-700 dark:hover:text-slate-300'}`}
              title="Light Mode"
            >
              <Sun className="w-4 h-4" />
            </button>
            <button
              onClick={() => setDarkMode(true)}
              className={`p-1.5 rounded-lg text-xs transition-colors ${darkMode ? 'bg-white dark:bg-slate-800 text-indigo-600 dark:text-indigo-400 shadow-sm' : 'text-slate-500 hover:text-slate-700 dark:hover:text-slate-300'}`}
              title="Dark Mode"
            >
              <Moon className="w-4 h-4" />
            </button>
          </div>

          <button
            onClick={() => setCollapsed(!collapsed)}
            className="p-2 text-slate-500 hover:text-slate-700 dark:text-slate-400 dark:hover:text-slate-100 bg-slate-100 hover:bg-slate-200 dark:bg-slate-900 dark:hover:bg-slate-800 rounded-xl border border-slate-200 dark:border-slate-800 transition-colors"
            title={collapsed ? 'Expand Sidebar' : 'Collapse Sidebar'}
          >
            {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
          </button>
        </div>
      </div>
    </aside>
  );
};
