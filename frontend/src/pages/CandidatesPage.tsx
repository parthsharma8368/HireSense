import React, { useEffect, useState } from 'react';
import {
  Brain,
  LayoutGrid,
  List,
  Upload,
} from 'lucide-react';
import { apiClient, type Candidate, type JobCampaign } from '../api/client';
import { CandidateWorkspace } from '../components/candidates/CandidateWorkspace';
import { ATSWorkflowBoard } from '../components/candidates/ATSWorkflowBoard';
import { UploadResumeModal } from '../components/candidates/UploadResumeModal';

export const CandidatesPage: React.FC = () => {
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [jobs, setJobs] = useState<JobCampaign[]>([]);
  const [selectedCampaignId, setSelectedCampaignId] = useState<number | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [loading, setLoading] = useState<boolean>(true);
  const [viewMode, setViewMode] = useState<'board' | 'table'>('board');
  const [showUploadModal, setShowUploadModal] = useState<boolean>(false);

  // Selected Candidate for Workspace Modal
  const [workspaceCandidate, setWorkspaceCandidate] = useState<Candidate | null>(null);

  const fetchJobs = async () => {
    try {
      const res = await apiClient.get<JobCampaign[]>('/jobs/');
      setJobs(res.data);
      if (selectedCampaignId === null && res.data.length > 0) {
        setSelectedCampaignId(res.data[0].id);
      }
    } catch (err) {
      console.error('Failed to load jobs:', err);
    }
  };

  const fetchCandidates = async () => {
    setLoading(true);
    setCandidates([]); // Clear stale candidates before fetch
    try {
      let url = '/candidates/';
      if (selectedCampaignId && selectedCampaignId > 0) {
        url = `/candidates/?campaign_id=${selectedCampaignId}`;
      }
      const res = await apiClient.get<Candidate[]>(url);
      setCandidates(res.data);
    } catch (err) {
      console.error('Failed to load candidates:', err);
      setCandidates([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchJobs(); }, []);
  useEffect(() => { fetchCandidates(); }, [selectedCampaignId]);


  // Execute Natural Language Semantic Vector Search
  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!searchQuery.trim() || !selectedCampaignId) return;
    setLoading(true);
    try {
      const res = await apiClient.get<Candidate[]>(
        `/candidates/search?campaign_id=${selectedCampaignId}&query=${encodeURIComponent(searchQuery)}`
      );
      setCandidates(res.data);
    } catch (err) {
      console.error('Search failed:', err);
    } finally {
      setLoading(false);
    }
  };

  // Update Candidate Status & ATS Stage
  const handleStatusUpdate = async (candidateId: number, status: string, stage?: string) => {
    try {
      const payload: any = { status };
      if (stage) payload.ats_stage = stage;
      await apiClient.put(`/candidates/${candidateId}/status`, payload);
      setCandidates(prev => prev.map(c => (c.id === candidateId ? { ...c, status, ats_stage: stage || c.ats_stage } : c)));
      if (workspaceCandidate?.id === candidateId) {
        setWorkspaceCandidate(prev => (prev ? { ...prev, status, ats_stage: stage || prev.ats_stage } : null));
      }
    } catch (err) {
      console.error('Failed to update candidate status:', err);
    }
  };

  const handleDeleteCandidate = (candidateId: number) => {
    setCandidates(prev => prev.filter(c => c.id !== candidateId));
    if (workspaceCandidate?.id === candidateId) setWorkspaceCandidate(null);
  };

  const getRoleFitTier = (score: number) => {
    if (score >= 95) return { label: 'Exceptional Fit', color: 'text-emerald-600 dark:text-emerald-400 bg-emerald-500/10 border-emerald-500/20 dark:border-emerald-500/30' };
    if (score >= 85) return { label: 'Strong Fit', color: 'text-indigo-650 dark:text-indigo-400 bg-indigo-500/10 border-indigo-500/20 dark:border-indigo-500/30' };
    if (score >= 70) return { label: 'Good Fit', color: 'text-sky-600 dark:text-sky-400 bg-sky-500/10 border-sky-500/20 dark:border-sky-500/30' };
    if (score >= 55) return { label: 'Partial Fit', color: 'text-amber-600 dark:text-amber-405 bg-amber-500/10 border-amber-500/20 dark:border-amber-500/30' };
    return { label: 'Low Fit', color: 'text-rose-600 dark:text-rose-400 bg-rose-500/10 border-rose-500/20 dark:border-rose-500/30' };
  };

  const currentJob = jobs.find(j => j.id === selectedCampaignId);

  return (
    <div className="space-y-6 pb-12 relative overflow-x-hidden min-w-0 w-full">
      {/* Header & Main Controls */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-slate-100">Enterprise Candidate Evaluation</h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">Normalized Evidence-Based Role Fit Engine with Candidate Workspace</p>
        </div>

        <div className="flex items-center gap-3">
          {/* Main Upload Resumes Button in Header */}
          <button
            onClick={() => setShowUploadModal(true)}
            className="flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 text-white px-4 py-2.5 rounded-xl text-xs font-bold shadow-lg shadow-indigo-600/30 transition-all"
          >
            <Upload className="w-4 h-4" />
            Upload Resumes (Max 20)
          </button>

          {/* View Toggle Mode */}
          <div className="flex items-center gap-1 bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-1 rounded-xl text-xs">
            <button
              onClick={() => setViewMode('board')}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg font-semibold transition-all ${
                viewMode === 'board' ? 'bg-indigo-600 text-white shadow-md' : 'text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-205'
              }`}
            >
              <LayoutGrid className="w-3.5 h-3.5" /> Board
            </button>
            <button
              onClick={() => setViewMode('table')}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg font-semibold transition-all ${
                viewMode === 'table' ? 'bg-indigo-600 text-white shadow-md' : 'text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-205'
              }`}
            >
              <List className="w-3.5 h-3.5" /> Table
            </button>
          </div>
        </div>
      </div>

      {/* CANDIDATES BAR: Campaign Selector, Upload Button & Search Bar */}
      <div className="glass-card p-4 rounded-3xl flex flex-col md:flex-row md:items-center justify-between gap-4 border border-slate-200 dark:border-slate-800/80">
        <div className="flex flex-col sm:flex-row sm:items-center gap-3 flex-wrap w-full md:w-auto">
          <select
            value={selectedCampaignId ?? 0}
            onChange={(e) => setSelectedCampaignId(Number(e.target.value))}
            className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-800 dark:text-slate-100 text-xs font-bold px-4 py-2.5 rounded-xl focus:outline-none cursor-pointer w-full sm:w-auto"
          >
            <option value={0}>🌟 All Campaigns (All 2,500 Candidates)</option>
            {jobs.map((j) => (
              <option key={j.id} value={j.id}>
                {j.title} ({j.department || 'Engineering'})
              </option>
            ))}
          </select>


          {/* Dedicated Upload Button inside the Candidates Bar */}
          <button
            onClick={() => setShowUploadModal(true)}
            className="flex items-center justify-center gap-2 bg-indigo-600 hover:bg-indigo-500 text-white px-3.5 py-2.5 rounded-xl text-xs font-bold shadow-lg shadow-indigo-600/30 transition-all shrink-0 w-full sm:w-auto"
          >
            <Upload className="w-4 h-4 text-indigo-250" />
            Upload Resumes (Max 20)
          </button>

          {currentJob && (
            <span className="text-xs text-slate-500 dark:text-slate-400 hidden xl:inline">
              Min Exp: <strong className="text-slate-705 dark:text-slate-200">{currentJob.experience_years} yrs</strong> • Required Skills: <strong className="text-slate-705 dark:text-slate-200">{currentJob.required_skills?.join(', ')}</strong>
            </span>
          )}
        </div>

        {/* Natural Language Semantic Vector Search Bar */}
        <form onSubmit={handleSearch} className="flex items-center gap-2 w-full md:w-auto">
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="AI Semantic Search (e.g. 'FastAPI and Docker')..."
            className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 focus:border-indigo-500/60 rounded-xl px-3.5 py-2 text-xs text-slate-850 dark:text-slate-100 placeholder-slate-400 dark:placeholder-slate-500 focus:outline-none w-full md:w-64 grow"
          />
          <button
            type="submit"
            className="bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold px-3.5 py-2.5 rounded-xl transition-all shrink-0"
          >
            Search
          </button>
        </form>
      </div>

      {/* MAIN VIEW: ATS KANBAN BOARD OR DATA TABLE */}
      {viewMode === 'board' ? (
        <ATSWorkflowBoard
          candidates={candidates}
          jobs={jobs}
          onOpenCandidateWorkspace={(c) => setWorkspaceCandidate(c)}
          onMoveCandidateStage={(id, newStage) => handleStatusUpdate(id, newStage === 'Shortlisted' ? 'Shortlisted' : newStage === 'Rejected' ? 'Rejected' : 'Processing', newStage)}
        />
      ) : (
        <div className="glass-card rounded-3xl overflow-hidden border border-slate-200 dark:border-slate-800/80">
          {loading ? (
            <div className="p-12 text-center space-y-3">
              <div className="w-10 h-10 border-2 border-indigo-600 border-t-transparent rounded-full animate-spin mx-auto" />
              <p className="text-slate-500 text-sm">Loading candidates...</p>
            </div>
          ) : candidates.length === 0 ? (
            <div className="p-12 text-center space-y-3">
              <Brain className="w-12 h-12 text-slate-400 dark:text-slate-700 mx-auto" />
              <p className="text-slate-500 dark:text-slate-400 text-sm font-semibold">No candidate resumes ingested yet</p>
              <button
                onClick={() => setShowUploadModal(true)}
                className="inline-flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold px-4 py-2 rounded-xl shadow-lg transition-all"
              >
                <Upload className="w-3.5 h-3.5" /> Upload Candidate Resumes (Max 20)
              </button>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs text-slate-700 dark:text-slate-300">
                <thead className="bg-slate-50 dark:bg-slate-900/80 text-slate-500 dark:text-slate-400 font-semibold border-b border-slate-200 dark:border-slate-800 uppercase text-[10px]">
                  <tr>
                    <th className="py-3.5 px-4">Candidate & Rank</th>
                    <th className="py-3.5 px-4">ATS Stage</th>
                    <th className="py-3.5 px-4">Role Fit Score</th>
                    <th className="py-3.5 px-4">Skills & Evidence</th>
                    <th className="py-3.5 px-4 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200 dark:divide-slate-800/60">
                  {candidates.map((cand) => {
                    const score = Math.round(cand.score || 84);
                    const tier = getRoleFitTier(score);
                    return (
                      <tr
                        key={cand.id}
                        onClick={() => setWorkspaceCandidate(cand)}
                        className="hover:bg-slate-100 dark:hover:bg-slate-800/40 transition-colors cursor-pointer"
                      >
                        <td className="py-4 px-4 font-semibold text-slate-900 dark:text-slate-100">
                          <div className="flex items-center gap-3">
                            <div className="w-8 h-8 rounded-xl bg-slate-200 dark:bg-slate-800 flex items-center justify-center font-bold text-indigo-600 dark:text-indigo-400">
                              {cand.full_name?.charAt(0) || 'C'}
                            </div>
                            <div>
                              <div className="font-bold text-slate-850 dark:text-slate-100">{cand.full_name}</div>
                              <div className="text-[11px] text-slate-500 dark:text-slate-400">{cand.email} • {cand.experience_years} yrs exp</div>
                            </div>
                          </div>
                        </td>

                        <td className="py-4 px-4">
                          <span className="text-[11px] font-semibold bg-slate-100 dark:bg-slate-900 text-slate-700 dark:text-slate-300 px-2.5 py-1 rounded-lg border border-slate-200 dark:border-slate-800">
                            {cand.ats_stage || 'Applied'}
                          </span>
                        </td>

                        <td className="py-4 px-4">
                          <span className={`text-xs font-bold px-2.5 py-1 rounded-lg border ${tier.color}`}>
                            {score}% • {tier.label}
                          </span>
                        </td>

                        <td className="py-4 px-4">
                          <div className="flex flex-wrap gap-1 max-w-xs">
                            {cand.skills?.slice(0, 4).map((sk, idx) => (
                              <span key={idx} className="text-[10px] bg-slate-100 dark:bg-slate-900 text-slate-600 dark:text-slate-400 px-1.5 py-0.5 rounded border border-slate-200 dark:border-slate-800">
                                {sk}
                              </span>
                            ))}
                          </div>
                        </td>

                        <td className="py-4 px-4 text-right">
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              setWorkspaceCandidate(cand);
                            }}
                            className="text-xs font-bold text-indigo-600 dark:text-indigo-400 hover:text-indigo-500"
                          >
                            Open Workspace ➔
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* FULL CANDIDATE EVALUATION WORKSPACE MODAL */}
      {workspaceCandidate && (
        <CandidateWorkspace
          candidate={workspaceCandidate}
          job={currentJob}
          onClose={() => setWorkspaceCandidate(null)}
          onStatusUpdate={handleStatusUpdate}
          onDelete={handleDeleteCandidate}
        />
      )}

      {/* UPLOAD CANDIDATE RESUME MODAL */}
      {showUploadModal && (
        <UploadResumeModal
          isOpen={showUploadModal}
          onClose={() => setShowUploadModal(false)}
          jobs={jobs}
          defaultCampaignId={selectedCampaignId}
          onSuccess={() => fetchCandidates()}
        />
      )}
    </div>
  );
};
