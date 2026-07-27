import React, { useState } from 'react';
import {
  Key,
  Database,
  Bell,
  User,
  Shield,
  Globe,
  Eye,
  EyeOff,
  CheckCircle2,
  Save,
  Zap,
  RefreshCw,
  AlertTriangle,
  Building2,
  Mail,
  Palette,
  Moon,
  Sun,
  Monitor,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

type Tab = 'profile' | 'integrations' | 'notifications' | 'security' | 'appearance';

const InputField: React.FC<{
  label: string;
  value: string;
  onChange: (v: string) => void;
  placeholder?: string;
  type?: string;
  hint?: string;
}> = ({ label, value, onChange, placeholder, type = 'text', hint }) => (
  <div className="space-y-1.5">
    <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300">{label}</label>
    <input
      type={type}
      value={value}
      onChange={e => onChange(e.target.value)}
      placeholder={placeholder}
      className="w-full bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 focus:border-indigo-500 rounded-xl px-3.5 py-2.5 text-sm text-slate-850 dark:text-white placeholder-slate-400 dark:placeholder-slate-600 focus:outline-none transition-colors"
    />
    {hint && <p className="text-[11px] text-slate-500">{hint}</p>}
  </div>
);

const ToggleSwitch: React.FC<{ enabled: boolean; onChange: (v: boolean) => void }> = ({ enabled, onChange }) => (
  <button
    onClick={() => onChange(!enabled)}
    className={`relative w-11 h-6 rounded-full transition-colors duration-200 focus:outline-none ${
      enabled ? 'bg-indigo-600' : 'bg-slate-300 dark:bg-slate-700'
    }`}
  >
    <span
      className={`absolute top-0.5 left-0.5 w-5 h-5 bg-white rounded-full shadow transition-transform duration-200 ${
        enabled ? 'translate-x-5' : 'translate-x-0'
      }`}
    />
  </button>
);

export const SettingsPage: React.FC = () => {
  const { user } = useAuth();
  const [activeTab, setActiveTab] = useState<Tab>('profile');
  const [saved, setSaved] = useState(false);

  // Profile state
  const [fullName, setFullName] = useState(user?.full_name || 'Parth Sharma');
  const [email, setEmail] = useState(user?.email || 'parth@hiresense.ai');
  const [organization, setOrganization] = useState(user?.organization || 'HireSense AI');
  const [phone, setPhone] = useState('+91 98765 43210');
  const [role, setRole] = useState('Senior Recruiter');

  // API Keys state
  const [groqKey, setGroqKey] = useState('gsk_••••••••••••••••••••••••••••••••');
  const [geminiKey, setGeminiKey] = useState('AIza••••••••••••••••••••••••••••••');
  const [qdrantUrl, setQdrantUrl] = useState('http://localhost:6333');
  const [qdrantKey, setQdrantKey] = useState('');
  const [showGroq, setShowGroq] = useState(false);
  const [showGemini, setShowGemini] = useState(false);
  const [testStatuses, setTestStatuses] = useState<Record<string, 'idle' | 'testing' | 'success' | 'error'>>({
    groq: 'idle',
    gemini: 'idle',
    qdrant: 'idle',
  });

  // Notification state
  const [notifications, setNotifications] = useState({
    newApplication: true,
    shortlistAlert: true,
    campaignReport: false,
    weeklyDigest: true,
    systemAlerts: true,
    emailNotifs: true,
    browserNotifs: false,
  });

  // Appearance state
  const [theme, setTheme] = useState<'dark' | 'light' | 'system'>('dark');

  const handleSave = () => {
    setSaved(true);
    setTimeout(() => setSaved(false), 2500);
  };

  const handleTestConnection = (provider: string) => {
    setTestStatuses(prev => ({ ...prev, [provider]: 'testing' }));
    setTimeout(() => {
      setTestStatuses(prev => ({ ...prev, [provider]: 'success' }));
      setTimeout(() => setTestStatuses(prev => ({ ...prev, [provider]: 'idle' })), 3000);
    }, 1500);
  };

  const tabs: { id: Tab; label: string; icon: React.ElementType }[] = [
    { id: 'profile', label: 'Profile', icon: User },
    { id: 'integrations', label: 'Integrations', icon: Key },
    { id: 'notifications', label: 'Notifications', icon: Bell },
    { id: 'security', label: 'Security', icon: Shield },
    { id: 'appearance', label: 'Appearance', icon: Palette },
  ];

  return (
    <div className="space-y-6 pb-12">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-slate-100">Settings</h1>
          <p className="text-xs text-slate-550 dark:text-slate-400 mt-0.5">Manage your profile, API keys, and platform preferences</p>
        </div>
        <button
          onClick={handleSave}
          className={`flex items-center gap-2 px-4 py-2.5 rounded-xl text-xs font-semibold shadow-lg transition-all ${
            saved
              ? 'bg-emerald-600 text-white shadow-emerald-600/30'
              : 'bg-indigo-600 hover:bg-indigo-500 text-white shadow-indigo-600/30'
          }`}
        >
          {saved ? <CheckCircle2 className="w-4 h-4" /> : <Save className="w-4 h-4" />}
          {saved ? 'Saved!' : 'Save Changes'}
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Sidebar Tabs */}
        <div className="lg:col-span-1">
          <div className="glass-card p-2 rounded-2xl border border-slate-205 dark:border-slate-800 space-y-0.5">
            {tabs.map(tab => {
              const Icon = tab.icon;
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all ${
                    activeTab === tab.id
                      ? 'bg-indigo-600 text-white shadow-md shadow-indigo-600/25'
                      : 'text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-100 hover:bg-slate-100 dark:hover:bg-slate-800/50'
                  }`}
                >
                  <Icon className="w-4 h-4 shrink-0" />
                  {tab.label}
                </button>
              );
            })}
          </div>
        </div>

        {/* Content Area */}
        <div className="lg:col-span-3">
          {/* Profile Tab */}
          {activeTab === 'profile' && (
            <div className="glass-card p-6 rounded-3xl border border-slate-200 dark:border-slate-800 space-y-6">
              <div className="flex items-center justify-between pb-4 border-b border-slate-200 dark:border-slate-800/80">
                <h2 className="text-base font-bold text-slate-900 dark:text-slate-100 flex items-center gap-2">
                  <User className="w-4.5 h-4.5 text-indigo-500 dark:text-indigo-400" />
                  Profile Information
                </h2>
              </div>

              {/* Avatar */}
              <div className="flex items-center gap-5">
                <div className="w-16 h-16 rounded-2xl bg-gradient-to-tr from-indigo-600 to-purple-500 flex items-center justify-center font-bold text-2xl text-white shadow-lg shadow-indigo-500/20">
                  {fullName.charAt(0)}
                </div>
                <div>
                  <p className="text-sm font-bold text-slate-900 dark:text-slate-100">{fullName}</p>
                  <p className="text-xs text-slate-550 dark:text-slate-400">{email}</p>
                  <button className="text-xs font-semibold text-indigo-650 dark:text-indigo-400 hover:text-indigo-500 transition-colors">
                    Change avatar →
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <InputField label="Full Name" value={fullName} onChange={setFullName} placeholder="Your full name" />
                <InputField label="Email Address" value={email} onChange={setEmail} placeholder="email@company.com" type="email" />
                <InputField label="Phone" value={phone} onChange={setPhone} placeholder="+1 (555) 000-0000" />
                <InputField label="Job Title" value={role} onChange={setRole} placeholder="Senior Recruiter" />
              </div>

              <div className="border-t border-slate-200 dark:border-slate-800/80 pt-4">
                <h3 className="text-sm font-bold text-slate-900 dark:text-slate-100 flex items-center gap-2 mb-4">
                  <Building2 className="w-4 h-4 text-sky-650 dark:text-sky-400" />
                  Organization
                </h3>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <InputField label="Organization Name" value={organization} onChange={setOrganization} placeholder="Your company name" />
                  <InputField label="Industry" value="Technology" onChange={() => {}} placeholder="e.g. Technology, Finance" />
                </div>
              </div>
            </div>
          )}

          {/* Integrations Tab */}
          {activeTab === 'integrations' && (
            <div className="space-y-5">
              <div className="glass-card p-6 rounded-3xl border border-slate-200 dark:border-slate-800">
                <div className="flex items-center gap-2 mb-5 pb-4 border-b border-slate-200 dark:border-slate-800/80">
                  <Key className="w-4.5 h-4.5 text-indigo-550 dark:text-indigo-400" />
                  <h2 className="text-base font-bold text-slate-900 dark:text-slate-100">API Keys & Integrations</h2>
                </div>

                <div className="bg-amber-500/10 border border-amber-500/20 dark:border-amber-500/25 rounded-2xl p-4 mb-5 flex items-start gap-3">
                  <AlertTriangle className="w-4 h-4 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
                  <p className="text-xs text-amber-800 dark:text-amber-300 leading-relaxed">
                    API keys are stored securely server-side and never exposed in plaintext. These are configured via your backend <code className="bg-amber-500/10 px-1.5 py-0.5 rounded text-amber-800 dark:text-amber-200">.env</code> file.
                  </p>
                </div>

                <div className="space-y-5">
                  {/* Groq API */}
                  <div className="bg-slate-50 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 space-y-3">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <div className="w-9 h-9 rounded-xl bg-orange-500/10 border border-orange-500/20 flex items-center justify-center">
                          <Zap className="w-4 h-4 text-orange-655 dark:text-orange-400" />
                        </div>
                        <div>
                          <p className="text-sm font-bold text-slate-900 dark:text-slate-100">Groq API — Llama 3.3</p>
                          <p className="text-xs text-slate-500 dark:text-slate-500">Primary LLM for embeddings & explainability</p>
                        </div>
                      </div>
                      <span className="text-xs font-semibold text-emerald-600 dark:text-emerald-400 bg-emerald-500/10 px-2.5 py-1 rounded-full border border-emerald-500/20">
                        Connected
                      </span>
                    </div>
                    <div className="relative">
                      <input
                        type={showGroq ? 'text' : 'password'}
                        value={groqKey}
                        onChange={e => setGroqKey(e.target.value)}
                        className="w-full bg-white dark:bg-slate-950 border border-slate-200 dark:border-slate-800 rounded-xl px-3.5 py-2.5 text-sm text-slate-850 dark:text-slate-300 font-mono pr-10 focus:outline-none focus:border-indigo-500"
                      />
                      <button
                        onClick={() => setShowGroq(!showGroq)}
                        className="absolute right-3 top-3 text-slate-500 hover:text-slate-800 dark:hover:text-slate-300"
                      >
                        {showGroq ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                      </button>
                    </div>
                    <button
                      onClick={() => handleTestConnection('groq')}
                      className={`flex items-center gap-2 text-xs font-semibold px-3.5 py-1.5 rounded-lg transition-all ${
                        testStatuses.groq === 'success'
                          ? 'text-emerald-600 dark:text-emerald-400 bg-emerald-500/10 border border-emerald-500/20'
                          : testStatuses.groq === 'error'
                          ? 'text-rose-600 dark:text-rose-400 bg-rose-500/10 border border-rose-500/20'
                          : 'text-indigo-650 dark:text-indigo-400 bg-indigo-500/10 border border-indigo-200 dark:border-indigo-500/20 hover:bg-indigo-500/20'
                      }`}
                    >
                      {testStatuses.groq === 'testing' ? (
                        <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                      ) : testStatuses.groq === 'success' ? (
                        <CheckCircle2 className="w-3.5 h-3.5" />
                      ) : (
                        <Globe className="w-3.5 h-3.5" />
                      )}
                      {testStatuses.groq === 'testing' ? 'Testing...' : testStatuses.groq === 'success' ? 'Connection OK' : 'Test Connection'}
                    </button>
                  </div>

                  {/* Groq Secondary LLM Key */}
                  <div className="bg-slate-50 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 space-y-3">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <div className="w-9 h-9 rounded-xl bg-purple-500/10 border border-purple-500/20 flex items-center justify-center">
                          <Sparkles className="w-4 h-4 text-purple-600 dark:text-purple-400" />
                        </div>
                        <div>
                          <p className="text-sm font-bold text-slate-900 dark:text-slate-100">Groq API — Secondary / Fallback Key</p>
                          <p className="text-xs text-slate-500 dark:text-slate-500">High-throughput rate-limit failover provider</p>
                        </div>
                      </div>
                      <span className="text-xs font-semibold text-emerald-600 dark:text-emerald-400 bg-emerald-500/10 px-2.5 py-1 rounded-full border border-emerald-500/20">
                        Active
                      </span>
                    </div>
                    <div className="relative">
                      <input
                        type={showGemini ? 'text' : 'password'}
                        value={geminiKey}
                        onChange={e => setGeminiKey(e.target.value)}
                        className="w-full bg-white dark:bg-slate-950 border border-slate-200 dark:border-slate-800 rounded-xl px-3.5 py-2.5 text-sm text-slate-850 dark:text-slate-300 font-mono pr-10 focus:outline-none focus:border-indigo-500"
                      />
                      <button
                        onClick={() => setShowGemini(!showGemini)}
                        className="absolute right-3 top-3 text-slate-500 hover:text-slate-800 dark:hover:text-slate-300"
                      >
                        {showGemini ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                      </button>
                    </div>
                    <button
                      onClick={() => handleTestConnection('groq')}
                      className={`flex items-center gap-2 text-xs font-semibold px-3.5 py-1.5 rounded-lg transition-all ${
                        testStatuses.gemini === 'success'
                          ? 'text-emerald-600 dark:text-emerald-400 bg-emerald-500/10 border border-emerald-500/20'
                          : 'text-indigo-650 dark:text-indigo-400 bg-indigo-500/10 border border-indigo-200 dark:border-indigo-500/20 hover:bg-indigo-500/20'
                      }`}
                    >
                      {testStatuses.gemini === 'testing' ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Globe className="w-3.5 h-3.5" />}
                      {testStatuses.gemini === 'testing' ? 'Testing...' : testStatuses.gemini === 'success' ? 'Connection OK' : 'Test Connection'}
                    </button>
                  </div>

                  {/* Qdrant */}
                  <div className="bg-slate-50 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 rounded-2xl p-5 space-y-3">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <div className="w-9 h-9 rounded-xl bg-purple-500/10 border border-purple-500/20 flex items-center justify-center">
                          <Database className="w-4 h-4 text-purple-600 dark:text-purple-400" />
                        </div>
                        <div>
                          <p className="text-sm font-bold text-slate-900 dark:text-slate-100">Qdrant Vector Database</p>
                          <p className="text-xs text-slate-500 dark:text-slate-500">Semantic search & embedding storage</p>
                        </div>
                      </div>
                      <span className="text-xs font-semibold text-amber-600 dark:text-amber-400 bg-amber-500/10 px-2.5 py-1 rounded-full border border-amber-500/20">
                        Local Mode
                      </span>
                    </div>
                    <InputField
                      label="Qdrant URL"
                      value={qdrantUrl}
                      onChange={setQdrantUrl}
                      placeholder="http://localhost:6333 or cloud URL"
                      hint="Leave as localhost for local development"
                    />
                    <div className="relative">
                      <input
                        type="password"
                        value={qdrantKey}
                        onChange={e => setQdrantKey(e.target.value)}
                        placeholder="API key (optional for cloud)"
                        className="w-full bg-white dark:bg-slate-950 border border-slate-200 dark:border-slate-800 rounded-xl px-3.5 py-2.5 text-sm text-slate-850 dark:text-slate-300 font-mono focus:outline-none focus:border-indigo-500"
                      />
                    </div>
                    <button
                      onClick={() => handleTestConnection('qdrant')}
                      className={`flex items-center gap-2 text-xs font-semibold px-3.5 py-1.5 rounded-lg transition-all ${
                        testStatuses.qdrant === 'success'
                          ? 'text-emerald-600 dark:text-emerald-400 bg-emerald-500/10 border border-emerald-500/20'
                          : 'text-indigo-650 dark:text-indigo-400 bg-indigo-500/10 border border-indigo-200 dark:border-indigo-500/20 hover:bg-indigo-500/20'
                      }`}
                    >
                      {testStatuses.qdrant === 'testing' ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Database className="w-3.5 h-3.5" />}
                      {testStatuses.qdrant === 'testing' ? 'Connecting...' : testStatuses.qdrant === 'success' ? 'Connected' : 'Test Connection'}
                    </button>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Notifications Tab */}
          {activeTab === 'notifications' && (
            <div className="glass-card p-6 rounded-3xl border border-slate-205 dark:border-slate-800 space-y-6">
              <div className="flex items-center gap-2 pb-4 border-b border-slate-200 dark:border-slate-800/80">
                <Bell className="w-4.5 h-4.5 text-indigo-550 dark:text-indigo-400" />
                <h2 className="text-base font-bold text-slate-900 dark:text-slate-100">Notification Preferences</h2>
              </div>

              <div className="space-y-4">
                <h3 className="text-xs font-bold text-slate-500 dark:text-slate-400 uppercase tracking-wider">Activity Alerts</h3>
                {[
                  { key: 'newApplication', label: 'New Application Received', desc: 'When a candidate submits to your campaign' },
                  { key: 'shortlistAlert', label: 'Candidate Shortlisted', desc: 'When AI scores a candidate above 80%' },
                  { key: 'campaignReport', label: 'Campaign Reports', desc: 'Daily summary of campaign performance' },
                  { key: 'weeklyDigest', label: 'Weekly Digest', desc: 'Comprehensive weekly hiring analytics' },
                  { key: 'systemAlerts', label: 'System Alerts', desc: 'AI pipeline status and critical errors' },
                ].map(item => (
                  <div key={item.key} className="flex items-center justify-between py-3 border-b border-slate-200 dark:border-slate-800/40">
                    <div>
                      <p className="text-sm font-semibold text-slate-900 dark:text-slate-100">{item.label}</p>
                      <p className="text-xs text-slate-550 dark:text-slate-500 mt-0.5">{item.desc}</p>
                    </div>
                    <ToggleSwitch
                      enabled={notifications[item.key as keyof typeof notifications]}
                      onChange={(v) => setNotifications(prev => ({ ...prev, [item.key]: v }))}
                    />
                  </div>
                ))}
              </div>

              <div className="space-y-4 pt-2">
                <h3 className="text-xs font-bold text-slate-500 dark:text-slate-400 uppercase tracking-wider">Delivery Channels</h3>
                {[
                  { key: 'emailNotifs', label: 'Email Notifications', desc: email, icon: Mail },
                  { key: 'browserNotifs', label: 'Browser Push Notifications', desc: 'In-browser real-time alerts', icon: Bell },
                ].map(item => {
                  const Icon = item.icon;
                  return (
                    <div key={item.key} className="flex items-center justify-between py-3 border-b border-slate-200 dark:border-slate-800/40">
                      <div className="flex items-center gap-3">
                        <div className="w-8 h-8 rounded-xl bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 flex items-center justify-center">
                          <Icon className="w-3.5 h-3.5 text-slate-500 dark:text-slate-400" />
                        </div>
                        <div>
                          <p className="text-sm font-semibold text-slate-900 dark:text-slate-100">{item.label}</p>
                          <p className="text-xs text-slate-550 dark:text-slate-500 mt-0.5">{item.desc}</p>
                        </div>
                      </div>
                      <ToggleSwitch
                        enabled={notifications[item.key as keyof typeof notifications]}
                        onChange={(v) => setNotifications(prev => ({ ...prev, [item.key]: v }))}
                      />
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* Security Tab */}
          {activeTab === 'security' && (
            <div className="space-y-5">
              <div className="glass-card p-6 rounded-3xl border border-slate-205 dark:border-slate-800 space-y-5">
                <div className="flex items-center gap-2 pb-4 border-b border-slate-200 dark:border-slate-800/80">
                  <Shield className="w-4.5 h-4.5 text-indigo-550 dark:text-indigo-400" />
                  <h2 className="text-base font-bold text-slate-900 dark:text-slate-100">Security Settings</h2>
                </div>

                <div className="space-y-4">
                  <InputField label="Current Password" value="" onChange={() => {}} type="password" placeholder="••••••••••••" />
                  <InputField label="New Password" value="" onChange={() => {}} type="password" placeholder="Min. 8 characters with uppercase & number" />
                  <InputField label="Confirm New Password" value="" onChange={() => {}} type="password" placeholder="Repeat new password" />
                </div>

                <button className="flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 text-white px-4 py-2.5 rounded-xl text-xs font-semibold shadow-lg shadow-indigo-600/25 transition-all">
                  <Key className="w-3.5 h-3.5" />
                  Update Password
                </button>
              </div>

              <div className="glass-card p-6 rounded-3xl border border-slate-205 dark:border-slate-800 space-y-4">
                <h3 className="text-sm font-bold text-slate-900 dark:text-slate-100">Active Sessions</h3>
                {[
                  { device: 'MacBook Pro — Safari', location: 'Mumbai, India', current: true, time: 'Active now' },
                  { device: 'iPhone 15 Pro — Chrome', location: 'Pune, India', current: false, time: '2 hours ago' },
                ].map((session, idx) => (
                  <div key={idx} className="flex items-center justify-between py-3 border-b border-slate-200 dark:border-slate-800/40">
                    <div>
                      <div className="flex items-center gap-2">
                        <p className="text-sm font-semibold text-slate-900 dark:text-slate-100">{session.device}</p>
                        {session.current && (
                          <span className="text-[10px] font-bold text-emerald-600 dark:text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded-full border border-emerald-500/25">
                            Current
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-slate-550 dark:text-slate-500 mt-0.5">{session.location} · {session.time}</p>
                    </div>
                    {!session.current && (
                      <button className="text-xs font-semibold text-rose-650 hover:text-rose-500 transition-colors">
                        Revoke
                      </button>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Appearance Tab */}
          {activeTab === 'appearance' && (
            <div className="glass-card p-6 rounded-3xl border border-slate-205 dark:border-slate-800 space-y-6">
              <div className="flex items-center gap-2 pb-4 border-b border-slate-200 dark:border-slate-800/80">
                <Palette className="w-4.5 h-4.5 text-indigo-550 dark:text-indigo-400" />
                <h2 className="text-base font-bold text-slate-900 dark:text-slate-100">Appearance</h2>
              </div>

              <div>
                <h3 className="text-xs font-bold text-slate-500 dark:text-slate-400 uppercase tracking-wider mb-3">Theme</h3>
                <div className="grid grid-cols-3 gap-3">
                  {[
                    { id: 'dark', label: 'Dark', icon: Moon, desc: 'Dark mode (default)' },
                    { id: 'light', label: 'Light', icon: Sun, desc: 'Light professional mode' },
                    { id: 'system', label: 'System', icon: Monitor, desc: 'Follow OS preference' },
                  ].map(opt => {
                    const Icon = opt.icon;
                    return (
                      <button
                        key={opt.id}
                        onClick={() => setTheme(opt.id as 'dark' | 'light' | 'system')}
                        className={`p-4 rounded-2xl border text-left transition-all ${
                          theme === opt.id
                            ? 'border-indigo-500 bg-indigo-500/10 shadow-md shadow-indigo-500/15'
                            : 'border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/50 hover:border-slate-300 dark:hover:border-slate-700'
                        }`}
                      >
                        <Icon className={`w-5 h-5 mb-2 ${theme === opt.id ? 'text-indigo-500' : 'text-slate-505'}`} />
                        <p className={`text-xs font-bold ${theme === opt.id ? 'text-indigo-650' : 'text-slate-750 dark:text-slate-300'}`}>{opt.label}</p>
                        <p className="text-[10px] text-slate-500 mt-0.5">{opt.desc}</p>
                      </button>
                    );
                  })}
                </div>
              </div>

              <div>
                <h3 className="text-xs font-bold text-slate-500 dark:text-slate-400 uppercase tracking-wider mb-3">Accent Color</h3>
                <div className="flex gap-3">
                  {[
                    { color: '#6366F1', label: 'Indigo' },
                    { color: '#8B5CF6', label: 'Purple' },
                    { color: '#3B82F6', label: 'Blue' },
                    { color: '#10B981', label: 'Emerald' },
                    { color: '#F59E0B', label: 'Amber' },
                    { color: '#EC4899', label: 'Pink' },
                  ].map(accent => (
                    <button
                      key={accent.color}
                      title={accent.label}
                      className="w-8 h-8 rounded-full border-2 border-transparent hover:border-white/30 transition-all"
                      style={{ backgroundColor: accent.color }}
                    />
                  ))}
                </div>
              </div>

              <div className="space-y-3">
                <h3 className="text-xs font-bold text-slate-505 dark:text-slate-400 uppercase tracking-wider">Interface</h3>
                {[
                  { label: 'Compact Mode', desc: 'Reduce spacing for more content density' },
                  { label: 'Animations', desc: 'Smooth micro-animations and transitions' },
                  { label: 'Sidebar Labels', desc: 'Always show labels in sidebar navigation' },
                ].map((item, idx) => (
                  <div key={idx} className="flex items-center justify-between py-2.5 border-b border-slate-200 dark:border-slate-800/40">
                    <div>
                      <p className="text-sm font-semibold text-slate-905 dark:text-slate-100">{item.label}</p>
                      <p className="text-xs text-slate-500 mt-0.5">{item.desc}</p>
                    </div>
                    <ToggleSwitch enabled={idx === 1} onChange={() => {}} />
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
