import React from 'react';
import { 
  Sparkles, 
  ArrowRight, 
  Calendar, 
  CheckCircle2, 
  Zap, 
  ShieldCheck, 
  Upload, 
  Bot, 
  BarChart3, 
  Users
} from 'lucide-react';

interface LandingPageProps {
  onNavigateLogin: () => void;
  onNavigateRegister: () => void;
  onNavigateDashboard: () => void;
}

export const LandingPage: React.FC<LandingPageProps> = ({
  onNavigateLogin,
  onNavigateRegister,
  onNavigateDashboard,
}) => {
  return (
    <div className="min-h-screen bg-white dark:bg-[#0B0F17] text-slate-900 dark:text-slate-100 selection:bg-indigo-500 selection:text-white">
      {/* Top Marketing Navigation Header */}
      <header className="sticky top-0 z-50 glass-panel border-b border-slate-200 dark:border-slate-800/80 px-8 py-4 flex items-center justify-between">
        {/* Brand Logo */}
        <div className="flex items-center gap-3 cursor-pointer" onClick={onNavigateDashboard}>
          <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-indigo-600 to-purple-500 flex items-center justify-center font-black text-white shadow-lg shadow-indigo-500/30">
            ✨
          </div>
          <span className="text-xl font-bold tracking-tight bg-gradient-to-r from-slate-900 via-slate-700 to-indigo-650 dark:from-white dark:via-slate-200 dark:to-indigo-300 bg-clip-text text-transparent">
            HireSense AI
          </span>
        </div>

        {/* Nav Links */}
        <nav className="hidden md:flex items-center gap-8 text-sm font-medium text-slate-500 dark:text-slate-400">
          <a href="#features" className="hover:text-slate-950 dark:hover:text-white transition-colors">Product</a>
          <a href="#features" className="hover:text-slate-950 dark:hover:text-white transition-colors">Features</a>
          <a href="#how-it-works" className="hover:text-slate-950 dark:hover:text-white transition-colors">How It Works</a>
          <a href="#pricing" className="hover:text-slate-950 dark:hover:text-white transition-colors">Pricing</a>
          <a href="#resources" className="hover:text-slate-950 dark:hover:text-white transition-colors">Resources</a>
          <a href="#company" className="hover:text-slate-950 dark:hover:text-white transition-colors">Company</a>
        </nav>

        {/* Auth CTAs */}
        <div className="flex items-center gap-4">
          <button
            onClick={onNavigateLogin}
            className="text-sm font-semibold text-slate-655 hover:text-slate-950 dark:text-slate-300 dark:hover:text-white px-4 py-2 rounded-xl transition-colors"
          >
            Log in
          </button>
          <button
            onClick={onNavigateRegister}
            className="text-sm font-semibold bg-indigo-600 hover:bg-indigo-500 text-white px-5 py-2.5 rounded-xl shadow-lg shadow-indigo-600/30 transition-all hover:scale-105"
          >
            Get Started
          </button>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative pt-20 pb-16 px-6 max-w-7xl mx-auto text-center overflow-hidden">
        {/* Glowing Background Orbs */}
        <div className="absolute top-1/4 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[350px] bg-gradient-to-tr from-indigo-600/20 to-purple-600/20 blur-[120px] rounded-full pointer-events-none"></div>

        {/* Pill Tag */}
        <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-indigo-500/10 border border-indigo-500/30 text-indigo-600 dark:text-indigo-300 text-xs font-semibold mb-8 animate-pulse">
          <Sparkles className="w-3.5 h-3.5 text-indigo-500 dark:text-indigo-400" />
          AI-Powered Hiring Intelligence
        </div>

        {/* Main Headline */}
        <h1 className="text-5xl md:text-7xl font-extrabold tracking-tight text-slate-900 dark:text-white max-w-4xl mx-auto leading-tight mb-6">
          Smarter Hiring. <br />
          <span className="bg-gradient-to-r from-indigo-600 via-purple-600 to-indigo-805 dark:from-indigo-400 dark:via-purple-400 dark:to-purple-600 bg-clip-text text-transparent">
            Better Teams. Built on AI.
          </span>
        </h1>

        {/* Subtitle */}
        <p className="text-lg md:text-xl text-slate-600 dark:text-slate-400 max-w-2xl mx-auto mb-10 leading-relaxed">
          HireSense AI helps recruiters source, screen and rank the best talent faster with AI-driven insights and explainable results.
        </p>

        {/* Hero CTAs */}
        <div className="flex flex-col sm:flex-row items-center justify-center gap-4 mb-12">
          <button
            onClick={onNavigateRegister}
            className="w-full sm:w-auto flex items-center justify-center gap-2 bg-indigo-600 hover:bg-indigo-500 text-white font-semibold px-7 py-3.5 rounded-xl shadow-xl shadow-indigo-600/30 text-base transition-all hover:scale-105"
          >
            Get Started for Free
            <ArrowRight className="w-5 h-5" />
          </button>
          <button
            onClick={onNavigateLogin}
            className="w-full sm:w-auto flex items-center justify-center gap-2 bg-slate-100 hover:bg-slate-205 text-slate-700 dark:bg-slate-900 dark:hover:bg-slate-800 dark:text-slate-200 border border-slate-200 dark:border-slate-808 font-semibold px-7 py-3.5 rounded-xl text-base transition-all"
          >
            Book a Demo
            <Calendar className="w-5 h-5 text-slate-500 dark:text-slate-400" />
          </button>
        </div>

        {/* Value Proposition Badges */}
        <div className="flex flex-wrap items-center justify-center gap-8 text-xs font-medium text-slate-550 dark:text-slate-400 mb-16">
          <div className="flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
            No credit card required
          </div>
          <div className="flex items-center gap-2">
            <Zap className="w-4 h-4 text-amber-550 dark:text-amber-400" />
            Setup in 2 minutes
          </div>
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-indigo-550 dark:text-indigo-400" />
            Cancel anytime
          </div>
        </div>

        {/* Product Dashboard 3D Preview Graphic */}
        <div className="relative max-w-6xl mx-auto rounded-3xl p-3 bg-gradient-to-b from-indigo-500/30 via-slate-200/40 dark:via-slate-800/40 to-slate-100 dark:to-slate-900/80 border border-indigo-500/30 shadow-2xl shadow-indigo-500/10 overflow-hidden transform hover:scale-[1.01] transition-transform duration-500">
          <div className="bg-white dark:bg-[#0B0F17] rounded-2xl overflow-hidden p-6 border border-slate-200 dark:border-slate-800 text-left">
            <div className="flex items-center justify-between pb-4 border-b border-slate-250 dark:border-slate-800 mb-6">
              <div className="flex items-center gap-3">
                <div className="w-3 h-3 rounded-full bg-rose-500"></div>
                <div className="w-3 h-3 rounded-full bg-amber-500"></div>
                <div className="w-3 h-3 rounded-full bg-emerald-500"></div>
                <span className="text-xs font-semibold text-slate-550 dark:text-slate-400 ml-4">HireSense AI — Dashboard</span>
              </div>
              <button 
                onClick={onNavigateDashboard}
                className="text-xs font-semibold text-indigo-650 dark:text-indigo-400 hover:text-indigo-500 dark:hover:text-indigo-300 bg-indigo-500/10 px-3 py-1 rounded-lg border border-indigo-500/20"
              >
                Launch Demo App ➔
              </button>
            </div>

            {/* Dashboard Mockup Summary Grid */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
              <div className="glass-card p-4 rounded-xl border border-slate-200 dark:border-slate-800">
                <p className="text-xs text-slate-550 dark:text-slate-404 font-medium">Total Candidates</p>
                <p className="text-2xl font-bold text-slate-900 dark:text-white mt-1">1,248</p>
                <p className="text-[11px] text-emerald-600 dark:text-emerald-400 mt-1">↑ 12.5% vs last month</p>
              </div>
              <div className="glass-card p-4 rounded-xl border border-slate-200 dark:border-slate-800">
                <p className="text-xs text-slate-550 dark:text-slate-404 font-medium">Active Jobs</p>
                <p className="text-2xl font-bold text-slate-900 dark:text-white mt-1">28</p>
                <p className="text-[11px] text-indigo-650 dark:text-indigo-400 mt-1">↑ 7.2% vs last month</p>
              </div>
              <div className="glass-card p-4 rounded-xl border border-slate-200 dark:border-slate-800">
                <p className="text-xs text-slate-550 dark:text-slate-440 font-medium">Avg Match Score</p>
                <p className="text-2xl font-bold text-slate-900 dark:text-white mt-1">76%</p>
                <p className="text-[11px] text-emerald-600 dark:text-emerald-400 mt-1">↑ 8.4% vs last month</p>
              </div>
              <div className="glass-card p-4 rounded-xl border border-slate-200 dark:border-slate-800">
                <p className="text-xs text-slate-550 dark:text-slate-440 font-medium">Hires Made</p>
                <p className="text-2xl font-bold text-slate-900 dark:text-white mt-1">15</p>
                <p className="text-[11px] text-amber-600 dark:text-amber-400 mt-1">↑ 25% vs last month</p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Why HireSense AI - 6 Feature Grid */}
      <section id="features" className="py-20 px-6 max-w-7xl mx-auto border-t border-slate-200 dark:border-slate-800/80">
        <div className="text-center mb-16">
          <span className="text-xs font-bold text-indigo-650 dark:text-indigo-400 tracking-wider uppercase bg-indigo-500/10 border border-indigo-550 dark:border-indigo-500/20 px-3.5 py-1.5 rounded-full">
            ✨ WHY HIRE SENSE AI?
          </span>
          <h2 className="text-3xl md:text-5xl font-extrabold text-slate-900 dark:text-white mt-4 tracking-tight">
            Everything you need to hire the best
          </h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          {/* Card 1 */}
          <div className="glass-card glass-card-hover p-8 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4">
            <div className="w-12 h-12 rounded-xl bg-indigo-600/20 border border-indigo-500/30 flex items-center justify-center text-indigo-500 dark:text-indigo-400">
              <Upload className="w-6 h-6" />
            </div>
            <h3 className="text-xl font-bold text-slate-900 dark:text-white">Bulk Resume Upload</h3>
            <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
              Upload resumes in bulk and let AI extract and structure candidate skills, experience, and qualification metrics automatically.
            </p>
          </div>

          {/* Card 2 */}
          <div className="glass-card glass-card-hover p-8 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4">
            <div className="w-12 h-12 rounded-xl bg-purple-600/20 border border-purple-500/30 flex items-center justify-center text-purple-650 dark:text-purple-400">
              <Bot className="w-6 h-6" />
            </div>
            <h3 className="text-xl font-bold text-slate-900 dark:text-white">AI-Powered Screening</h3>
            <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
              Smart matching and hybrid ranking using high-dimensional vector embeddings, custom weightage, and skill overlap formulas.
            </p>
          </div>

          {/* Card 3 */}
          <div className="glass-card glass-card-hover p-8 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4">
            <div className="w-12 h-12 rounded-xl bg-emerald-600/20 border border-emerald-500/30 flex items-center justify-center text-emerald-650 dark:text-emerald-400">
              <BarChart3 className="w-6 h-6" />
            </div>
            <h3 className="text-xl font-bold text-slate-900 dark:text-white">Advanced Analytics</h3>
            <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
              Gain actionable insights with hiring funnel visualizations, skill heatmaps, college distributions, and streaming export options.
            </p>
          </div>

          {/* Card 4 */}
          <div className="glass-card glass-card-hover p-8 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4">
            <div className="w-12 h-12 rounded-xl bg-amber-600/20 border border-amber-500/30 flex items-center justify-center text-amber-650 dark:text-amber-400">
              <Sparkles className="w-6 h-6" />
            </div>
            <h3 className="text-xl font-bold text-slate-900 dark:text-white">AI Interview Copilot</h3>
            <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
              Generate role-specific interview questions, detect skill gaps, and produce tailored candidate preparation scorecards.
            </p>
          </div>

          {/* Card 5 */}
          <div className="glass-card glass-card-hover p-8 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4">
            <div className="w-12 h-12 rounded-xl bg-sky-600/20 border border-sky-500/30 flex items-center justify-center text-sky-655 dark:text-sky-400">
              <Users className="w-6 h-6" />
            </div>
            <h3 className="text-xl font-bold text-slate-900 dark:text-white">Candidate Comparison</h3>
            <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
              Compare applicants side-by-side with explainable AI scorecards, strengths, weaknesses, and clear recommendation summaries.
            </p>
          </div>

          {/* Card 6 */}
          <div className="glass-card glass-card-hover p-8 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4">
            <div className="w-12 h-12 rounded-xl bg-rose-600/20 border border-rose-500/30 flex items-center justify-center text-rose-650 dark:text-rose-400">
              <ShieldCheck className="w-6 h-6" />
            </div>
            <h3 className="text-xl font-bold text-slate-900 dark:text-white">Secure & Reliable</h3>
            <p className="text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
              Enterprise-grade JWT security, asynchronous processing workers, rate limiters, and complete privacy compliance.
            </p>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-200 dark:border-slate-800/80 py-8 px-6 text-center text-xs text-slate-500 dark:text-slate-500">
        <p>© 2026 HireSense AI. All rights reserved. Built for recruitment intelligence.</p>
      </footer>
    </div>
  );
};
