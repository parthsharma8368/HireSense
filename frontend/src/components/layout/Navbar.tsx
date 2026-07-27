import React, { useState } from 'react';
import { Search, Bell, HelpCircle, LogOut } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { NotificationCenter } from './NotificationCenter';

interface NavbarProps {
  sidebarCollapsed: boolean;
  onOpenCommandPalette?: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({ sidebarCollapsed, onOpenCommandPalette }) => {
  const { user, logout } = useAuth();
  const [showProfileMenu, setShowProfileMenu] = useState(false);
  const [showNotifications, setShowNotifications] = useState(false);
  const [unreadCount, setUnreadCount] = useState(3);
  const [showHelpModal, setShowHelpModal] = useState(false);

  return (
    <>
      <header
        className={`fixed top-0 right-0 h-16 z-20 transition-all duration-300 glass-panel border-b border-slate-200 dark:border-slate-800/80 flex items-center justify-between px-6 ${
          sidebarCollapsed ? 'left-20' : 'left-64'
        }`}
      >
        {/* Search Input Bar with Command K Shortcut */}
        <div
          onClick={onOpenCommandPalette}
          className="relative w-96 max-w-full cursor-pointer group"
        >
          <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-slate-400 group-hover:text-indigo-400 transition-colors">
            <Search className="w-4 h-4" />
          </div>
          <div className="w-full bg-slate-100/80 dark:bg-slate-900/80 border border-slate-200 dark:border-slate-800 group-hover:border-indigo-500/50 rounded-xl pl-10 pr-12 py-2 text-xs text-slate-500 dark:text-slate-400 transition-all flex items-center justify-between">
            <span>Search candidates, jobs, skills...</span>
          </div>
          <div className="absolute inset-y-0 right-0 pr-3 flex items-center pointer-events-none">
            <kbd className="hidden sm:inline-flex items-center gap-1 text-[10px] font-semibold bg-slate-200 dark:bg-slate-800 text-slate-500 dark:text-slate-400 px-1.5 py-0.5 rounded border border-slate-300 dark:border-slate-700">
              ⌘K
            </kbd>
          </div>
        </div>

        {/* Right Controls & Profile */}
        <div className="flex items-center gap-4">
          {/* Notifications Icon with Badge */}
          <button
            onClick={() => setShowNotifications(true)}
            className="relative p-2 text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-100 hover:bg-slate-100 dark:hover:bg-slate-800/60 rounded-xl transition-colors"
            title="Notifications"
          >
            <Bell className="w-5 h-5" />
            {unreadCount > 0 && (
              <span className="absolute top-1.5 right-1.5 w-4 h-4 bg-indigo-600 text-[10px] font-bold text-white rounded-full flex items-center justify-center border-2 border-white dark:border-[#0B0F17]">
                {unreadCount}
              </span>
            )}
          </button>

          {/* Help Circle */}
          <button
            onClick={() => setShowHelpModal(true)}
            className="p-2 text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-100 hover:bg-slate-100 dark:hover:bg-slate-800/60 rounded-xl transition-colors"
            title="Help & Documentation"
          >
            <HelpCircle className="w-5 h-5" />
          </button>

          {/* User Profile Avatar Pill */}
          <div className="relative">
            <button
              onClick={() => setShowProfileMenu(!showProfileMenu)}
              className="flex items-center gap-2 p-1 pl-2 pr-3 bg-slate-100/80 hover:bg-slate-200 dark:bg-slate-900/80 dark:hover:bg-slate-800 border border-slate-200 dark:border-slate-800 rounded-xl transition-all"
            >
              <div className="w-7 h-7 rounded-lg bg-indigo-600 flex items-center justify-center font-bold text-xs text-white">
                {user?.full_name?.charAt(0) || 'P'}
              </div>
              <span className="text-xs font-semibold text-slate-700 dark:text-slate-200">{user?.full_name?.split(' ')[0] || 'Parth'}</span>
            </button>

            {/* Profile Dropdown */}
            {showProfileMenu && (
              <div className="absolute right-0 mt-2 w-48 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl shadow-xl p-2 z-50 animate-in fade-in slide-in-from-top-2 duration-200">
                <div className="px-3 py-2 border-b border-slate-200 dark:border-slate-800/80 mb-1">
                  <p className="text-xs font-semibold text-slate-900 dark:text-slate-100">{user?.full_name}</p>
                  <p className="text-[11px] text-slate-500 dark:text-slate-400 truncate">{user?.email}</p>
                </div>
                <button
                  onClick={logout}
                  className="w-full flex items-center gap-2 px-3 py-2 text-xs font-medium text-rose-500 dark:text-rose-400 hover:bg-rose-500/10 rounded-xl transition-colors"
                >
                  <LogOut className="w-4 h-4" />
                  Sign Out
                </button>
              </div>
            )}
          </div>
        </div>
      </header>

      {/* Notification Center Drawer */}
      <NotificationCenter
        isOpen={showNotifications}
        onClose={() => setShowNotifications(false)}
        unreadCount={unreadCount}
        setUnreadCount={setUnreadCount}
      />

      {/* Help Modal */}
      {showHelpModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 dark:bg-black/70 backdrop-blur-md flex items-center justify-center p-4">
          <div className="glass-card w-full max-w-md p-6 rounded-3xl border border-slate-200 dark:border-slate-800 shadow-2xl relative">
            <h3 className="text-base font-bold text-slate-900 dark:text-slate-100 mb-2">HireSense AI Assistance</h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed mb-4">
              HireSense AI is an enterprise AI Recruitment Operating System. Press <code className="bg-slate-100 dark:bg-slate-800 px-1.5 py-0.5 rounded text-indigo-600 dark:text-indigo-300">⌘K</code> anywhere to open global search and quick actions.
            </p>
            <div className="space-y-2 text-xs text-slate-700 dark:text-slate-300">
              <div className="p-2.5 bg-slate-100 dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800">
                <strong>Keyboard Shortcuts:</strong> <code className="text-indigo-600 dark:text-indigo-300">⌘K</code> Global Search • <code className="text-indigo-600 dark:text-indigo-300">ESC</code> Close Modals
              </div>
              <div className="p-2.5 bg-slate-100 dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800">
                <strong>Support Email:</strong> support@hiresense.ai
              </div>
            </div>
            <button
              onClick={() => setShowHelpModal(false)}
              className="w-full mt-5 py-2.5 bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl text-xs font-bold transition-all"
            >
              Close
            </button>
          </div>
        </div>
      )}
    </>
  );
};
