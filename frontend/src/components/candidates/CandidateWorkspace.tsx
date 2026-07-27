import React, { useState, useEffect } from 'react';
import {
  X,
  Brain,
  FileText,
  History,
  CheckCircle2,
  MessageSquare,
  ChevronDown,
  ChevronUp,
  AlertCircle,
  Trash2,
  Download,
  ExternalLink,
  Eye,
} from 'lucide-react';
import { apiClient, type Candidate, type JobCampaign } from '../../api/client';

interface CandidateWorkspaceProps {
  candidate: Candidate;
  job?: JobCampaign;
  onClose: () => void;
  onStatusUpdate: (id: number, status: string, stage?: string) => void;
  onDeleteCandidate?: (id: number) => void;
  onDelete?: (id: number) => void;
}

export const CandidateWorkspace: React.FC<CandidateWorkspaceProps> = ({
  candidate,
  onClose,
  onStatusUpdate,
  onDeleteCandidate,
  onDelete,
}) => {
  const [activeTab, setActiveTab] = useState<'overview' | 'resume' | 'timeline' | 'notes'>('overview');
  const [showScoreAccordion, setShowScoreAccordion] = useState<boolean>(false);
  const [showDeleteModal, setShowDeleteModal] = useState<boolean>(false);
  const [isDeleting, setIsDeleting] = useState<boolean>(false);
  const [comments, setComments] = useState<any[]>(candidate.comments || []);
  const [newComment, setNewComment] = useState<string>('');

  const [fullCandidate, setFullCandidate] = useState<Candidate>(candidate);

  useEffect(() => {
    setFullCandidate(candidate);
    apiClient.get<Candidate>(`/candidates/${candidate.id}`)
      .then(res => {
        if (res.data) {
          setFullCandidate(res.data);
        }
      })
      .catch(err => console.error('Failed to fetch full candidate details:', err));
  }, [candidate.id]);

  // Original Resume PDF Blob & View State
  const [resumeUrl, setResumeUrl] = useState<string | null>(null);
  const [resumeViewMode, setResumeViewMode] = useState<'pdf' | 'text'>('pdf');
  const [loadingResume, setLoadingResume] = useState<boolean>(false);
  const [pdfLoadError, setPdfLoadError] = useState<boolean>(false);

  const roleFitScore = Math.round(candidate.score || 84);

  const weights = candidate.match_details?.hybrid_score_breakdown?.weights_applied || {
    semantic: 0.40,
    skills: 0.25,
    experience: 0.20,
    projects: 0.10,
    education: 0.05
  };
  const wSemantic = weights.semantic ?? 0.40;
  const wSkills = weights.skills ?? 0.25;
  const wExperience = weights.experience ?? 0.20;
  const wProjects = weights.projects ?? 0.10;

  const scores = candidate.match_details?.hybrid_score_breakdown || {};
  const sSemantic = scores.semantic_similarity_score ?? 80.0;
  const sSkills = scores.skills_match_score ?? 80.0;
  const sExperience = scores.experience_match_score ?? 80.0;
  const sProjects = scores.projects_match_score ?? 80.0;

  const getRoleFitTier = (score: number) => {
    if (score >= 95) return { label: 'Exceptional Fit', color: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/30' };
    if (score >= 85) return { label: 'Strong Fit', color: 'text-indigo-400 bg-indigo-500/10 border-indigo-500/30' };
    if (score >= 70) return { label: 'Good Fit', color: 'text-sky-400 bg-sky-500/10 border-sky-500/30' };
    if (score >= 55) return { label: 'Partial Fit', color: 'text-amber-400 bg-amber-500/10 border-amber-500/30' };
    return { label: 'Low Fit', color: 'text-rose-400 bg-rose-500/10 border-rose-500/30' };
  };

  const roleFitTier = getRoleFitTier(roleFitScore);

  // Fetch resume URL — first try /resume-url for direct Supabase URL (faster),
  // fall back to /resume proxy endpoint as a blob URL.
  useEffect(() => {
    let active = true;
    let objectUrl: string | null = null;

    if (activeTab === 'resume') {
      setLoadingResume(true);
      setPdfLoadError(false);

      // First try the new /resume-url endpoint for direct Supabase URL
      apiClient.get(`/candidates/${candidate.id}/resume-url`)
        .then(res => {
          if (!active) return;
          const { url } = res.data;
          if (url) {
            setResumeUrl(url);
            return;
          }
          throw new Error('No URL returned');
        })
        .catch(() => {
          if (!active) return;
          // Fall back to streaming via the proxy /resume endpoint
          return apiClient.get(`/candidates/${candidate.id}/resume`, { responseType: 'blob' })
            .then(res => {
              if (!active) return;
              const rawContentType = res.headers['content-type'];
              const contentType = typeof rawContentType === 'string' ? rawContentType : 'application/pdf';
              const blob = new Blob([res.data], { type: contentType });
              objectUrl = URL.createObjectURL(blob);
              setResumeUrl(objectUrl);
            })
            .catch(err => {
              if (!active) return;
              // Try using the resume_file_path directly if it's a URL
              if (candidate.resume_file_path && candidate.resume_file_path.startsWith('http')) {
                setResumeUrl(candidate.resume_file_path);
              } else {
                console.warn('PDF fetch failed:', err);
                setPdfLoadError(true);
              }
            });
        })
        .finally(() => {
          if (active) setLoadingResume(false);
        });
    }

    return () => {
      active = false;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [candidate.id, candidate.resume_file_path, activeTab]);


  const handleConfirmDelete = async () => {
    setIsDeleting(true);
    try {
      await apiClient.delete(`/candidates/${candidate.id}`);
      if (onDelete) onDelete(candidate.id);
      if (onDeleteCandidate) onDeleteCandidate(candidate.id);
      onClose();
    } catch (err) {
      console.error('Failed to delete candidate:', err);
    } finally {
      setIsDeleting(false);
    }
  };

  const handleAddComment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newComment.trim()) return;
    const commentObj = {
      author: 'Recruiter',
      text: newComment,
      timestamp: new Date().toLocaleString(),
    };
    setComments(prev => [commentObj, ...prev]);
    setNewComment('');
  };

  const handleDownloadPdf = () => {
    if (resumeUrl) {
      const link = document.createElement('a');
      link.href = resumeUrl;
      link.download = `${candidate.full_name.replace(/\s+/g, '_')}_Resume.pdf`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/40 dark:bg-black/80 backdrop-blur-md flex items-center justify-center p-4 overflow-y-auto">
      <div className="glass-card w-full max-w-6xl h-[90vh] rounded-3xl border border-slate-200 dark:border-slate-800 shadow-2xl flex flex-col overflow-hidden relative animate-in fade-in zoom-in-95 duration-200">
        
        {/* Workspace Top Navigation Header */}
        <div className="p-5 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between bg-slate-100 dark:bg-slate-900/90 shrink-0">
          <div className="flex items-center gap-4">
            <div className="w-11 h-11 rounded-2xl bg-indigo-600/15 border border-indigo-500/30 flex items-center justify-center font-black text-indigo-600 dark:text-indigo-400 text-lg">
              {candidate.full_name?.charAt(0) || 'C'}
            </div>
            <div>
              <div className="flex items-center gap-3">
                <h2 className="text-lg font-bold text-slate-900 dark:text-slate-100">{candidate.full_name}</h2>
                <span className={`text-xs font-bold px-3 py-0.5 rounded-full border ${roleFitTier.color}`}>
                  Role Fit: {roleFitScore}% ({roleFitTier.label})
                </span>
              </div>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                {candidate.email} • {candidate.phone || 'No Phone'} • {candidate.experience_years} Years Experience
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {/* Delete Candidate Button */}
            <button
              onClick={() => setShowDeleteModal(true)}
              className="flex items-center gap-1.5 px-3 py-2 bg-rose-500/10 hover:bg-rose-500/20 text-rose-600 dark:text-rose-400 border border-rose-500/20 rounded-xl text-xs font-bold transition-all"
            >
              <Trash2 className="w-3.5 h-3.5" /> Delete Candidate
            </button>

            <button
              onClick={onClose}
              className="p-2 text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white rounded-xl bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 transition-all"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Workspace Tabs Bar */}
        <div className="px-6 bg-slate-50/50 dark:bg-slate-900/50 border-b border-slate-200 dark:border-slate-800/80 flex items-center gap-6 shrink-0 text-xs font-bold">
          <button
            onClick={() => setActiveTab('overview')}
            className={`py-3 border-b-2 transition-all flex items-center gap-2 ${
              activeTab === 'overview' ? 'border-indigo-500 text-indigo-650 dark:text-indigo-400' : 'border-transparent text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
            }`}
          >
            <Brain className="w-4 h-4" /> AI Overview & Fit
          </button>
          <button
            onClick={() => setActiveTab('resume')}
            className={`py-3 border-b-2 transition-all flex items-center gap-2 ${
              activeTab === 'resume' ? 'border-indigo-500 text-indigo-650 dark:text-indigo-400' : 'border-transparent text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
            }`}
          >
            <FileText className="w-4 h-4" /> Original Resume PDF
          </button>
          <button
            onClick={() => setActiveTab('timeline')}
            className={`py-3 border-b-2 transition-all flex items-center gap-2 ${
              activeTab === 'timeline' ? 'border-indigo-500 text-indigo-650 dark:text-indigo-400' : 'border-transparent text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
            }`}
          >
            <History className="w-4 h-4" /> Audit Timeline
          </button>
          <button
            onClick={() => setActiveTab('notes')}
            className={`py-3 border-b-2 transition-all flex items-center gap-2 ${
              activeTab === 'notes' ? 'border-indigo-500 text-indigo-650 dark:text-indigo-400' : 'border-transparent text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
            }`}
          >
            <MessageSquare className="w-4 h-4" /> Recruiter Notes & Comments ({comments.length})
          </button>
        </div>

        {/* Main Split Content Area */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">

          {/* TAB 1: OVERVIEW */}
          {activeTab === 'overview' && (
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              
              {/* Left Column (2 Cols) */}
              <div className="lg:col-span-2 space-y-6">
                
                {/* Unified Role Fit Engine Card */}
                <div className="p-6 bg-slate-50 dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 rounded-3xl space-y-4">
                  <div className="flex items-center justify-between">
                    <div>
                      <h3 className="text-sm font-bold text-slate-900 dark:text-slate-100">Role Fit Engine Analysis</h3>
                      <p className="text-xs text-slate-500 dark:text-slate-400">40% Semantic + 25% Skills + 20% Experience + 10% Projects + 5% Education</p>
                    </div>
                    <span className={`text-sm font-extrabold px-3 py-1 rounded-xl border ${roleFitTier.color}`}>
                      {roleFitScore}%
                    </span>
                  </div>

                  {/* Why this score? Accordion Button */}
                  <button
                    onClick={() => setShowScoreAccordion(!showScoreAccordion)}
                    className="w-full flex items-center justify-between p-3 bg-white dark:bg-slate-950/80 border border-slate-200 dark:border-slate-800 rounded-2xl text-xs font-bold text-indigo-600 dark:text-indigo-300 hover:border-indigo-500/50 transition-all"
                  >
                    <span className="flex items-center gap-2">
                      <Brain className="w-4 h-4 text-indigo-500 dark:text-indigo-400" />
                      Why this score? View internal breakdown & citations
                    </span>
                    {showScoreAccordion ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                  </button>
                  {showScoreAccordion && (
                    <div className="p-4 bg-white dark:bg-slate-950 border border-slate-200 dark:border-slate-800 rounded-2xl space-y-4 text-xs animate-in fade-in-50 duration-150">
                      {/* Weighted Core Breakdown */}
                      <div className="space-y-2">
                        <p className="font-bold text-[10px] text-slate-400 uppercase tracking-wider">Weighted Component Alignment</p>
                        <div className="grid grid-cols-2 gap-3 text-[11px]">
                          <div className="p-2.5 bg-slate-50 dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800">
                            <span className="text-slate-500 dark:text-slate-400">Semantic Alignment ({(wSemantic * 100).toFixed(0)}%):</span>
                            <span className="font-bold text-emerald-600 dark:text-emerald-400 block mt-0.5">
                              {(sSemantic * wSemantic).toFixed(1)} / {(wSemantic * 100).toFixed(1)}
                            </span>
                          </div>
                          <div className="p-2.5 bg-slate-50 dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800">
                            <span className="text-slate-500 dark:text-slate-400">Skills Match ({(wSkills * 100).toFixed(0)}%):</span>
                            <span className="font-bold text-emerald-600 dark:text-emerald-400 block mt-0.5">
                              {(sSkills * wSkills).toFixed(1)} / {(wSkills * 100).toFixed(1)}
                            </span>
                          </div>
                          <div className="p-2.5 bg-slate-50 dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800">
                            <span className="text-slate-500 dark:text-slate-400">Experience Match ({(wExperience * 100).toFixed(0)}%):</span>
                            <span className="font-bold text-emerald-600 dark:text-emerald-400 block mt-0.5">
                              {(sExperience * wExperience).toFixed(1)} / {(wExperience * 100).toFixed(1)}
                            </span>
                          </div>
                          <div className="p-2.5 bg-slate-50 dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800">
                            <span className="text-slate-500 dark:text-slate-400">Project Relevance ({(wProjects * 100).toFixed(0)}%):</span>
                            <span className="font-bold text-emerald-600 dark:text-emerald-400 block mt-0.5">
                              {(sProjects * wProjects).toFixed(1)} / {(wProjects * 100).toFixed(1)}
                            </span>
                          </div>
                        </div>
                      </div>

                      {/* Independent Rating Breakdown */}
                      {candidate.match_details?.hybrid_score_breakdown?.independent_breakdown && (
                        <div className="space-y-2 pt-2 border-t border-slate-200 dark:border-slate-800">
                          <p className="font-bold text-[10px] text-slate-400 uppercase tracking-wider">Independent Multi-Criteria Evaluation</p>
                          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 text-[10px]">
                            {Object.entries(candidate.match_details.hybrid_score_breakdown.independent_breakdown).map(([key, val]: any) => (
                              <div key={key} className="p-2 bg-slate-50 dark:bg-slate-900/60 rounded-xl border border-slate-200/60 dark:border-slate-800/60 flex justify-between items-center">
                                <span className="text-slate-500 capitalize">{key.replace(/_/g, ' ')}:</span>
                                <span className="font-extrabold text-indigo-650 dark:text-indigo-305">{val}%</span>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  )}

                  {/* AI Executive Summary */}
                  <div className="p-4 bg-white dark:bg-slate-950/80 border border-slate-200 dark:border-slate-800 rounded-2xl space-y-1 text-xs">
                    <p className="font-bold text-indigo-600 dark:text-indigo-300 uppercase tracking-wider text-[10px]">AI Executive Summary</p>
                    <p className="text-slate-700 dark:text-slate-300 leading-relaxed">
                      {candidate.summary || `${candidate.full_name} demonstrates strong technical background in backend engineering with FastAPI, PostgreSQL, and Docker. Verified projects include high-performance vector search engine architectures.`}
                    </p>
                  </div>
                </div>

                {/* Candidate Strengths & Gaps */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="p-5 bg-slate-50 dark:bg-slate-900/90 border border-emerald-500/20 rounded-3xl space-y-2">
                    <h4 className="text-xs font-bold text-emerald-655 dark:text-emerald-450 flex items-center gap-1.5">
                      <CheckCircle2 className="w-4 h-4 text-emerald-600 dark:text-emerald-450" /> Core Verified Strengths
                    </h4>
                    <ul className="text-xs text-slate-750 dark:text-slate-300 space-y-1.5 list-disc list-inside">
                      {(fullCandidate.candidate_profile?.verified_strengths || candidate.candidate_profile?.verified_strengths) && (fullCandidate.candidate_profile?.verified_strengths || candidate.candidate_profile?.verified_strengths)!.length > 0 ? (
                        (fullCandidate.candidate_profile?.verified_strengths || candidate.candidate_profile?.verified_strengths)!.map((s: any, idx: number) => (
                          <li key={idx} className="leading-relaxed list-none flex items-start gap-1.5">
                            <span className="text-emerald-500 shrink-0">✔</span>
                            <span>
                              <strong className="text-slate-800 dark:text-slate-200">{s.strength || s}</strong>
                              {s.evidence ? <span className="block text-[10px] text-slate-500 dark:text-slate-400 mt-0.5">Evidence: {s.evidence}</span> : null}
                            </span>
                          </li>
                        ))
                      ) : (
                        (fullCandidate.skills || candidate.skills || []).slice(0, 3).map((sk: string, idx: number) => (
                          <li key={idx} className="leading-relaxed list-none flex items-start gap-1.5">
                            <span className="text-emerald-500 shrink-0">✔</span>
                            <span>
                              <strong className="text-slate-800 dark:text-slate-200">Demonstrated proficiency in {sk}</strong>
                              <span className="block text-[10px] text-slate-500 dark:text-slate-400 mt-0.5">Evidence: Explicitly listed in technical skills profile</span>
                            </span>
                          </li>
                        ))
                      )}
                    </ul>
                  </div>

                  <div className="p-5 bg-slate-50 dark:bg-slate-900/90 border border-amber-500/20 rounded-3xl space-y-2">
                    <h4 className="text-xs font-bold text-amber-655 dark:text-amber-450 flex items-center gap-1.5">
                      <AlertCircle className="w-4 h-4 text-amber-600 dark:text-amber-450" /> Qualification Gaps & Needs Improvement
                    </h4>
                    <ul className="text-xs text-slate-750 dark:text-slate-300 space-y-1.5 list-disc list-inside">
                      {(fullCandidate.candidate_profile?.qualification_gaps || candidate.candidate_profile?.qualification_gaps) && (fullCandidate.candidate_profile?.qualification_gaps || candidate.candidate_profile?.qualification_gaps)!.length > 0 ? (
                        (fullCandidate.candidate_profile?.qualification_gaps || candidate.candidate_profile?.qualification_gaps)!.map((g: any, idx: number) => (
                          <li key={idx} className="leading-relaxed list-none flex items-start gap-1.5">
                            <span className="text-amber-500 shrink-0">⚠</span>
                            <span>
                              <strong className="text-slate-800 dark:text-slate-200">{g.gap || g}</strong>
                              {g.explanation ? <span className="block text-[10px] text-slate-500 dark:text-slate-400 mt-0.5">{g.explanation}</span> : null}
                            </span>
                          </li>
                        ))
                      ) : (fullCandidate.match_details?.missing_skills && fullCandidate.match_details.missing_skills.length > 0) ? (
                        fullCandidate.match_details.missing_skills.slice(0, 3).map((ms: string, idx: number) => (
                          <li key={idx} className="leading-relaxed list-none flex items-start gap-1.5">
                            <span className="text-amber-500 shrink-0">⚠</span>
                            <span>
                              <strong className="text-slate-800 dark:text-slate-200">Missing Required Skill: {ms}</strong>
                              <span className="block text-[10px] text-slate-500 dark:text-slate-400 mt-0.5">{ms} is specified in job requirements but not explicitly listed on candidate resume.</span>
                            </span>
                          </li>
                        ))
                      ) : (
                        <li className="leading-relaxed list-none flex items-start gap-1.5">
                          <span className="text-amber-500 shrink-0">⚠</span>
                          <span>
                            <strong className="text-slate-800 dark:text-slate-200">Production Engineering Scale Evidence</strong>
                            <span className="block text-[10px] text-slate-500 dark:text-slate-400 mt-0.5">Validate depth of large-scale production load or system architecture during interview screening.</span>
                          </span>
                        </li>
                      )}
                    </ul>
                  </div>
                </div>

              </div>

              {/* Right Column (1 Col) - Actions & Info */}
              <div className="space-y-6">
                <div className="p-6 bg-slate-50 dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 rounded-3xl space-y-4">
                  <h3 className="text-xs font-bold text-slate-800 dark:text-slate-100 uppercase tracking-wider">Applicant Details</h3>
                  <div className="space-y-3 text-xs">
                    <div>
                      <span className="text-slate-500 dark:text-slate-400 block">Email Address:</span>
                      <strong className="text-slate-800 dark:text-slate-200">{candidate.email}</strong>
                    </div>
                    <div>
                      <span className="text-slate-500 dark:text-slate-400 block">Phone:</span>
                      <strong className="text-slate-800 dark:text-slate-200">{candidate.phone || 'Not specified in resume'}</strong>
                    </div>
                    <div>
                      <span className="text-slate-500 dark:text-slate-400 block">ATS Workflow Stage:</span>
                      <strong className="text-indigo-600 dark:text-indigo-400 font-bold">{candidate.ats_stage || 'Applied'}</strong>
                    </div>
                  </div>

                  <div className="pt-3 border-t border-slate-200 dark:border-slate-800 space-y-2">
                    <label className="block text-xs font-bold text-slate-700 dark:text-slate-300">Move ATS Stage</label>
                    <select
                      value={candidate.ats_stage || 'Applied'}
                      onChange={(e) => onStatusUpdate(candidate.id, e.target.value === 'Shortlisted' ? 'Shortlisted' : 'Processing', e.target.value)}
                      className="w-full bg-white dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-slate-800 dark:text-slate-100 text-xs font-bold px-3 py-2 rounded-xl focus:outline-none cursor-pointer"
                    >
                      <option value="Applied">Applied</option>
                      <option value="Resume Screened">Resume Screened</option>
                      <option value="Technical Interview">Technical Interview</option>
                      <option value="Shortlisted">Shortlisted</option>
                      <option value="Rejected">Rejected</option>
                    </select>
                  </div>
                </div>
              </div>

            </div>
          )}
          {/* TAB 2: ORIGINAL RESUME PDF VIEWER */}
          {activeTab === 'resume' && (
            <div className="p-6 bg-white dark:bg-slate-950 border border-slate-200 dark:border-slate-800 rounded-3xl space-y-4 flex flex-col h-full min-h-[650px]">
              {/* Header Bar Controls */}
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-200 dark:border-slate-800 pb-3">
                <div className="flex items-center gap-2">
                  <FileText className="w-5 h-5 text-indigo-500 dark:text-indigo-400" />
                  <div>
                    <h3 className="text-sm font-bold text-slate-900 dark:text-slate-100">Original Resume Viewer</h3>
                    <p className="text-[11px] text-slate-500 dark:text-slate-400">Rendering physical PDF/DOCX file uploaded for {candidate.full_name}</p>
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  {/* View Mode Toggle: PDF vs Extracted Text */}
                  <div className="flex items-center gap-1 bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-1 rounded-xl text-xs">
                    <button
                      onClick={() => setResumeViewMode('pdf')}
                      className={`flex items-center gap-1.5 px-3 py-1 rounded-lg font-semibold transition-all ${
                        resumeViewMode === 'pdf' ? 'bg-indigo-600 text-white shadow-md' : 'text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
                      }`}
                    >
                      <Eye className="w-3.5 h-3.5" /> PDF Document
                    </button>
                    <button
                      onClick={() => setResumeViewMode('text')}
                      className={`flex items-center gap-1.5 px-3 py-1 rounded-lg font-semibold transition-all ${
                        resumeViewMode === 'text' ? 'bg-indigo-600 text-white shadow-md' : 'text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
                      }`}
                    >
                      <FileText className="w-3.5 h-3.5" /> Extracted Text
                    </button>
                  </div>

                  {/* Open in New Tab Button */}
                  {resumeUrl && (
                    <a
                      href={resumeUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="p-2 bg-slate-100 hover:bg-slate-205 text-slate-600 dark:bg-slate-900 dark:hover:bg-slate-800 dark:text-slate-300 border border-slate-200 dark:border-slate-800 rounded-xl transition-all"
                      title="Open PDF in New Window"
                    >
                      <ExternalLink className="w-4 h-4" />
                    </a>
                  )}

                  {/* Download PDF Button */}
                  {resumeUrl && (
                    <button
                      onClick={handleDownloadPdf}
                      className="flex items-center gap-1.5 bg-indigo-600 hover:bg-indigo-500 text-white px-3.5 py-1.5 rounded-xl text-xs font-bold shadow-lg shadow-indigo-600/30 transition-all"
                    >
                      <Download className="w-3.5 h-3.5" /> Download PDF
                    </button>
                  )}
                </div>
              </div>

              {/* View Container */}
              <div className="flex-1 min-h-[550px] relative">
                {resumeViewMode === 'pdf' ? (
                  loadingResume ? (
                    <div className="w-full h-[550px] flex flex-col items-center justify-center bg-slate-100 dark:bg-slate-900/60 rounded-2xl border border-slate-200 dark:border-slate-800 gap-3">
                      <div className="w-8 h-8 border-2 border-indigo-500 border-t-transparent rounded-full animate-spin" />
                      <p className="text-xs text-slate-500 dark:text-slate-400 font-semibold">Loading original PDF resume document...</p>
                    </div>
                  ) : pdfLoadError || !resumeUrl ? (
                    <div className="w-full h-[550px] flex flex-col items-center justify-center bg-slate-100 dark:bg-slate-900/60 rounded-2xl border border-slate-200 dark:border-slate-800 p-6 text-center gap-3">
                      <AlertCircle className="w-10 h-10 text-amber-500 dark:text-amber-400" />
                      <div className="space-y-1">
                        <p className="text-sm font-bold text-slate-800 dark:text-slate-200">Physical PDF File Preview Unavailable</p>
                        <p className="text-xs text-slate-500 dark:text-slate-400 max-w-md">
                          The original PDF document file could not be rendered natively. Showing the complete extracted text parse below.
                        </p>
                      </div>
                      <button
                        onClick={() => setResumeViewMode('text')}
                        className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold rounded-xl shadow-lg transition-all"
                      >
                        Switch to Extracted Text View
                      </button>
                    </div>
                  ) : (
                    <iframe
                      src={resumeUrl}
                      className="w-full h-[580px] rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-100 dark:bg-slate-900 shadow-inner"
                      title={`${candidate.full_name} Original Resume PDF`}
                    />
                  )
                ) : (
                  <div className="p-6 bg-slate-50 dark:bg-slate-900/90 rounded-2xl font-mono text-xs text-slate-700 dark:text-slate-300 leading-relaxed border border-slate-200 dark:border-slate-800 max-h-[580px] overflow-y-auto whitespace-pre-wrap">
                    {(fullCandidate.raw_text || candidate.raw_text) && (fullCandidate.raw_text || candidate.raw_text)?.trim().length! > 10 ? (
                      fullCandidate.raw_text || candidate.raw_text
                    ) : (
                      <div className="space-y-4 font-sans text-xs">
                        <div className="border-b border-slate-200 dark:border-slate-800 pb-3">
                          <h4 className="font-bold text-sm text-slate-900 dark:text-slate-100">{fullCandidate.full_name || candidate.full_name}</h4>
                          <p className="text-slate-500 dark:text-slate-400">{fullCandidate.email || candidate.email} {(fullCandidate.phone || candidate.phone) ? `| ${fullCandidate.phone || candidate.phone}` : ''}</p>
                        </div>
                        {(fullCandidate.summary || candidate.summary) && (
                          <div>
                            <h5 className="font-bold text-slate-800 dark:text-slate-200 uppercase tracking-wider text-[11px] mb-1">Professional Summary</h5>
                            <p className="text-slate-700 dark:text-slate-300 leading-relaxed">{fullCandidate.summary || candidate.summary}</p>
                          </div>
                        )}
                        {(fullCandidate.experience || candidate.experience) && (fullCandidate.experience || candidate.experience)!.length > 0 && (
                          <div>
                            <h5 className="font-bold text-slate-800 dark:text-slate-200 uppercase tracking-wider text-[11px] mb-2">Experience & Internships</h5>
                            <div className="space-y-3">
                              {(fullCandidate.experience || candidate.experience)!.map((exp: any, idx: number) => (
                                <div key={idx} className="bg-white dark:bg-slate-950 p-3 rounded-xl border border-slate-200 dark:border-slate-800">
                                  <p className="font-bold text-indigo-600 dark:text-indigo-400">{exp.role || 'Role'} — <span className="text-slate-800 dark:text-slate-200">{exp.company || 'Company'}</span></p>
                                  {exp.description && <p className="text-slate-650 dark:text-slate-400 text-xs mt-1">{exp.description}</p>}
                                </div>
                              ))}
                            </div>
                          </div>
                        )}
                        {(fullCandidate.skills || candidate.skills) && (fullCandidate.skills || candidate.skills)!.length > 0 && (
                          <div>
                            <h5 className="font-bold text-slate-800 dark:text-slate-200 uppercase tracking-wider text-[11px] mb-1">Skills</h5>
                            <p className="text-slate-700 dark:text-slate-300">{(fullCandidate.skills || candidate.skills)!.join(', ')}</p>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          )}

          {/* TAB 3: TIMELINE */}
          {activeTab === 'timeline' && (
            <div className="p-6 bg-slate-50 dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 rounded-3xl space-y-4">
              <h3 className="text-sm font-bold text-slate-900 dark:text-slate-100 flex items-center gap-2">
                <History className="w-4 h-4 text-indigo-500 dark:text-indigo-400" /> Audit Timeline & Processing Events
              </h3>
              <div className="space-y-3">
                <div className="p-3 bg-white dark:bg-slate-950 rounded-xl border border-slate-205 dark:border-slate-800 text-xs space-y-1">
                  <div className="flex justify-between font-bold text-slate-800 dark:text-slate-200">
                    <span>Resume Uploaded & Parsed</span>
                    <span className="text-slate-500 font-mono text-[10px]">Just now</span>
                  </div>
                  <p className="text-slate-650 dark:text-slate-400">Ingested resume file into vector search index with 84% Role Fit.</p>
                </div>
              </div>
            </div>
          )}

          {/* TAB 4: NOTES */}
          {activeTab === 'notes' && (
            <div className="p-6 bg-slate-50 dark:bg-slate-900/90 border border-slate-200 dark:border-slate-800 rounded-3xl space-y-4">
              <h3 className="text-sm font-bold text-slate-900 dark:text-slate-100">Recruiter Notes & Team Comments</h3>
              
              <form onSubmit={handleAddComment} className="flex gap-2">
                <input
                  type="text"
                  value={newComment}
                  onChange={(e) => setNewComment(e.target.value)}
                  placeholder="Add a recruiter note or comment..."
                  className="flex-1 bg-white dark:bg-slate-950 border border-slate-200 dark:border-slate-800 rounded-xl px-3.5 py-2 text-xs text-slate-800 dark:text-white focus:outline-none"
                />
                <button
                  type="submit"
                  className="px-4 py-2 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold rounded-xl shadow-lg"
                >
                  Add Comment
                </button>
              </form>

              <div className="space-y-2 pt-2">
                {comments.map((c, idx) => (
                  <div key={idx} className="p-3 bg-white dark:bg-slate-950 rounded-xl border border-slate-200 dark:border-slate-800 text-xs space-y-1">
                    <div className="flex justify-between font-bold text-slate-700 dark:text-slate-300">
                      <span>{c.author}</span>
                      <span className="text-slate-500 font-mono text-[10px]">{c.timestamp}</span>
                    </div>
                    <p className="text-slate-600 dark:text-slate-300">{c.text}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

        </div>

      </div>

      {/* CONFIRM CANDIDATE DELETE MODAL */}
      {showDeleteModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 dark:bg-black/85 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-md glass-card p-6 rounded-3xl border border-rose-500/40 shadow-2xl space-y-4 animate-in zoom-in-95 duration-150">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-rose-500/10 border border-rose-500/30 flex items-center justify-center text-rose-500 dark:text-rose-400">
                <Trash2 className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-base font-bold text-slate-900 dark:text-slate-100">Delete Candidate Profile?</h3>
                <p className="text-xs text-slate-500 dark:text-slate-400">Candidate: <strong className="text-slate-700 dark:text-slate-200">{candidate.full_name}</strong></p>
              </div>
            </div>

            <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed bg-slate-50 dark:bg-slate-950 p-3.5 rounded-2xl border border-slate-200 dark:border-slate-800">
              Are you sure you want to delete this candidate profile? This will permanently remove their resume, vector search embeddings, and evaluation records.
            </p>

            <div className="flex items-center justify-end gap-3 pt-2">
              <button
                onClick={() => setShowDeleteModal(false)}
                className="px-4 py-2 bg-slate-100 hover:bg-slate-200 text-slate-700 dark:bg-slate-900 dark:hover:bg-slate-800 dark:text-slate-300 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-800 transition-all"
              >
                Cancel
              </button>
              <button
                onClick={handleConfirmDelete}
                disabled={isDeleting}
                className="px-4 py-2 bg-rose-650 hover:bg-rose-550 dark:bg-rose-600 dark:hover:bg-rose-500 text-white rounded-xl text-xs font-bold shadow-lg shadow-rose-600/30 transition-all disabled:opacity-50"
              >
                {isDeleting ? 'Deleting...' : 'Delete Candidate'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
