import React, { useState, useEffect, useRef } from 'react';
import {
  Search,
  Command,
  LayoutDashboard,
  Briefcase,
  Users,
  Brain,
  BarChart3,
  Settings,
  Upload,
  Calendar,
  Plus,
  Sparkles,
  ChevronRight,
} from 'lucide-react';
import { apiClient, type Candidate, type JobCampaign } from '../../api/client';

interface CommandPaletteProps {
  isOpen: boolean;
  onClose: () => void;
  onNavigate: (tab: string) => void;
  onOpenUpload?: () => void;
  onOpenSchedule?: () => void;
}

export const CommandPalette: React.FC<CommandPaletteProps> = ({
  isOpen,
  onClose,
  onNavigate,
  onOpenUpload,
  onOpenSchedule,
}) => {
  const [query, setQuery] = useState('');
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [jobs, setJobs] = useState<JobCampaign[]>([]);
  const [loading, setLoading] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (isOpen) {
      setTimeout(() => inputRef.current?.focus(), 50);
      setQuery('');
      setCandidates([]);
      setJobs([]);
    }
  }, [isOpen]);

  // Handle live search
  useEffect(() => {
    if (!query.trim()) {
      setCandidates([]);
      setJobs([]);
      return;
    }

    const timer = setTimeout(async () => {
      setLoading(true);
      try {
        const [candRes, jobRes] = await Promise.allSettled([
          apiClient.get<Candidate[]>(`/candidates/search?query=${encodeURIComponent(query)}`),
          apiClient.get<JobCampaign[]>('/jobs/'),
        ]);

        if (candRes.status === 'fulfilled') {
          setCandidates(candRes.value.data.slice(0, 5));
        }
        if (jobRes.status === 'fulfilled') {
          const filteredJobs = jobRes.value.data.filter(j =>
            j.title.toLowerCase().includes(query.toLowerCase()) ||
            j.company.toLowerCase().includes(query.toLowerCase())
          ).slice(0, 3);
          setJobs(filteredJobs);
        }
      } catch (err) {
        console.error('Command palette search error:', err);
      } finally {
        setLoading(false);
      }
    }, 200);

    return () => clearTimeout(timer);
  }, [query]);

  // Handle escape key
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && isOpen) {
        onClose();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const navItems = [
    { label: 'Dashboard Overview', tab: 'dashboard', icon: LayoutDashboard },
    { label: 'Candidate Intelligence', tab: 'candidates', icon: Users },
    { label: 'Hiring Campaigns', tab: 'campaigns', icon: Briefcase },
    { label: 'Interview Copilot', tab: 'interviews', icon: Brain },
    { label: 'Analytics & Reports', tab: 'analytics', icon: BarChart3 },
    { label: 'Settings & Integrations', tab: 'settings', icon: Settings },
  ];

  const quickActions = [
    { label: 'Bulk Upload Resumes', action: () => { onClose(); onNavigate('candidates'); onOpenUpload?.(); }, icon: Upload },
    { label: 'Schedule Interview', action: () => { onClose(); onNavigate('interviews'); onOpenSchedule?.(); }, icon: Calendar },
    { label: 'Create New Campaign', action: () => { onClose(); onNavigate('campaigns'); }, icon: Plus },
  ];

  const filteredNav = navItems.filter(item =>
    item.label.toLowerCase().includes(query.toLowerCase())
  );

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/40 dark:bg-black/75 backdrop-blur-md flex items-start justify-center pt-24 px-4">
      <div className="glass-card w-full max-w-2xl rounded-3xl border border-slate-200 dark:border-slate-800 shadow-2xl overflow-hidden animate-in fade-in zoom-in-95 duration-150">
        {/* Search Input Header */}
        <div className="p-4 border-b border-slate-200 dark:border-slate-800 flex items-center gap-3">
          <Search className="w-5 h-5 text-indigo-400 shrink-0" />
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Type a command, candidate name, skill, or campaign..."
            className="w-full bg-transparent text-sm text-slate-800 dark:text-slate-100 placeholder-slate-400 dark:placeholder-slate-500 focus:outline-none"
          />
          <kbd className="text-[10px] font-bold bg-slate-100 dark:bg-slate-900 text-slate-600 dark:text-slate-500 px-2 py-1 rounded border border-slate-200 dark:border-slate-800 uppercase shrink-0">
            ESC to exit
          </kbd>
        </div>

        {/* Results Body */}
        <div className="p-3 max-h-96 overflow-y-auto space-y-4">
          {loading && (
            <div className="p-4 text-center text-xs text-slate-500 flex items-center justify-center gap-2">
              <div className="w-3.5 h-3.5 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin" />
              Searching database...
            </div>
          )}

          {/* Candidate Results */}
          {candidates.length > 0 && (
            <div>
              <p className="text-[10px] font-bold text-slate-500 uppercase tracking-wider px-3 mb-1.5 flex items-center gap-1.5">
                <Sparkles className="w-3 h-3 text-indigo-400" />
                Matching Candidates ({candidates.length})
              </p>
              <div className="space-y-1">
                {candidates.map(c => (
                  <button
                    key={c.id}
                    onClick={() => {
                      onClose();
                      onNavigate('candidates');
                    }}
                    className="w-full flex items-center justify-between p-2.5 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-900/80 transition-all text-left group border border-transparent hover:border-slate-200 dark:hover:border-slate-800"
                  >
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 rounded-lg bg-indigo-500/10 border border-indigo-500/20 flex items-center justify-center text-xs font-bold text-indigo-400">
                        {c.full_name.charAt(0)}
                      </div>
                      <div>
                        <p className="text-xs font-bold text-slate-850 dark:text-slate-200 group-hover:text-indigo-600 dark:group-hover:text-white">{c.full_name}</p>
                        <p className="text-[11px] text-slate-500">{c.skills?.slice(0, 3).join(', ')}</p>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-extrabold text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded border border-emerald-500/20">
                        {Math.round(c.score)}%
                      </span>
                      <ChevronRight className="w-4 h-4 text-slate-600 group-hover:text-slate-300" />
                    </div>
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Job Campaign Results */}
          {jobs.length > 0 && (
            <div>
              <p className="text-[10px] font-bold text-slate-500 uppercase tracking-wider px-3 mb-1.5 flex items-center gap-1.5">
                <Briefcase className="w-3 h-3 text-purple-400" />
                Matching Campaigns
              </p>
              <div className="space-y-1">
                {jobs.map(j => (
                  <button
                    key={j.id}
                    onClick={() => {
                      onClose();
                      onNavigate('campaigns');
                    }}
                    className="w-full flex items-center justify-between p-2.5 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-900/80 transition-all text-left group border border-transparent hover:border-slate-200 dark:hover:border-slate-800"
                  >
                    <div>
                      <p className="text-xs font-bold text-slate-850 dark:text-slate-200 group-hover:text-indigo-600 dark:group-hover:text-white">{j.title}</p>
                      <p className="text-[11px] text-slate-500">{j.company} • {j.experience_years} yrs exp req.</p>
                    </div>
                    <ChevronRight className="w-4 h-4 text-slate-600 group-hover:text-slate-300" />
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Navigation Shortcuts */}
          {filteredNav.length > 0 && (
            <div>
              <p className="text-[10px] font-bold text-slate-500 uppercase tracking-wider px-3 mb-1.5">Navigation</p>
              <div className="space-y-1">
                {filteredNav.map(item => {
                  const Icon = item.icon;
                  return (
                    <button
                      key={item.tab}
                      onClick={() => {
                        onClose();
                        onNavigate(item.tab);
                      }}
                      className="w-full flex items-center justify-between p-2.5 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-900/80 transition-all text-left group border border-transparent hover:border-slate-200 dark:hover:border-slate-800"
                    >
                      <div className="flex items-center gap-3">
                        <Icon className="w-4 h-4 text-slate-400 group-hover:text-indigo-400 transition-colors" />
                        <span className="text-xs font-semibold text-slate-700 dark:text-slate-300 group-hover:text-indigo-600 dark:group-hover:text-white">{item.label}</span>
                      </div>
                      <kbd className="text-[10px] text-slate-600 group-hover:text-slate-400">Jump to →</kbd>
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {/* Quick Actions */}
          {!query && (
            <div>
              <p className="text-[10px] font-bold text-slate-500 uppercase tracking-wider px-3 mb-1.5">Quick Actions</p>
              <div className="space-y-1">
                {quickActions.map(action => {
                  const Icon = action.icon;
                  return (
                    <button
                      key={action.label}
                      onClick={action.action}
                      className="w-full flex items-center justify-between p-2.5 rounded-xl hover:bg-slate-100 dark:hover:bg-slate-900/80 transition-all text-left group border border-transparent hover:border-slate-200 dark:hover:border-slate-800"
                    >
                      <div className="flex items-center gap-3">
                        <Icon className="w-4 h-4 text-purple-400" />
                        <span className="text-xs font-semibold text-slate-700 dark:text-slate-300 group-hover:text-indigo-600 dark:group-hover:text-white">{action.label}</span>
                      </div>
                      <ChevronRight className="w-4 h-4 text-slate-600 group-hover:text-slate-300" />
                    </button>
                  );
                })}
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="p-3 border-t border-slate-200 dark:border-slate-800/80 bg-slate-100 dark:bg-slate-950/50 flex items-center justify-between text-[11px] text-slate-500 px-4">
          <div className="flex items-center gap-2">
            <Command className="w-3.5 h-3.5 text-indigo-400" />
            <span>HireSense AI Command Center</span>
          </div>
          <span>Navigation & Instant Search</span>
        </div>
      </div>
    </div>
  );
};
