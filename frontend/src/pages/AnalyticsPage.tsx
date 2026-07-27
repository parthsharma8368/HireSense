import React, { useEffect, useState } from 'react';
import {
  Download,
  FileSpreadsheet,
  FileJson,
  FileText,
  TrendingUp,
  TrendingDown,
  Users,
  Target,
  Briefcase,
  Clock,
  BarChart3,
  Zap,
  RefreshCw,
} from 'lucide-react';
import {
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  RadarChart,
  Radar,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  CartesianGrid,
  Legend,
} from 'recharts';
import { apiClient, type DashboardMetrics } from '../api/client';

const COLORS = ['#6366F1', '#3B82F6', '#8B5CF6', '#F59E0B', '#10B981', '#EC4899', '#64748B'];

const CustomTooltip = ({ active, payload, label }: any) => {
  if (active && payload && payload.length) {
    return (
      <div className="bg-white dark:bg-[#121824] border border-slate-200 dark:border-slate-700 rounded-xl px-4 py-3 shadow-xl">
        <p className="text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">{label}</p>
        {payload.map((entry: any, i: number) => (
          <p key={i} className="text-xs font-semibold" style={{ color: entry.color || '#6366F1' }}>
            {entry.name}: <span className="text-slate-900 dark:text-white">{entry.value}</span>
          </p>
        ))}
      </div>
    );
  }
  return null;
};

export const AnalyticsPage: React.FC = () => {
  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null);
  const [timeRange, setTimeRange] = useState('This Month');

  useEffect(() => {
    const fetchMetrics = async () => {
      try {
        const res = await apiClient.get<DashboardMetrics>('/dashboard');
        setMetrics(res.data);
      } catch (err) {
        console.error('Failed to load analytics:', err);
      }
    };
    fetchMetrics();
  }, []);

  const handleExport = (format: string) => {
    const token = localStorage.getItem('hiresense_token');
    const url = `/api/v1/analytics/export?format=${format}`;
    if (token) {
      fetch(url, { headers: { Authorization: `Bearer ${token}` } })
        .then(res => res.blob())
        .then(blob => {
          const a = document.createElement('a');
          a.href = URL.createObjectURL(blob);
          a.download = `hiresense_export.${format === 'excel' ? 'xlsx' : format}`;
          a.click();
        })
        .catch(() => window.open(url, '_blank'));
    } else {
      window.open(url, '_blank');
    }
  };

  // Data constructs
  const funnelData = [
    { stage: 'Sourced', count: metrics?.funnel?.total || 1248, fill: '#6366F1' },
    { stage: 'Screened', count: metrics?.funnel?.screened || 956, fill: '#3B82F6' },
    { stage: 'Shortlisted', count: metrics?.funnel?.shortlisted || 412, fill: '#8B5CF6' },
    { stage: 'Interview', count: metrics?.funnel?.interview || 128, fill: '#F59E0B' },
    { stage: 'Offered', count: metrics?.funnel?.offered || 32, fill: '#10B981' },
    { stage: 'Hired', count: metrics?.funnel?.hired || 15, fill: '#EC4899' },
  ];

  const weeklyData = [
    { week: 'W1', applications: 280, shortlisted: 90, hired: 4 },
    { week: 'W2', applications: 340, shortlisted: 120, hired: 3 },
    { week: 'W3', applications: 310, shortlisted: 105, hired: 5 },
    { week: 'W4', applications: 318, shortlisted: 97, hired: 3 },
  ];

  const skillData = metrics?.skills?.length
    ? metrics.skills.slice(0, 7).map((s, i) => ({ name: s.skill, value: s.count, color: COLORS[i % COLORS.length] }))
    : [
        { name: 'Python', value: 348, color: '#6366F1' },
        { name: 'React', value: 274, color: '#3B82F6' },
        { name: 'Node.js', value: 225, color: '#8B5CF6' },
        { name: 'AWS', value: 187, color: '#F59E0B' },
        { name: 'System Design', value: 149, color: '#10B981' },
        { name: 'FastAPI', value: 126, color: '#EC4899' },
        { name: 'Docker', value: 98, color: '#64748B' },
      ];

  const collegeData = metrics?.colleges?.length
    ? metrics.colleges.slice(0, 6).map((c, i) => ({ name: c.college, count: c.count, color: COLORS[i % COLORS.length] }))
    : [
        { name: 'IIT Delhi', count: 94, color: '#6366F1' },
        { name: 'IIT Bombay', count: 87, color: '#3B82F6' },
        { name: 'BITS Pilani', count: 76, color: '#8B5CF6' },
        { name: 'NIT Warangal', count: 68, color: '#F59E0B' },
        { name: 'IIT Madras', count: 62, color: '#10B981' },
        { name: 'Others', count: 141, color: '#64748B' },
      ];

  const radarData = [
    { metric: 'Technical Skills', score: 82 },
    { metric: 'Experience', score: 74 },
    { metric: 'Education', score: 68 },
    { metric: 'Soft Skills', score: 79 },
    { metric: 'Project Quality', score: 71 },
    { metric: 'Certifications', score: 55 },
  ];

  const processingData = metrics?.processing_status
    ? [
        { name: 'Completed', value: metrics.processing_status.completed, color: '#10B981' },
        { name: 'Processing', value: metrics.processing_status.processing, color: '#6366F1' },
        { name: 'Pending', value: metrics.processing_status.pending, color: '#F59E0B' },
        { name: 'Failed', value: metrics.processing_status.failed, color: '#F43F5E' },
      ]
    : [
        { name: 'Completed', value: 892, color: '#10B981' },
        { name: 'Processing', value: 48, color: '#6366F1' },
        { name: 'Pending', value: 276, color: '#F59E0B' },
        { name: 'Failed', value: 32, color: '#F43F5E' },
      ];

  const conversionRate = funnelData[0].count > 0
    ? ((funnelData[5].count / funnelData[0].count) * 100).toFixed(1)
    : '1.2';

  const statCards = [
    {
      label: 'Total Applications',
      value: (metrics?.funnel?.total || 1248).toLocaleString(),
      icon: Users,
      color: 'purple',
      trend: '+12.5%',
      up: true,
    },
    {
      label: 'Conversion Rate',
      value: `${conversionRate}%`,
      icon: Target,
      color: 'emerald',
      trend: '+0.3%',
      up: true,
    },
    {
      label: 'Active Campaigns',
      value: (metrics?.campaigns?.length || 28).toString(),
      icon: Briefcase,
      color: 'sky',
      trend: '+7.2%',
      up: true,
    },
    {
      label: 'Avg Time-to-Hire',
      value: '18 days',
      icon: Clock,
      color: 'amber',
      trend: '-2 days',
      up: true,
    },
  ];

  const colorMap: Record<string, string> = {
    purple: 'bg-purple-50 dark:bg-purple-500/10 border-purple-200 dark:border-purple-500/20 text-purple-650 dark:text-purple-400',
    emerald: 'bg-emerald-50 dark:bg-emerald-500/10 border-emerald-200 dark:border-emerald-500/20 text-emerald-650 dark:text-emerald-400',
    sky: 'bg-sky-50 dark:bg-sky-500/10 border-sky-200 dark:border-sky-500/20 text-sky-650 dark:text-sky-400',
    amber: 'bg-amber-50 dark:bg-amber-500/10 border-amber-200 dark:border-amber-500/20 text-amber-650 dark:text-amber-400',
  };

  return (
    <div className="space-y-6 pb-12">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-slate-100">Analytics & Reports</h1>
          <p className="text-xs text-slate-550 dark:text-slate-400 mt-0.5">Deep intelligence on your hiring pipeline, skills, and outcomes</p>
        </div>
        <div className="flex items-center gap-3">
          <select
            value={timeRange}
            onChange={(e) => setTimeRange(e.target.value)}
            className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-xs font-semibold text-slate-700 dark:text-slate-300 rounded-xl px-3.5 py-2 focus:outline-none"
          >
            <option>This Month</option>
            <option>Last Quarter</option>
            <option>This Year</option>
            <option>All Time</option>
          </select>
          <button
            onClick={() => window.location.reload()}
            className="p-2 text-slate-500 hover:text-slate-950 bg-slate-100 hover:bg-slate-200 rounded-xl border border-slate-200 dark:text-slate-400 dark:hover:text-slate-100 dark:bg-slate-900 dark:hover:bg-slate-800 dark:border-slate-800 transition-colors"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Stat Cards Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {statCards.map((card, idx) => {
          const Icon = card.icon;
          return (
            <div key={idx} className="glass-card p-5 rounded-2xl border border-slate-200 dark:border-slate-800 relative overflow-hidden">
              <div className="flex items-center justify-between">
                <div className={`w-10 h-10 rounded-xl border flex items-center justify-center ${colorMap[card.color]}`}>
                  <Icon className="w-5 h-5" />
                </div>
                <span className={`text-[11px] font-semibold flex items-center gap-1 ${card.up ? 'text-emerald-600 dark:text-emerald-400' : 'text-rose-600 dark:text-rose-400'}`}>
                  {card.up ? <TrendingUp className="w-3 h-3" /> : <TrendingDown className="w-3 h-3" />}
                  {card.trend}
                </span>
              </div>

              <p className="text-xs text-slate-500 dark:text-slate-400 font-medium mt-4">{card.label}</p>
              <p className="text-3xl font-extrabold text-slate-900 dark:text-white mt-1">{card.value}</p>
            </div>
          );
        })}
      </div>

      {/* Main Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Hiring Funnel Bar Chart */}
        <div className="lg:col-span-2 glass-card p-6 rounded-3xl border border-slate-200 dark:border-slate-800">
          <div className="flex items-center justify-between mb-5">
            <div>
              <h2 className="text-base font-bold text-slate-900 dark:text-slate-100">Hiring Funnel</h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">Stage-by-stage conversion breakdown</p>
            </div>
            <BarChart3 className="w-5 h-5 text-indigo-500 dark:text-indigo-400 opacity-70" />
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={funnelData} margin={{ top: 5, right: 5, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke={document.documentElement.classList.contains('dark') ? 'rgba(255,255,255,0.05)' : 'rgba(0,0,0,0.05)'} />
                <XAxis dataKey="stage" stroke="#64748B" fontSize={11} tickLine={false} />
                <YAxis stroke="#64748B" fontSize={11} tickLine={false} />
                <Tooltip content={<CustomTooltip />} />
                <Bar dataKey="count" radius={[6, 6, 0, 0]} name="Candidates">
                  {funnelData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={entry.fill} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          {/* Stage progression pills */}
          <div className="grid grid-cols-6 gap-2 pt-4 mt-4 border-t border-slate-200 dark:border-slate-800/80 text-center">
            {funnelData.map((item, idx) => {
              const pct = idx > 0 ? ((item.count / funnelData[0].count) * 100).toFixed(0) : '100';
              return (
                <div key={idx} className="bg-slate-100 dark:bg-slate-900/60 p-2 rounded-xl">
                  <p className="text-[9px] text-slate-500 dark:text-slate-400 font-medium">{item.stage}</p>
                  <p className="text-xs font-bold text-slate-900 dark:text-slate-100 mt-0.5">{item.count.toLocaleString()}</p>
                  <p className="text-[9px] font-semibold" style={{ color: item.fill }}>{pct}%</p>
                </div>
              );
            })}
          </div>
        </div>

        {/* Processing Status Donut */}
        <div className="glass-card p-6 rounded-3xl border border-slate-200 dark:border-slate-800 flex flex-col">
          <h2 className="text-base font-bold text-slate-900 dark:text-slate-100 mb-1">Resume Processing</h2>
          <p className="text-xs text-slate-500 dark:text-slate-400 mb-4">Current AI pipeline status</p>
          <div className="flex-1 flex flex-col items-center justify-center">
            <div className="w-48 h-48 relative">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={processingData}
                    innerRadius={55}
                    outerRadius={80}
                    paddingAngle={3}
                    dataKey="value"
                  >
                    {processingData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip content={<CustomTooltip />} />
                </PieChart>
              </ResponsiveContainer>
              <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
                <span className="text-lg font-extrabold text-slate-900 dark:text-slate-100">
                  {processingData.reduce((acc, d) => acc + d.value, 0).toLocaleString()}
                </span>
                <span className="text-[10px] text-slate-505 dark:text-slate-400">Total</span>
              </div>
            </div>
            <div className="space-y-2 w-full mt-4">
              {processingData.map((item, idx) => (
                <div key={idx} className="flex items-center justify-between text-xs">
                  <div className="flex items-center gap-2">
                    <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: item.color }} />
                    <span className="text-slate-700 dark:text-slate-300 font-medium">{item.name}</span>
                  </div>
                  <span className="font-bold text-slate-900 dark:text-slate-100">{item.value.toLocaleString()}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Second Row: Weekly Trend & Skill Demand */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Weekly Application Trend */}
        <div className="lg:col-span-2 glass-card p-6 rounded-3xl border border-slate-200 dark:border-slate-800">
          <div className="flex items-center justify-between mb-5">
            <div>
              <h2 className="text-base font-bold text-slate-900 dark:text-slate-100">Weekly Application Trends</h2>
              <p className="text-xs text-slate-550 dark:text-slate-400">Applications, shortlisted, and hired over time</p>
            </div>
          </div>
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={weeklyData} margin={{ top: 5, right: 5, left: -20, bottom: 0 }}>
                <defs>
                  <linearGradient id="appGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#6366F1" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#6366F1" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="shortGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#8B5CF6" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="#8B5CF6" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke={document.documentElement.classList.contains('dark') ? 'rgba(255,255,255,0.05)' : 'rgba(0,0,0,0.05)'} />
                <XAxis dataKey="week" stroke="#64748B" fontSize={11} tickLine={false} />
                <YAxis stroke="#64748B" fontSize={11} tickLine={false} />
                <Tooltip content={<CustomTooltip />} />
                <Legend
                  formatter={(value) => <span className="text-xs text-slate-500 dark:text-slate-400">{value}</span>}
                />
                <Area
                  type="monotone"
                  dataKey="applications"
                  name="Applications"
                  stroke="#6366F1"
                  strokeWidth={2.5}
                  fill="url(#appGradient)"
                />
                <Area
                  type="monotone"
                  dataKey="shortlisted"
                  name="Shortlisted"
                  stroke="#8B5CF6"
                  strokeWidth={2}
                  fill="url(#shortGradient)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Skill Demand Radar */}
        <div className="glass-card p-6 rounded-3xl border border-slate-205 dark:border-slate-800 flex flex-col">
          <h2 className="text-base font-bold text-slate-900 dark:text-slate-100 mb-1">Candidate Quality Radar</h2>
          <p className="text-xs text-slate-550 dark:text-slate-400 mb-4">Average scores across evaluation dimensions</p>
          <div className="flex-1">
            <ResponsiveContainer width="100%" height={220}>
              <RadarChart data={radarData}>
                <PolarGrid stroke={document.documentElement.classList.contains('dark') ? 'rgba(255,255,255,0.08)' : 'rgba(0,0,0,0.08)'} />
                <PolarAngleAxis dataKey="metric" tick={{ fontSize: 10, fill: document.documentElement.classList.contains('dark') ? '#94A3B8' : '#475569' }} />
                <PolarRadiusAxis
                  angle={90}
                  domain={[0, 100]}
                  tick={{ fontSize: 9, fill: document.documentElement.classList.contains('dark') ? '#64748B' : '#475569' }}
                  axisLine={false}
                />
                <Radar
                  name="Avg Score"
                  dataKey="score"
                  stroke="#6366F1"
                  fill="#6366F1"
                  fillOpacity={0.25}
                  strokeWidth={2}
                />
                <Tooltip content={<CustomTooltip />} />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Third Row: Top Skills & College Distribution */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Top Skills in Demand */}
        <div className="glass-card p-6 rounded-3xl border border-slate-205 dark:border-slate-800">
          <h2 className="text-base font-bold text-slate-900 dark:text-slate-100 mb-4">Top Skills in Demand</h2>
          <div className="space-y-3">
            {skillData.map((skill, idx) => {
              const maxVal = skillData[0].value;
              const pct = Math.round((skill.value / maxVal) * 100);
              return (
                <div key={idx} className="space-y-1">
                  <div className="flex items-center justify-between text-xs">
                    <div className="flex items-center gap-2">
                      <span className="w-2 h-2 rounded-full" style={{ backgroundColor: skill.color }} />
                      <span className="text-slate-700 dark:text-slate-300 font-medium">{skill.name}</span>
                    </div>
                    <span className="font-bold text-slate-900 dark:text-slate-100">{skill.value} candidates</span>
                  </div>
                  <div className="h-1.5 w-full bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden">
                    <div
                      className="h-full rounded-full transition-all duration-700"
                      style={{ width: `${pct}%`, backgroundColor: skill.color }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* College Distribution */}
        <div className="glass-card p-6 rounded-3xl border border-slate-205 dark:border-slate-800">
          <h2 className="text-base font-bold text-slate-900 dark:text-slate-100 mb-4">College Distribution</h2>
          <div className="flex items-start gap-6">
            <div className="w-40 h-40 relative shrink-0">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={collegeData}
                    innerRadius={40}
                    outerRadius={65}
                    paddingAngle={3}
                    dataKey="count"
                  >
                    {collegeData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip content={<CustomTooltip />} />
                </PieChart>
              </ResponsiveContainer>
              <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
                <span className="text-sm font-extrabold text-slate-900 dark:text-slate-100">
                  {collegeData.reduce((acc, c) => acc + c.count, 0)}
                </span>
                <span className="text-[9px] text-slate-500 dark:text-slate-400">Total</span>
              </div>
            </div>
            <div className="flex-1 space-y-2">
              {collegeData.map((item, idx) => (
                <div key={idx} className="flex items-center justify-between text-xs">
                  <div className="flex items-center gap-2">
                    <span className="w-2 h-2 rounded-full" style={{ backgroundColor: item.color }} />
                    <span className="text-slate-700 dark:text-slate-300 font-medium truncate max-w-[100px]">{item.name}</span>
                  </div>
                  <span className="font-bold text-slate-900 dark:text-slate-100">{item.count}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>

      {/* Export Section */}
      <div>
        <div className="mb-4">
          <h2 className="text-base font-bold text-slate-900 dark:text-slate-100">Export Reports</h2>
          <p className="text-xs text-slate-550 dark:text-slate-400 mt-0.5">Download campaign intelligence in your preferred format</p>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          {/* CSV */}
          <div className="glass-card glass-card-hover p-6 rounded-3xl border border-slate-200 dark:border-slate-800 space-y-4">
            <div className="w-12 h-12 rounded-2xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-600 dark:text-emerald-400">
              <FileSpreadsheet className="w-6 h-6" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-slate-900 dark:text-slate-100">CSV Export</h3>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">Candidate match scores, skills, and status metrics formatted for spreadsheets.</p>
            </div>
            <button
              onClick={() => handleExport('csv')}
              className="w-full py-2 bg-emerald-600 hover:bg-emerald-500 text-white font-semibold text-xs rounded-xl shadow-lg shadow-emerald-600/20 transition-all flex items-center justify-center gap-2"
            >
              <Download className="w-4 h-4" />
              Download CSV
            </button>
          </div>

          {/* JSON */}
          <div className="glass-card glass-card-hover p-6 rounded-3xl border border-slate-200 dark:border-slate-800 space-y-4">
            <div className="w-12 h-12 rounded-2xl bg-indigo-500/10 border border-indigo-500/20 flex items-center justify-center text-indigo-600 dark:text-indigo-400">
              <FileJson className="w-6 h-6" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-slate-900 dark:text-slate-100">JSON Stream</h3>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">Raw structured candidate JSON schemas for API integrations and programmatic use.</p>
            </div>
            <button
              onClick={() => handleExport('json')}
              className="w-full py-2 bg-indigo-600 hover:bg-indigo-500 text-white font-semibold text-xs rounded-xl shadow-lg shadow-indigo-600/20 transition-all flex items-center justify-center gap-2"
            >
              <Download className="w-4 h-4" />
              Download JSON
            </button>
          </div>

          {/* Excel */}
          <div className="glass-card glass-card-hover p-6 rounded-3xl border border-slate-200 dark:border-slate-800 space-y-4">
            <div className="w-12 h-12 rounded-2xl bg-amber-500/10 border border-amber-500/20 flex items-center justify-center text-amber-600 dark:text-amber-400">
              <FileText className="w-6 h-6" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-slate-900 dark:text-slate-100">Excel Workbook</h3>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">Multi-tab Excel reports for executive hiring reviews and board presentations.</p>
            </div>
            <button
              onClick={() => handleExport('excel')}
              className="w-full py-2 bg-amber-600 hover:bg-amber-500 text-white font-semibold text-xs rounded-xl shadow-lg shadow-amber-600/20 transition-all flex items-center justify-center gap-2"
            >
              <Download className="w-4 h-4" />
              Download Excel
            </button>
          </div>
        </div>
      </div>

      {/* AI Insights Summary */}
      <div className="glass-card p-6 rounded-3xl bg-gradient-to-r from-indigo-50 dark:from-indigo-950/40 via-purple-50/20 dark:via-purple-950/20 to-slate-50 dark:to-slate-900 border border-indigo-200 dark:border-indigo-500/25">
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div className="space-y-2 flex-1">
            <div className="inline-flex items-center gap-2 bg-indigo-500/20 text-indigo-600 dark:text-indigo-300 text-xs font-bold px-3 py-1 rounded-full border border-indigo-200 dark:border-indigo-500/30">
              <Zap className="w-3.5 h-3.5" />
              AI Pipeline Insights
            </div>
            <p className="text-sm text-slate-700 dark:text-slate-202 leading-relaxed font-medium max-w-2xl">
              Your screening accuracy improved by <span className="text-emerald-600 dark:text-emerald-400 font-bold">18%</span> this month.
              The top-performing campaign is <span className="text-indigo-650 dark:text-indigo-400 font-bold">Senior Backend Developer</span> with a{' '}
              <span className="text-amber-650 dark:text-amber-400 font-bold">76% avg match score</span>. Consider revisiting{' '}
              <span className="text-rose-650 dark:text-rose-400 font-bold">25 high-potential candidates</span> that were placed on hold.
            </p>
          </div>
          <div className="w-20 h-20 bg-gradient-to-tr from-indigo-500 to-purple-600 rounded-2xl flex items-center justify-center text-4xl shadow-xl shadow-indigo-500/25 shrink-0">
            🤖
          </div>
        </div>
      </div>
    </div>
  );
};
