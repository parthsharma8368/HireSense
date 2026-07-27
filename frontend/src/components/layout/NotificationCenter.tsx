import React, { useState } from 'react';
import {
  Bell,
  CheckCircle2,
  Calendar,
  FileCheck,
  Brain,
  Sparkles,
  X,
  Clock,
  Trash2,
  CheckCheck,
} from 'lucide-react';

export interface NotificationItem {
  id: string;
  title: string;
  message: string;
  timestamp: string;
  read: boolean;
  type: 'resume' | 'interview' | 'candidate' | 'system';
}

const INITIAL_NOTIFICATIONS: NotificationItem[] = [
  {
    id: 'n1',
    title: 'Resume Processing Complete',
    message: 'Uploaded resume for Parth Sharma has been ingested and scored (100% Match).',
    timestamp: '10 min ago',
    read: false,
    type: 'resume',
  },
  {
    id: 'n2',
    title: 'Interview Debrief Ready',
    message: 'Interview debrief submitted for Priya Sharma with recommendation: Yes.',
    timestamp: '1 hour ago',
    read: false,
    type: 'interview',
  },
  {
    id: 'n3',
    title: 'Candidate Shortlisted',
    message: 'Arjun Patel status was updated to Shortlisted for Senior Backend Developer.',
    timestamp: '2 hours ago',
    read: false,
    type: 'candidate',
  },
  {
    id: 'n4',
    title: 'AI Model Updated',
    message: 'Groq Llama 3.3 & Gemini 1.5 embedding engines synchronized successfully.',
    timestamp: '1 day ago',
    read: true,
    type: 'system',
  },
];

interface NotificationCenterProps {
  isOpen: boolean;
  onClose: () => void;
  unreadCount: number;
  setUnreadCount: React.Dispatch<React.SetStateAction<number>>;
}

export const NotificationCenter: React.FC<NotificationCenterProps> = ({
  isOpen,
  onClose,
  setUnreadCount,
}) => {
  const [notifications, setNotifications] = useState<NotificationItem[]>(INITIAL_NOTIFICATIONS);
  const [filter, setFilter] = useState<'all' | 'unread' | 'system'>('all');

  if (!isOpen) return null;

  const markAllAsRead = () => {
    setNotifications(prev => prev.map(n => ({ ...n, read: true })));
    setUnreadCount(0);
  };

  const toggleRead = (id: string) => {
    setNotifications(prev => {
      const updated = prev.map(n => n.id === id ? { ...n, read: !n.read } : n);
      setUnreadCount(updated.filter(n => !n.read).length);
      return updated;
    });
  };

  const removeNotification = (id: string) => {
    setNotifications(prev => {
      const updated = prev.filter(n => n.id !== id);
      setUnreadCount(updated.filter(n => !n.read).length);
      return updated;
    });
  };

  const filtered = notifications.filter(n => {
    if (filter === 'unread') return !n.read;
    if (filter === 'system') return n.type === 'system';
    return true;
  });

  const getIcon = (type: NotificationItem['type']) => {
    switch (type) {
      case 'resume': return <FileCheck className="w-4 h-4 text-emerald-400" />;
      case 'interview': return <Calendar className="w-4 h-4 text-purple-400" />;
      case 'candidate': return <Brain className="w-4 h-4 text-indigo-400" />;
      default: return <Sparkles className="w-4 h-4 text-amber-400" />;
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/40 dark:bg-black/60 backdrop-blur-sm flex justify-end">
      <div className="glass-panel w-full max-w-sm h-full border-l border-slate-200 dark:border-slate-800 flex flex-col animate-in slide-in-from-right duration-200">
        {/* Header */}
        <div className="p-5 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Bell className="w-4 h-4 text-indigo-400" />
            <h3 className="text-sm font-bold text-slate-900 dark:text-slate-100">Notifications</h3>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={markAllAsRead}
              className="p-1.5 text-[11px] font-semibold text-indigo-600 dark:text-indigo-400 hover:bg-indigo-500/10 rounded-lg transition-colors flex items-center gap-1"
              title="Mark all as read"
            >
              <CheckCheck className="w-3.5 h-3.5" />
              Mark all read
            </button>
            <button onClick={onClose} className="p-1 text-slate-500 hover:text-slate-950 dark:text-slate-400 dark:hover:text-white rounded-lg">
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Filter Strip */}
        <div className="px-4 py-2 border-b border-slate-200 dark:border-slate-800/80 bg-slate-100 dark:bg-slate-900/40 flex gap-2">
          {(['all', 'unread', 'system'] as const).map(f => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              className={`px-3 py-1 rounded-lg text-xs font-semibold capitalize transition-all ${
                filter === f
                  ? 'bg-indigo-600 text-white'
                  : 'text-slate-500 dark:text-slate-400 hover:text-slate-800 dark:hover:text-slate-200'
              }`}
            >
              {f}
            </button>
          ))}
        </div>

        {/* List */}
        <div className="p-4 space-y-3 flex-1 overflow-y-auto">
          {filtered.length === 0 ? (
            <div className="py-12 text-center text-xs text-slate-500 space-y-2">
              <CheckCircle2 className="w-8 h-8 text-slate-700 mx-auto" />
              <p>No notifications match this filter</p>
            </div>
          ) : (
            filtered.map(n => (
              <div
                key={n.id}
                className={`p-3.5 rounded-2xl border transition-all space-y-1.5 relative group ${
                  n.read
                    ? 'bg-slate-50 dark:bg-slate-900/40 border-slate-200 dark:border-slate-800/60 opacity-70'
                    : 'bg-white dark:bg-slate-900 border-slate-200 dark:border-indigo-500/30 shadow-md shadow-indigo-600/5'
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <div className="p-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700">
                      {getIcon(n.type)}
                    </div>
                    <p className="text-xs font-bold text-slate-900 dark:text-slate-100">{n.title}</p>
                  </div>
                  <button
                    onClick={() => removeNotification(n.id)}
                    className="opacity-0 group-hover:opacity-100 p-1 text-slate-500 hover:text-rose-400 transition-all"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
                <p className="text-[11px] text-slate-700 dark:text-slate-300 leading-relaxed pl-8">{n.message}</p>
                <div className="flex items-center justify-between pl-8 pt-1 text-[10px] text-slate-500">
                  <span className="flex items-center gap-1">
                    <Clock className="w-3 h-3" />
                    {n.timestamp}
                  </span>
                  <button
                    onClick={() => toggleRead(n.id)}
                    className="text-indigo-600 dark:text-indigo-400 hover:underline font-semibold"
                  >
                    {n.read ? 'Mark unread' : 'Mark read'}
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
};
