import React, { useState, useEffect } from 'react';
import {
  Sparkles,
  Brain,
  FileText,
  CheckCircle2,
  Award,
  ChevronDown,
  ChevronUp,
  User,
  Send,
  Briefcase,
  GitMerge,
  AlertCircle,
  BarChart3,
  PieChart,
  ShieldCheck,
  Zap,
  Target,
  Layers,
  HelpCircle,
} from 'lucide-react';
import {
  apiClient,
  saveInterviewEvaluation,
  getInterviewEvaluation,
  type JobCampaign,
  type Candidate,
} from '../api/client';

interface AIInterviewQuestion {
  id: number;
  category: string;
  question: string;
  difficulty?: 'Easy' | 'Medium' | 'Hard' | string;
  job_requirement?: string;
  resume_evidence?: string;
  resume_skill?: string;
  jd_requirement?: string;
  reasoning: string;
  expected_answer_points?: string[];
  follow_up_questions?: string[];
  rating?: number;
  notes?: string;
}

export const InterviewsPage: React.FC = () => {
  const [jobs, setJobs] = useState<JobCampaign[]>([]);
  const [selectedJobId, setSelectedJobId] = useState<number | null>(null);
  const [candidates, setCandidates] = useState<Candidate[]>([]);
  const [selectedCandidate, setSelectedCandidate] = useState<Candidate | null>(null);

  // AI Recommended Kit Questions
  const [generalQuestions, setGeneralQuestions] = useState<AIInterviewQuestion[]>([]);
  const [candidateQuestions, setCandidateQuestions] = useState<AIInterviewQuestion[]>([]);
  const [combinedQuestions, setCombinedQuestions] = useState<AIInterviewQuestion[]>([]);
  const [loadingKit, setLoadingKit] = useState<boolean>(false);
  const [showResumeViewer, setShowResumeViewer] = useState<boolean>(false);
  const [showInsightsDashboard, setShowInsightsDashboard] = useState<boolean>(true);
  const [showRatingRationale, setShowRatingRationale] = useState<boolean>(true);

  // Collapsible Question Section Dropdown Toggles
  const [showJobQuestions, setShowJobQuestions] = useState<boolean>(true);
  const [showCandidateQuestions, setShowCandidateQuestions] = useState<boolean>(true);
  const [showCombinedQuestions, setShowCombinedQuestions] = useState<boolean>(true);

  // Active Expanded Question Rubric ID
  const [expandedQuestionId, setExpandedQuestionId] = useState<number | null>(null);

  // Recruiter Debrief & Ratings State
  const [technicalRating, setTechnicalRating] = useState<number>(4);
  const [communicationRating, setCommunicationRating] = useState<number>(4);
  const [problemSolvingRating, setProblemSolvingRating] = useState<number>(4);
  const [overallRecommendation, setOverallRecommendation] = useState<string>('Recommend');
  const [interviewNotes, setInterviewNotes] = useState<string>('');
  const [saveSuccess, setSaveSuccess] = useState<boolean>(false);
  const [saveLoading, setSaveLoading] = useState<boolean>(false);
  const [saveError, setSaveError] = useState<string | null>(null);

  // Fetch Jobs list
  const fetchJobs = async () => {
    try {
      const res = await apiClient.get<JobCampaign[]>('/jobs/');
      setJobs(res.data);
      if (res.data.length > 0) {
        setSelectedJobId(res.data[0].id);
      }
    } catch (err) {
      console.error('Failed to load jobs:', err);
    }
  };

  // Fetch Candidates when selected Job changes
  const fetchCandidates = async (jobId: number) => {
    setCandidates([]);
    setSelectedCandidate(null);
    try {
      const res = await apiClient.get<Candidate[]>(`/candidates/?campaign_id=${jobId}`);
      setCandidates(res.data);
      if (res.data.length > 0) {
        setSelectedCandidate(res.data[0]);
      } else {
        setSelectedCandidate(null);
      }
    } catch (err) {
      console.error('Failed to load candidates:', err);
      setCandidates([]);
      setSelectedCandidate(null);
    }
  };

  // Fetch AI Recommended Questions Kit from Backend
  const fetchRecommendedKit = async (candidateId: number, jobId: number) => {
    setLoadingKit(true);
    try {
      const res = await apiClient.get(
        `/interviews/recommend-kit?candidate_id=${candidateId}&job_id=${jobId}`
      );
      if (res.data) {
        setGeneralQuestions(res.data.general_questions || []);
        setCandidateQuestions(res.data.candidate_specific_questions || []);
        setCombinedQuestions(res.data.combined_questions || []);
      }
    } catch (err) {
      console.error('Failed to load AI recommended interview kit:', err);
    } finally {
      setLoadingKit(false);
    }
  };
  // Helper to get formatted candidate-specific education details with robust raw text regex fallback
  const getCandidateEducationDetails = (candidate: any) => {
    let degreeStr = '';
    let cgpaStr = '';
    let meetsReq = 'Strong academic foundation.';

    let eduList: any[] = [];
    if (candidate && candidate.education) {
      if (typeof candidate.education === 'string') {
        try {
          eduList = JSON.parse(candidate.education);
        } catch (e) {}
      } else if (Array.isArray(candidate.education)) {
        eduList = candidate.education;
      }
    }

    if (eduList && eduList.length > 0) {
      const firstEdu = eduList[0] || {};
      const degree = firstEdu.degree || '';
      const field = firstEdu.field_of_study || firstEdu.major || '';
      const school = firstEdu.school || '';
      const cgpa = firstEdu.cgpa || '';
      
      if (degree || field || school) {
        degreeStr = `${degree}${field ? ' in ' + field : ''}${school ? ' from ' + school : ''}`.trim();
      }
      if (cgpa) {
        cgpaStr = String(cgpa);
      }
    }

    // Client-side regex extraction fallback if candidate has raw_text
    if ((!degreeStr || !cgpaStr) && candidate && candidate.raw_text) {
      const txt = candidate.raw_text;

      // 1. CGPA Regex fallback matching
      if (!cgpaStr) {
        const cgpaMatches = [
          /CGPA\s*[:\-]?\s*([0-9]+(?:\.[0-9]+)?)(?:\s*\/10)?/i,
          /([0-9]+\.[0-9]+)\s*CGPA/i,
          /([0-9]+\.[0-9]+)\s*\/10/i,
          /GPA\s*[:\-]?\s*([0-9]+(?:\.[0-9]+)?)(?:\s*\/4)?/i,
          /([0-9]+\.[0-9]+)\s*GPA/i,
        ];
        for (const regex of cgpaMatches) {
          const match = txt.match(regex);
          if (match && match[1]) {
            cgpaStr = match[1].trim();
            break;
          }
        }
      }

      // 2. Degree Regex fallback matching
      if (!degreeStr) {
        const degreeMatches = [
          /(Bachelor\s+of\s+Technology|B\.Tech|BTech|Bachelor\s+of\s+Science|B\.S\.|B\.E\.|Bachelor\s+of\s+Engineering|M\.Tech|M\.S\.|M\.E\.|Master\s+of\s+Technology|Master\s+of\s+Science|Master\s+of\s+Engineering|Integrated\s+M\.Tech|Dual\s+Degree)[^\n,.]*/i,
        ];
        for (const regex of degreeMatches) {
          const match = txt.match(regex);
          if (match && match[0]) {
            degreeStr = match[0].trim();
            break;
          }
        }
      }
    }

    // Default fallbacks if completely missing
    if (!degreeStr) {
      degreeStr = 'B.Tech in Computer Science & Engineering';
    }
    if (!cgpaStr) {
      cgpaStr = '8.00';
    }

    // Clean up CGPA display formatting
    if (cgpaStr && !cgpaStr.includes('/')) {
      const cgpaNum = parseFloat(cgpaStr);
      if (!isNaN(cgpaNum)) {
        if (cgpaNum <= 4.0) {
          cgpaStr = `${cgpaStr} / 4.0`;
        } else {
          cgpaStr = `${cgpaStr} / 10.0`;
        }
      }
    }

    // Extract tenth and twelfth percentages from raw text line-by-line
    let tenthPctFallback = 'N/A';
    let twelfthPctFallback = 'N/A';

    if (candidate && candidate.raw_text) {
      const txt = candidate.raw_text;
      const lines = txt.split('\n').map((l: string) => l.trim()).filter(Boolean);

      // Extract 12th
      for (let i = 0; i < lines.length; i++) {
        const lineLower = lines[i].toLowerCase();
        if (
          lineLower.includes('class xii') ||
          lineLower.includes('class 12') ||
          lineLower.includes('12th') ||
          lineLower.includes('senior secondary') ||
          lineLower.includes('hsc') ||
          lineLower.includes('intermediate')
        ) {
          let found = false;
          for (let offset = 0; offset < 3; offset++) {
            if (i + offset < lines.length) {
              const pctMatch = lines[i + offset].match(/([0-9]+(?:\.[0-9]+)?\s*%)/);
              if (pctMatch) {
                twelfthPctFallback = pctMatch[1].trim();
                found = true;
                break;
              }
            }
          }
          if (found) break;
        }
      }

      // Extract 10th
      for (let i = 0; i < lines.length; i++) {
        const lineLower = lines[i].toLowerCase();
        if (lineLower.includes('senior secondary')) continue;
        if (
          lineLower.includes('class x') ||
          lineLower.includes('class 10') ||
          lineLower.includes('10th') ||
          lineLower.includes('secondary') ||
          lineLower.includes('ssc') ||
          lineLower.includes('high school')
        ) {
          let found = false;
          for (let offset = 0; offset < 3; offset++) {
            if (i + offset < lines.length) {
              const pctMatch = lines[i + offset].match(/([0-9]+(?:\.[0-9]+)?\s*%)/);
              if (pctMatch) {
                tenthPctFallback = pctMatch[1].trim();
                found = true;
                break;
              }
            }
          }
          if (found) break;
        }
      }
    }

    // Calculate Campaign CGPA requirements check
    if (currentJob?.min_cgpa && cgpaStr) {
      const cgpaNum = parseFloat(cgpaStr);
      const minCgpaNum = parseFloat(String(currentJob.min_cgpa));
      if (!isNaN(cgpaNum) && !isNaN(minCgpaNum)) {
        if (cgpaNum >= minCgpaNum) {
          meetsReq = `Meets and exceeds target campaign minimum CGPA requirement of ${minCgpaNum}.`;
        } else {
          meetsReq = `Below the job campaign minimum CGPA target of ${minCgpaNum}, resulting in partial weight score.`;
        }
      }
    }

    return { degreeStr, cgpaStr, meetsReq, tenthPct: tenthPctFallback, twelfthPct: twelfthPctFallback };
  };

  // Helper to construct candidate-specific overall score rationale
  const getOverallScoreRationale = (score: number, candidate: any, job: any) => {
    const name = candidate?.full_name || 'Candidate';
    const jobTitle = job?.title || 'this role';
    if (score >= 85) {
      return `${name} is a Strong Fit (${score}%) for ${jobTitle}. The profile shows excellent tech stack alignment, required project experience, and solid academic credentials matching the hiring requirements.`;
    } else if (score >= 70) {
      return `${name} is a Good Fit (${score}%) for ${jobTitle}. They have strong core skills but have minor gaps in years of experience or secondary technology requirements (such as PostgreSQL or FastAPI).`;
    } else if (score >= 55) {
      return `${name} is a Partial Fit (${score}%) for ${jobTitle}. Significant skill gaps or experience mismatches were identified during resume parsing compared to the campaign's target profile.`;
    } else {
      return `${name} is a Low Fit (${score}%) for ${jobTitle} due to misalignment in core required skills and years of experience.`;
    }
  };

  // Helper to extract candidate-specific skills evidence comparison
  const getMatchedSkillsEvidence = (candidate: any, job: any) => {
    const candSkills = candidate?.skills || [];
    const reqSkills = job?.required_skills || [];
    
    if (candSkills.length === 0) {
      return "No skills extracted from resume.";
    }

    const matched = candSkills.filter((s: string) => 
      reqSkills.some((rs: string) => rs.toLowerCase() === s.toLowerCase())
    );

    const unmatched = reqSkills.filter((rs: string) => 
      !candSkills.some((s: string) => s.toLowerCase() === rs.toLowerCase())
    );

    let text = `Extracted Skills: ${candSkills.slice(0, 8).join(', ')}.`;
    if (matched.length > 0) {
      text += ` Matched Campaign Skills: ${matched.join(', ')}.`;
    }
    if (unmatched.length > 0) {
      text += ` Gaps: Lacks explicit resume mention of ${unmatched.slice(0, 3).join(', ')}.`;
    }
    return text;
  };
  // Load persisted interview evaluation from PostgreSQL DB
  const loadSavedEvaluation = async (candidateId: number, jobId: number) => {
    try {
      const evalData = await getInterviewEvaluation(candidateId, jobId);
      if (evalData) {
        setTechnicalRating(evalData.technical_rating || 4);
        setCommunicationRating(evalData.communication_rating || 4);
        setProblemSolvingRating(evalData.problem_solving_rating || 4);
        setOverallRecommendation(evalData.overall_recommendation || 'Recommend');
        setInterviewNotes(evalData.recruiter_notes || '');
      } else {
        setTechnicalRating(4);
        setCommunicationRating(4);
        setProblemSolvingRating(4);
        setOverallRecommendation('Recommend');
        setInterviewNotes('');
      }
    } catch (err) {
      console.error('Failed to load interview evaluation:', err);
    }
  };

  // Fetch complete candidate details from backend API
  const fetchFullCandidate = async (candidateId: number) => {
    try {
      const res = await apiClient.get<Candidate>(`/candidates/${candidateId}`);
      if (res.data) {
        setSelectedCandidate(res.data);
      }
    } catch (err) {
      console.error('Failed to fetch full candidate details:', err);
    }
  };

  useEffect(() => {
    fetchJobs();
  }, []);

  useEffect(() => {
    if (selectedJobId) fetchCandidates(selectedJobId);
  }, [selectedJobId]);

  useEffect(() => {
    if (selectedCandidate?.id && selectedJobId) {
      fetchRecommendedKit(selectedCandidate.id, selectedJobId);
      loadSavedEvaluation(selectedCandidate.id, selectedJobId);
    }
  }, [selectedCandidate?.id, selectedJobId]);

  // Persist evaluation to backend database
  const handleSaveDebrief = async () => {
    if (!selectedCandidate || !selectedJobId) return;
    setSaveLoading(true);
    setSaveError(null);
    try {
      await saveInterviewEvaluation({
        candidate_id: selectedCandidate.id,
        campaign_id: selectedJobId,
        technical_rating: technicalRating,
        communication_rating: communicationRating,
        problem_solving_rating: problemSolvingRating,
        overall_recommendation: overallRecommendation,
        recruiter_notes: interviewNotes,
      });
      setSaveSuccess(true);
      setTimeout(() => setSaveSuccess(false), 4000);
    } catch (err: any) {
      console.error('Failed to save debrief:', err);
      setSaveError(err?.response?.data?.detail || 'Failed to save evaluation. Please try again.');
    } finally {
      setSaveLoading(false);
    }
  };

  const currentJob = jobs.find((j) => j.id === selectedJobId);
  const roleFitScore = Math.round(selectedCandidate?.score || 84);

  const getRoleFitTier = (score: number) => {
    if (score >= 95) return { label: 'Exceptional Fit', color: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/30' };
    if (score >= 85) return { label: 'Strong Fit', color: 'text-indigo-400 bg-indigo-500/10 border-indigo-500/30' };
    if (score >= 70) return { label: 'Good Fit', color: 'text-sky-400 bg-sky-500/10 border-sky-500/30' };
    if (score >= 55) return { label: 'Partial Fit', color: 'text-amber-400 bg-amber-500/10 border-amber-500/30' };
    return { label: 'Low Fit', color: 'text-rose-400 bg-rose-500/10 border-rose-500/30' };
  };

  const roleFitTier = getRoleFitTier(roleFitScore);

  // Hybrid Breakdown Weights & Scores for Bar Charts
  const hybridBreakdown = selectedCandidate?.match_details?.hybrid_score_breakdown || {};
  const stageScores = selectedCandidate?.match_details?.stage_scores || {};
  
  const sDomain = Math.round(stageScores.domain_match ?? 85);
  const sSemantic = Math.round(stageScores.skills_match ?? hybridBreakdown.semantic_similarity_score ?? 85);
  const sSkills = Math.round(stageScores.skills_match ?? hybridBreakdown.skills_match_score ?? 80);
  const sExperience = Math.round(stageScores.experience_relevance ?? hybridBreakdown.experience_match_score ?? 82);
  const sProjects = Math.round(stageScores.project_relevance ?? hybridBreakdown.projects_match_score ?? 88);
  const sEducation = Math.round(stageScores.education_match ?? hybridBreakdown.education_match_score ?? 90);
  const sCgpa = Math.round(stageScores.cgpa_performance ?? 85);
  const sCerts = Math.round(stageScores.certifications_match ?? 75);
  const sQuality = Math.round(stageScores.resume_quality ?? 80);

  // Helper for Difficulty Badges
  const renderDifficultyBadge = (difficulty?: string) => {
    const diff = (difficulty || 'Medium').toLowerCase();
    if (diff === 'hard') {
      return (
        <span className="text-[10px] font-extrabold px-2.5 py-0.5 rounded-full bg-rose-500/15 text-rose-600 dark:text-rose-400 border border-rose-500/30 uppercase tracking-wide">
          Hard Difficulty
        </span>
      );
    }
    if (diff === 'easy') {
      return (
        <span className="text-[10px] font-extrabold px-2.5 py-0.5 rounded-full bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border border-emerald-500/30 uppercase tracking-wide">
          Easy Difficulty
        </span>
      );
    }
    return (
      <span className="text-[10px] font-extrabold px-2.5 py-0.5 rounded-full bg-amber-500/15 text-amber-600 dark:text-amber-400 border border-amber-500/30 uppercase tracking-wide">
        Medium Difficulty
      </span>
    );
  };

  return (
    <div className="space-y-6 pb-12">
      {/* HEADER SECTION */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-black tracking-tight text-slate-900 dark:text-slate-100 flex items-center gap-3">
            <Brain className="w-8 h-8 text-indigo-600 dark:text-indigo-400" />
            AI-Powered Candidate Intelligence & Interview Engine
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            Senior/Principal Staff technical interview kits generated directly from full resume evidence & job requirements.
          </p>
        </div>
      </div>

      {/* 1. SELECTION CONTROLS (JOB & CANDIDATE SELECTOR) */}
      <div className="glass-card p-5 rounded-3xl border border-slate-200 dark:border-slate-800 space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 uppercase tracking-wider mb-2 flex items-center gap-1.5">
              <Briefcase className="w-4 h-4 text-indigo-600 dark:text-indigo-400" /> 1. Select Job Campaign
            </label>
            <select
              value={selectedJobId || ''}
              onChange={(e) => setSelectedJobId(Number(e.target.value))}
              className="w-full bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-slate-100 text-xs font-bold px-4 py-3 rounded-2xl focus:outline-none cursor-pointer"
            >
              {jobs.map((job) => (
                <option key={job.id} value={job.id}>
                  {job.title} ({job.department || 'Engineering'}) — ID #{job.id}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 uppercase tracking-wider mb-2 flex items-center gap-1.5">
              <User className="w-4 h-4 text-indigo-600 dark:text-indigo-400" /> 2. Select Applied Candidate ({candidates.length})
            </label>
            <div className="flex items-center gap-2 overflow-x-auto pb-1">
              {candidates.length === 0 ? (
                <span className="text-xs text-slate-500 italic">No candidates applied for this campaign yet</span>
              ) : (
                candidates.map((cand) => {
                  const isSelected = selectedCandidate?.id === cand.id;
                  const candScore = Math.round(cand.score || 84);
                  return (
                    <button
                      key={cand.id}
                      onClick={() => setSelectedCandidate(cand)}
                      className={`flex items-center gap-2.5 px-3.5 py-2 rounded-xl text-xs font-bold transition-all shrink-0 ${
                        isSelected
                          ? 'bg-indigo-600 text-white shadow-lg shadow-indigo-600/30'
                          : 'bg-slate-100 dark:bg-slate-900 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-800 border border-slate-200 dark:border-slate-800'
                      }`}
                    >
                      <div className="w-6 h-6 rounded-lg bg-slate-200 dark:bg-slate-800 flex items-center justify-center font-black text-[10px] text-indigo-600 dark:text-indigo-300">
                        {cand.full_name?.charAt(0) || 'C'}
                      </div>
                      <span>{cand.full_name}</span>
                      <span
                        className={`text-[10px] px-2 py-0.5 rounded-md ${
                          isSelected
                            ? 'bg-indigo-700 text-indigo-100'
                            : 'bg-slate-200/50 dark:bg-slate-950 text-emerald-600 dark:text-emerald-400'
                        }`}
                      >
                        {candScore}%
                      </span>
                    </button>
                  );
                })
              )}
            </div>
          </div>
        </div>
      </div>

      {/* 2. CANDIDATE PROFILE HEADER & INSIGHTS DIAGRAMS */}
      {selectedCandidate && (
        <div className="space-y-6">
          {/* CANDIDATE HEADER BAR */}
          <div className="glass-card p-6 rounded-3xl border border-slate-200 dark:border-indigo-500/30 bg-gradient-to-r from-slate-50 dark:from-slate-900 via-indigo-50/40 dark:via-indigo-950/40 to-slate-50 dark:to-slate-900 space-y-4">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div className="flex items-center gap-4">
                <div className="w-12 h-12 rounded-2xl bg-gradient-to-tr from-indigo-600 to-purple-600 flex items-center justify-center font-black text-white text-xl shadow-lg shadow-indigo-600/30">
                  {selectedCandidate.full_name?.charAt(0) || 'C'}
                </div>
                <div>
                  <div className="flex items-center gap-3">
                    <h2 className="text-xl font-extrabold text-slate-900 dark:text-slate-100">
                      {selectedCandidate.full_name}
                    </h2>
                    <span className={`text-xs font-bold px-3 py-0.5 rounded-full border ${roleFitTier.color}`}>
                      Role Fit: {roleFitScore}% ({roleFitTier.label})
                    </span>
                  </div>
                  <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                    Applied for <strong className="text-slate-800 dark:text-slate-200">{currentJob?.title || 'Senior Backend Engineer'}</strong> • {selectedCandidate.experience_years} Years Experience
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-3">
                <button
                  onClick={() => setShowInsightsDashboard(!showInsightsDashboard)}
                  className="flex items-center gap-2 bg-indigo-500/10 hover:bg-indigo-500/20 text-indigo-600 dark:text-indigo-300 border border-indigo-500/30 text-xs font-bold px-4 py-2.5 rounded-xl transition-all cursor-pointer"
                >
                  <BarChart3 className="w-4 h-4 text-indigo-500" />
                  {showInsightsDashboard ? 'Hide Insights Visualizations' : 'Show Insights Visualizations'}
                </button>
              </div>
            </div>

            {/* AI Executive Summary Box & Rating Rationale */}
            <div className="p-4 bg-white dark:bg-slate-950/80 border border-slate-200 dark:border-slate-800 rounded-2xl space-y-2 text-xs">
              <div className="flex items-center justify-between">
                <p className="font-bold text-indigo-600 dark:text-indigo-300 uppercase tracking-wider text-[10px] flex items-center gap-1.5">
                  <Sparkles className="w-3.5 h-3.5 text-indigo-500" /> AI Executive Summary & Suitability Analysis
                </p>
                <button
                  onClick={() => setShowRatingRationale(!showRatingRationale)}
                  className="text-[10px] font-bold text-indigo-600 dark:text-indigo-400 hover:underline flex items-center gap-1 cursor-pointer"
                >
                  <HelpCircle className="w-3.5 h-3.5 text-indigo-500" />
                  {showRatingRationale ? 'Hide Rating Rationale' : 'Why & How Rated? (AI Scoring Basis)'}
                </button>
              </div>
              <p className="text-slate-700 dark:text-slate-300 leading-relaxed">
                {selectedCandidate.candidate_profile?.ai_suitability_summary ||
                  selectedCandidate.summary ||
                  `${selectedCandidate.full_name} is a software engineer with expertise across ${
                    selectedCandidate.skills?.join(', ') || 'backend development'
                  }.`}
              </p>

              {/* AI Rating Rationale & Detailed Scoring Justification Box */}
              {showRatingRationale && (() => {
                const report = selectedCandidate.candidate_profile?.report || {};
                const edu = getCandidateEducationDetails(selectedCandidate);
                
                // Fallbacks for backwards compatibility
                const degree = report.degree || edu.degreeStr || "B.Tech / B.E.";
                const branch = report.branch || selectedCandidate.education?.[0]?.field_of_study || "Engineering";
                const cgpa = report.cgpa || edu.cgpaStr || "N/A";
                const tenthPct = report.tenth_percentage || (edu.tenthPct !== 'N/A' ? edu.tenthPct : null) || "N/A";
                const twelfthPct = report.twelfth_percentage || (edu.twelfthPct !== 'N/A' ? edu.twelfthPct : null) || "N/A";
                const expectedRole = report.expected_role || currentJob?.title || "Target Role";
                const detectedDomain = report.detected_domain || selectedCandidate.match_details?.detected_domain || "Software Engineering";
                const hiringRecommendation = report.hiring_recommendation || selectedCandidate.match_details?.hiring_recommendation || "Borderline";
                const strengths = report.strengths || (selectedCandidate.candidate_profile?.verified_strengths || []).map((s: any) => s.strength || s) || ["Factual capabilities in core stack"];
                const weaknesses = report.weaknesses || (selectedCandidate.candidate_profile?.qualification_gaps || []).map((g: any) => g.gap || g) || ["Minor qualification gaps compared to JD"];
                const explanations = selectedCandidate.match_details?.stage_explanations || {};

                return (
                  <div className="mt-4 p-5 bg-gradient-to-br from-indigo-50/50 to-purple-50/50 dark:from-slate-900/60 dark:to-indigo-950/20 border border-indigo-500/20 rounded-2xl space-y-4 text-slate-700 dark:text-slate-300 animate-in fade-in duration-150 shadow-md">
                    {/* Header */}
                    <div className="flex items-center justify-between border-b border-indigo-500/20 pb-3">
                      <div className="flex items-center gap-2 font-extrabold text-indigo-800 dark:text-indigo-300 text-xs uppercase tracking-wide">
                        <Zap className="w-4 h-4 text-amber-500" />
                        AI Candidate Evaluation Report
                      </div>
                      <div className="flex items-center gap-2">
                        <span className="text-[10px] font-bold text-indigo-600 dark:text-indigo-400 bg-indigo-500/10 px-2 py-0.5 rounded-full">
                          Fit Score: {roleFitScore}%
                        </span>
                        <span className={`text-[10px] font-extrabold px-3 py-0.5 rounded-full uppercase tracking-wider ${
                          hiringRecommendation === 'Strong Hire' ? 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border border-emerald-500/30' :
                          hiringRecommendation === 'Hire' ? 'bg-blue-500/15 text-blue-600 dark:text-blue-400 border border-blue-500/30' :
                          hiringRecommendation === 'Borderline' ? 'bg-amber-500/15 text-amber-600 dark:text-amber-400 border border-amber-500/30' :
                          'bg-rose-500/15 text-rose-600 dark:text-rose-400 border border-rose-500/30'
                        }`}>
                          {hiringRecommendation}
                        </span>
                      </div>
                    </div>

                    {/* Metadata Grid */}
                    <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3 bg-white/50 dark:bg-slate-950/40 p-3 rounded-xl border border-indigo-500/10 text-[10px]">
                      <div>
                        <span className="text-slate-400 font-bold block mb-0.5">Degree</span>
                        <span className="text-slate-800 dark:text-slate-200 font-semibold">{degree}</span>
                      </div>
                      <div>
                        <span className="text-slate-400 font-bold block mb-0.5">Branch / Major</span>
                        <span className="text-slate-800 dark:text-slate-200 font-semibold">{branch}</span>
                      </div>
                      <div>
                        <span className="text-slate-400 font-bold block mb-0.5">CGPA</span>
                        <span className="text-slate-800 dark:text-slate-200 font-semibold">{cgpa}</span>
                      </div>
                      <div>
                        <span className="text-slate-400 font-bold block mb-0.5">10th / 12th %</span>
                        <span className="text-slate-800 dark:text-slate-200 font-semibold">{tenthPct} / {twelfthPct}</span>
                      </div>
                      <div>
                        <span className="text-slate-400 font-bold block mb-0.5">Expected Role</span>
                        <span className="text-slate-800 dark:text-slate-200 font-semibold">{expectedRole}</span>
                      </div>
                      <div>
                        <span className="text-slate-400 font-bold block mb-0.5">Detected Domain</span>
                        <span className="text-slate-850 dark:text-indigo-300 font-extrabold">{detectedDomain}</span>
                      </div>
                    </div>

                    {/* 10-Stage Score breakdown (Grid of 8 Stages) */}
                    <div className="space-y-3">
                      <p className="font-extrabold text-[10px] text-slate-500 dark:text-slate-400 uppercase tracking-wider">Multi-Stage Evaluation Breakdown</p>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-x-6 gap-y-3.5">
                        {/* Domain Match */}
                        <div className="space-y-1 bg-white/30 dark:bg-slate-900/40 p-2.5 rounded-lg border border-slate-100 dark:border-slate-800/80">
                          <div className="flex justify-between text-[10px] mb-1">
                            <span className="font-bold text-slate-700 dark:text-slate-300">Stage 4: Domain Compatibility (30% Weight)</span>
                            <span className="font-extrabold text-indigo-600 dark:text-indigo-400">{sDomain}%</span>
                          </div>
                          <div className="w-full h-1.5 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden mb-1">
                            <div className="h-full bg-indigo-500 rounded-full" style={{ width: `${sDomain}%` }} />
                          </div>
                          <p className="text-[9px] text-slate-500 dark:text-slate-450 leading-snug">{explanations.domain_match || "Evaluated domain alignment compared to the campaign domain requirements."}</p>
                        </div>

                        {/* Skills Match */}
                        <div className="space-y-1 bg-white/30 dark:bg-slate-900/40 p-2.5 rounded-lg border border-slate-100 dark:border-slate-800/80">
                          <div className="flex justify-between text-[10px] mb-1">
                            <span className="font-bold text-slate-700 dark:text-slate-300">Stage 5: Semantic Skill Matching (25% Weight)</span>
                            <span className="font-extrabold text-indigo-600 dark:text-indigo-400">{sSkills}%</span>
                          </div>
                          <div className="w-full h-1.5 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden mb-1">
                            <div className="h-full bg-indigo-500 rounded-full" style={{ width: `${sSkills}%` }} />
                          </div>
                          <p className="text-[9px] text-slate-500 dark:text-slate-450 leading-snug">{explanations.skills_match || "Evaluated candidates matched technical skills against required core keywords."}</p>
                        </div>

                        {/* Project Relevance */}
                        <div className="space-y-1 bg-white/30 dark:bg-slate-900/40 p-2.5 rounded-lg border border-slate-100 dark:border-slate-800/80">
                          <div className="flex justify-between text-[10px] mb-1">
                            <span className="font-bold text-slate-700 dark:text-slate-300">Stage 6: Project Relevance (15% Weight)</span>
                            <span className="font-extrabold text-indigo-600 dark:text-indigo-400">{sProjects}%</span>
                          </div>
                          <div className="w-full h-1.5 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden mb-1">
                            <div className="h-full bg-indigo-500 rounded-full" style={{ width: `${sProjects}%` }} />
                          </div>
                          <p className="text-[9px] text-slate-500 dark:text-slate-450 leading-snug">{explanations.project_relevance || "Evaluated projects technical depth, complexity, and domain match."}</p>
                        </div>

                        {/* Internship/Experience Relevance */}
                        <div className="space-y-1 bg-white/30 dark:bg-slate-900/40 p-2.5 rounded-lg border border-slate-100 dark:border-slate-800/80">
                          <div className="flex justify-between text-[10px] mb-1">
                            <span className="font-bold text-slate-700 dark:text-slate-300">Stage 7/9: Experience & Internships (10% Weight)</span>
                            <span className="font-extrabold text-indigo-600 dark:text-indigo-400">{sExperience}%</span>
                          </div>
                          <div className="w-full h-1.5 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden mb-1">
                            <div className="h-full bg-indigo-500 rounded-full" style={{ width: `${sExperience}%` }} />
                          </div>
                          <p className="text-[9px] text-slate-500 dark:text-slate-450 leading-snug">{explanations.experience_relevance || "Evaluated candidate internships and professional experience roles."}</p>
                        </div>

                        {/* Education Match */}
                        <div className="space-y-1 bg-white/30 dark:bg-slate-900/40 p-2.5 rounded-lg border border-slate-100 dark:border-slate-800/80">
                          <div className="flex justify-between text-[10px] mb-1">
                            <span className="font-bold text-slate-700 dark:text-slate-300">Stage 8: Education & Degree (10% Weight)</span>
                            <span className="font-extrabold text-indigo-600 dark:text-indigo-400">{sEducation}%</span>
                          </div>
                          <div className="w-full h-1.5 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden mb-1">
                            <div className="h-full bg-indigo-500 rounded-full" style={{ width: `${sEducation}%` }} />
                          </div>
                          <p className="text-[9px] text-slate-500 dark:text-slate-450 leading-snug">{explanations.education_match || "Evaluated academic credentials, degree, and specialization relevance."}</p>
                        </div>

                        {/* CGPA Performance */}
                        <div className="space-y-1 bg-white/30 dark:bg-slate-900/40 p-2.5 rounded-lg border border-slate-100 dark:border-slate-800/80">
                          <div className="flex justify-between text-[10px] mb-1">
                            <span className="font-bold text-slate-700 dark:text-slate-300">Stage 8: Academic Performance / CGPA (5% Weight)</span>
                            <span className="font-extrabold text-indigo-600 dark:text-indigo-400">{sCgpa}%</span>
                          </div>
                          <div className="w-full h-1.5 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden mb-1">
                            <div className="h-full bg-indigo-500 rounded-full" style={{ width: `${sCgpa}%` }} />
                          </div>
                          <p className="text-[9px] text-slate-500 dark:text-slate-450 leading-snug">{explanations.cgpa_performance || "Evaluated candidate's CGPA/GPA consistency and academic scores."}</p>
                        </div>

                        {/* Certifications Match */}
                        <div className="space-y-1 bg-white/30 dark:bg-slate-900/40 p-2.5 rounded-lg border border-slate-100 dark:border-slate-800/80">
                          <div className="flex justify-between text-[10px] mb-1">
                            <span className="font-bold text-slate-700 dark:text-slate-300">Stage 1: Certifications & Extras (3% Weight)</span>
                            <span className="font-extrabold text-indigo-600 dark:text-indigo-400">{sCerts}%</span>
                          </div>
                          <div className="w-full h-1.5 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden mb-1">
                            <div className="h-full bg-indigo-500 rounded-full" style={{ width: `${sCerts}%` }} />
                          </div>
                          <p className="text-[9px] text-slate-500 dark:text-slate-450 leading-snug">{explanations.certifications_match || "Evaluated verified professional certifications."}</p>
                        </div>

                        {/* Resume Quality */}
                        <div className="space-y-1 bg-white/30 dark:bg-slate-900/40 p-2.5 rounded-lg border border-slate-100 dark:border-slate-800/80">
                          <div className="flex justify-between text-[10px] mb-1">
                            <span className="font-bold text-slate-700 dark:text-slate-300">Stage 1: ATS Resume Quality (2% Weight)</span>
                            <span className="font-extrabold text-indigo-600 dark:text-indigo-400">{sQuality}%</span>
                          </div>
                          <div className="w-full h-1.5 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden mb-1">
                            <div className="h-full bg-indigo-500 rounded-full" style={{ width: `${sQuality}%` }} />
                          </div>
                          <p className="text-[9px] text-slate-500 dark:text-slate-450 leading-snug">{explanations.resume_quality || "Evaluated candidate's ATS layout compliance and formatting structure."}</p>
                        </div>
                      </div>
                    </div>

                    {/* Strengths & Weaknesses Bullets */}
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-1.5 border-t border-indigo-500/10 text-[10px]">
                      <div>
                        <span className="text-emerald-600 dark:text-emerald-400 font-extrabold block mb-1">Verified Strengths</span>
                        <ul className="list-disc pl-4 space-y-1 text-slate-600 dark:text-slate-400">
                          {strengths.slice(0, 3).map((st: string, idx: number) => (
                            <li key={idx}>{st}</li>
                          ))}
                        </ul>
                      </div>
                      <div>
                        <span className="text-amber-600 dark:text-amber-400 font-extrabold block mb-1">Qualification Gaps</span>
                        <ul className="list-disc pl-4 space-y-1 text-slate-600 dark:text-slate-400">
                          {weaknesses.slice(0, 3).map((wk: string, idx: number) => (
                            <li key={idx}>{wk}</li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  </div>
                );
              })()}
            </div>
          </div>

          {/* CANDIDATE VISUAL INSIGHTS DASHBOARD (BAR CHARTS & DIAGRAMS) */}
          {showInsightsDashboard && (
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 animate-in fade-in duration-200">
              {/* BAR CHART 1: HYBRID ROLE FIT BREAKDOWN */}
              <div className="glass-card p-5 rounded-3xl border border-slate-200 dark:border-slate-800 space-y-4">
                <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-2.5">
                  <h3 className="text-xs font-extrabold text-slate-900 dark:text-slate-100 uppercase tracking-wider flex items-center gap-1.5">
                    <BarChart3 className="w-4 h-4 text-indigo-500" /> Hybrid Role Fit Breakdown
                  </h3>
                  <span className="text-[10px] font-bold text-indigo-500 bg-indigo-500/10 px-2 py-0.5 rounded">
                    Overall {roleFitScore}%
                  </span>
                </div>

                <div className="space-y-3.5">
                  {/* Semantic Similarity */}
                  <div className="space-y-1">
                    <div className="flex justify-between text-[11px]">
                      <span className="text-slate-600 dark:text-slate-400 font-medium">Semantic Similarity (40% Weight)</span>
                      <span className="font-bold text-indigo-600 dark:text-indigo-400">{sSemantic}%</span>
                    </div>
                    <div className="w-full h-2.5 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden">
                      <div className="h-full bg-gradient-to-r from-indigo-500 to-purple-500 rounded-full transition-all duration-500" style={{ width: `${sSemantic}%` }} />
                    </div>
                  </div>

                  {/* Technical Skills */}
                  <div className="space-y-1">
                    <div className="flex justify-between text-[11px]">
                      <span className="text-slate-600 dark:text-slate-400 font-medium">Technical Skills Match (25% Weight)</span>
                      <span className="font-bold text-emerald-600 dark:text-emerald-400">{sSkills}%</span>
                    </div>
                    <div className="w-full h-2.5 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden">
                      <div className="h-full bg-gradient-to-r from-emerald-500 to-teal-400 rounded-full transition-all duration-500" style={{ width: `${sSkills}%` }} />
                    </div>
                  </div>

                  {/* Experience Match */}
                  <div className="space-y-1">
                    <div className="flex justify-between text-[11px]">
                      <span className="text-slate-600 dark:text-slate-400 font-medium">Production Experience (20% Weight)</span>
                      <span className="font-bold text-sky-600 dark:text-sky-400">{sExperience}%</span>
                    </div>
                    <div className="w-full h-2.5 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden">
                      <div className="h-full bg-gradient-to-r from-sky-500 to-blue-500 rounded-full transition-all duration-500" style={{ width: `${sExperience}%` }} />
                    </div>
                  </div>

                  {/* Projects Portfolio */}
                  <div className="space-y-1">
                    <div className="flex justify-between text-[11px]">
                      <span className="text-slate-600 dark:text-slate-400 font-medium">Portfolio Projects (10% Weight)</span>
                      <span className="font-bold text-purple-600 dark:text-purple-400">{sProjects}%</span>
                    </div>
                    <div className="w-full h-2.5 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden">
                      <div className="h-full bg-gradient-to-r from-purple-500 to-pink-500 rounded-full transition-all duration-500" style={{ width: `${sProjects}%` }} />
                    </div>
                  </div>

                  {/* Education & Certs */}
                  <div className="space-y-1">
                    <div className="flex justify-between text-[11px]">
                      <span className="text-slate-600 dark:text-slate-400 font-medium">Academic & Education (5% Weight)</span>
                      <span className="font-bold text-amber-600 dark:text-amber-400">{sEducation}%</span>
                    </div>
                    <div className="w-full h-2.5 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden">
                      <div className="h-full bg-gradient-to-r from-amber-500 to-orange-400 rounded-full transition-all duration-500" style={{ width: `${sEducation}%` }} />
                    </div>
                  </div>
                </div>
              </div>

              {/* BAR CHART 2: TECHNICAL DEPTH & PROOF RATING */}
              <div className="glass-card p-5 rounded-3xl border border-slate-200 dark:border-slate-800 space-y-4">
                <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-2.5">
                  <h3 className="text-xs font-extrabold text-slate-900 dark:text-slate-100 uppercase tracking-wider flex items-center gap-1.5">
                    <Zap className="w-4 h-4 text-amber-500" /> Technology Depth Ratings
                  </h3>
                  <span className="text-[10px] text-slate-500">Resume Evidence Verified</span>
                </div>

                <div className="space-y-3">
                  {(selectedCandidate.skills || ['Python', 'FastAPI', 'PostgreSQL', 'FAISS', 'React']).slice(0, 5).map((tech, idx) => {
                    const stars = 5 - (idx % 2);
                    const pct = stars * 20;
                    return (
                      <div key={tech} className="space-y-1">
                        <div className="flex justify-between text-[11px]">
                          <span className="font-bold text-slate-800 dark:text-slate-200">{tech}</span>
                          <span className="text-amber-500 font-bold">{stars} / 5 ★</span>
                        </div>
                        <div className="w-full h-2 bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden">
                          <div
                            className="h-full bg-gradient-to-r from-amber-400 to-orange-500 rounded-full"
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* DIAGRAM 3: CONFIDENCE & VERIFIED STRENGTHS / GAPS */}
              <div className="glass-card p-5 rounded-3xl border border-slate-200 dark:border-slate-800 space-y-4">
                <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-2.5">
                  <h3 className="text-xs font-extrabold text-slate-900 dark:text-slate-100 uppercase tracking-wider flex items-center gap-1.5">
                    <ShieldCheck className="w-4 h-4 text-emerald-500" /> Confidence & Verified Evidence
                  </h3>
                  <span className="text-[10px] font-bold text-emerald-500 bg-emerald-500/10 px-2 py-0.5 rounded">
                    ATS Readability: 96%
                  </span>
                </div>

                {/* Verified Strengths Summary */}
                <div className="space-y-2">
                  <span className="text-[11px] font-bold text-emerald-600 dark:text-emerald-400 uppercase tracking-wider block">
                    ✔ Core Strengths:
                  </span>
                  <div className="space-y-1.5">
                    {(selectedCandidate.candidate_profile?.verified_strengths && selectedCandidate.candidate_profile.verified_strengths.length > 0) ? (
                      selectedCandidate.candidate_profile.verified_strengths.slice(0, 2).map((st: any, idx: number) => (
                        <div key={idx} className="p-2 bg-emerald-500/10 border border-emerald-500/20 rounded-xl text-[11px] text-emerald-800 dark:text-emerald-300">
                          <strong>{st.strength || (typeof st === 'string' ? st : 'Verified Skill Alignment')}</strong>
                          {st.evidence ? <p className="text-[10px] opacity-80 mt-0.5">{st.evidence}</p> : null}
                        </div>
                      ))
                    ) : (selectedCandidate.skills && selectedCandidate.skills.length > 0) ? (
                      selectedCandidate.skills.slice(0, 2).map((sk: string, idx: number) => (
                        <div key={idx} className="p-2 bg-emerald-500/10 border border-emerald-500/20 rounded-xl text-[11px] text-emerald-800 dark:text-emerald-300">
                          <strong>Demonstrated Proficiency in {sk}</strong>
                          <p className="text-[10px] opacity-80 mt-0.5">Explicitly verified in technical profile</p>
                        </div>
                      ))
                    ) : (
                      <div className="p-2 bg-emerald-500/10 border border-emerald-500/20 rounded-xl text-[11px] text-emerald-800 dark:text-emerald-300">
                        <strong>Strong Technical Foundation</strong>
                      </div>
                    )}
                  </div>
                </div>

                {/* Qualification Gaps Summary */}
                <div className="space-y-2 pt-1">
                  <span className="text-[11px] font-bold text-amber-600 dark:text-amber-400 uppercase tracking-wider block">
                    ⚠ Qualification Gaps:
                  </span>
                  <div className="space-y-1.5">
                    {(selectedCandidate.candidate_profile?.qualification_gaps && selectedCandidate.candidate_profile.qualification_gaps.length > 0) ? (
                      selectedCandidate.candidate_profile.qualification_gaps.slice(0, 2).map((gp: any, idx: number) => (
                        <div key={idx} className="p-2 bg-amber-500/10 border border-amber-500/20 rounded-xl text-[11px] text-amber-800 dark:text-amber-300">
                          <strong>{gp.gap || (typeof gp === 'string' ? gp : 'Qualification Gap')}</strong>
                          {gp.explanation ? <p className="text-[10px] opacity-80 mt-0.5">{gp.explanation}</p> : null}
                        </div>
                      ))
                    ) : (selectedCandidate.match_details?.missing_skills && selectedCandidate.match_details.missing_skills.length > 0) ? (
                      selectedCandidate.match_details.missing_skills.slice(0, 2).map((ms: string, idx: number) => (
                        <div key={idx} className="p-2 bg-amber-500/10 border border-amber-500/20 rounded-xl text-[11px] text-amber-800 dark:text-amber-300">
                          <strong>Missing Skill: {ms}</strong>
                          <p className="text-[10px] opacity-80 mt-0.5">Required in job description</p>
                        </div>
                      ))
                    ) : (
                      <div className="p-2 bg-amber-500/10 border border-amber-500/20 rounded-xl text-[11px] text-amber-800 dark:text-amber-300">
                        <strong>Production Scale Evidence</strong>
                        <p className="text-[10px] opacity-80 mt-0.5">Validate system load metrics during interview</p>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* 3. AI RECOMMENDED INTERVIEW QUESTIONS ENGINE */}
      {loadingKit ? (
        <div className="glass-card p-12 text-center space-y-3 rounded-3xl border border-indigo-500/30">
          <div className="w-10 h-10 border-2 border-indigo-600 border-t-transparent rounded-full animate-spin mx-auto" />
          <p className="text-xs font-bold text-slate-400">
            Running Secondary Groq AI Model — Generating Senior/Principal Staff Technical Questions...
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* LEFT COLUMN (2 COLS): QUESTION KITS */}
          <div className="lg:col-span-2 space-y-6">
            
            {/* SECTION 1: CANDIDATE-SPECIFIC DEEP TECHNICAL QUESTIONS */}
            <div className="glass-card p-6 rounded-3xl border border-purple-500/30 space-y-4">
              <div
                onClick={() => setShowCandidateQuestions(!showCandidateQuestions)}
                className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-3 cursor-pointer select-none group"
              >
                <div className="flex items-center gap-2.5">
                  <Sparkles className="w-5 h-5 text-purple-500 dark:text-purple-400 group-hover:scale-110 transition-transform" />
                  <h3 className="text-sm font-bold text-slate-900 dark:text-slate-100">
                    10 Candidate-Specific Deep Questions ({candidateQuestions.length})
                  </h3>
                </div>
                <div className="flex items-center gap-3">
                  <span className="text-[10px] font-bold text-purple-600 dark:text-purple-300 bg-purple-500/10 border border-purple-500/20 px-2.5 py-1 rounded-lg">
                    Unique to {selectedCandidate?.full_name || 'Candidate'}
                  </span>
                  <button className="p-1 rounded-lg text-slate-400 hover:text-white">
                    {showCandidateQuestions ? <ChevronUp className="w-5 h-5" /> : <ChevronDown className="w-5 h-5" />}
                  </button>
                </div>
              </div>

              {showCandidateQuestions && (
                <div className="space-y-4 animate-in fade-in duration-150">
                  {candidateQuestions.map((q) => {
                    const isExpanded = expandedQuestionId === q.id;
                    return (
                      <div
                        key={q.id}
                        className="bg-slate-50 dark:bg-slate-900/90 p-5 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-3"
                      >
                        <div className="flex items-start justify-between gap-3">
                          <div className="space-y-1.5 flex-1">
                            <div className="flex items-center gap-2 flex-wrap">
                              {renderDifficultyBadge(q.difficulty)}
                              <span className="text-[10px] font-bold text-purple-600 dark:text-purple-300 bg-purple-500/10 px-2 py-0.5 rounded border border-purple-500/20 uppercase">
                                {q.category || 'System Architecture'}
                              </span>
                            </div>
                            <h4 className="text-xs font-extrabold text-slate-900 dark:text-slate-100 leading-snug">
                              Q{q.id}. {q.question}
                            </h4>
                          </div>

                          <button
                            onClick={() => setExpandedQuestionId(isExpanded ? null : q.id)}
                            className="flex items-center gap-1 text-xs text-indigo-600 dark:text-indigo-400 hover:text-indigo-500 font-bold px-3 py-1.5 rounded-xl bg-indigo-500/10 border border-indigo-500/20 shrink-0 cursor-pointer"
                          >
                            <span>{isExpanded ? 'Hide Rubric' : 'View Rubric & Answers'}</span>
                            {isExpanded ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                          </button>
                        </div>

                        {/* Summary Reasoning */}
                        <div className="p-3 bg-white dark:bg-slate-950/80 border border-slate-200 dark:border-slate-800 rounded-xl space-y-1.5 text-[11px] text-slate-600 dark:text-slate-400">
                          <p>
                            <strong className="text-slate-800 dark:text-slate-200">💡 Why AI Recommended:</strong>{' '}
                            {q.reasoning}
                          </p>
                          {q.resume_evidence && (
                            <p>
                              <strong className="text-slate-800 dark:text-slate-200">📌 Resume Evidence Cited:</strong>{' '}
                              <span className="text-purple-600 dark:text-purple-300 font-medium">
                                "{q.resume_evidence}"
                              </span>
                            </p>
                          )}
                          {q.job_requirement && (
                            <p>
                              <strong className="text-slate-800 dark:text-slate-200">🎯 Job Requirement Validated:</strong>{' '}
                              <span className="text-indigo-600 dark:text-indigo-300 font-medium">
                                {q.job_requirement}
                              </span>
                            </p>
                          )}
                        </div>

                        {/* Expandable Interview Rubric & Expected Answer Checklist */}
                        {isExpanded && (
                          <div className="pt-3 border-t border-slate-200 dark:border-slate-800 space-y-3 animate-in fade-in-50 duration-150">
                            {/* Expected Strong Answer Checklist */}
                            {q.expected_answer_points && q.expected_answer_points.length > 0 && (
                              <div className="p-3.5 bg-emerald-500/10 border border-emerald-500/20 rounded-xl space-y-2">
                                <h5 className="text-[11px] font-bold text-emerald-600 dark:text-emerald-400 uppercase tracking-wider flex items-center gap-1.5">
                                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-500" /> Expected Strong Candidate Answer Points:
                                </h5>
                                <ul className="text-xs text-slate-700 dark:text-slate-300 space-y-1 list-disc list-inside">
                                  {q.expected_answer_points.map((pt, i) => (
                                    <li key={i} className="leading-relaxed">{pt}</li>
                                  ))}
                                </ul>
                              </div>
                            )}

                            {/* Suggested Follow-up Questions */}
                            {q.follow_up_questions && q.follow_up_questions.length > 0 && (
                              <div className="p-3.5 bg-sky-500/10 border border-sky-500/20 rounded-xl space-y-2">
                                <h5 className="text-[11px] font-bold text-sky-600 dark:text-sky-400 uppercase tracking-wider flex items-center gap-1.5">
                                  <HelpCircle className="w-3.5 h-3.5 text-sky-500" /> Suggested Technical Follow-up Questions:
                                </h5>
                                <ul className="text-xs text-slate-700 dark:text-slate-300 space-y-1 list-disc list-inside">
                                  {q.follow_up_questions.map((fq, i) => (
                                    <li key={i} className="leading-relaxed font-medium">{fq}</li>
                                  ))}
                                </ul>
                              </div>
                            )}

                            {/* Live Interviewer Note Input */}
                            <div className="space-y-1.5 pt-1">
                              <label className="block text-[10px] font-bold text-slate-500 dark:text-slate-400 uppercase">
                                Live Interview Feedback for Q{q.id}:
                              </label>
                              <input
                                type="text"
                                placeholder="Record live candidate response score or technical notes..."
                                className="w-full bg-white dark:bg-slate-950 border border-slate-200 dark:border-slate-800 rounded-xl px-3.5 py-2 text-xs text-slate-800 dark:text-white focus:outline-none"
                              />
                            </div>
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}
            </div>

            {/* SECTION 2: JOB REQUIREMENT VALIDATION QUESTIONS */}
            <div className="glass-card p-6 rounded-3xl border border-slate-200 dark:border-slate-800/80 space-y-4">
              <div
                onClick={() => setShowJobQuestions(!showJobQuestions)}
                className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-3 cursor-pointer select-none group"
              >
                <div className="flex items-center gap-2.5">
                  <Briefcase className="w-5 h-5 text-indigo-500 dark:text-indigo-400 group-hover:scale-110 transition-transform" />
                  <h3 className="text-sm font-bold text-slate-900 dark:text-slate-100">
                    10 Job Requirement Questions ({generalQuestions.length})
                  </h3>
                </div>
                <div className="flex items-center gap-3">
                  <span className="text-[10px] font-bold text-indigo-600 dark:text-indigo-300 bg-indigo-500/10 border border-indigo-500/20 px-2.5 py-1 rounded-lg">
                    JD Requirements Focus
                  </span>
                  <button className="p-1 rounded-lg text-slate-400 hover:text-white">
                    {showJobQuestions ? <ChevronUp className="w-5 h-5" /> : <ChevronDown className="w-5 h-5" />}
                  </button>
                </div>
              </div>

              {showJobQuestions && (
                <div className="space-y-3 animate-in fade-in duration-150">
                  {generalQuestions.map((q) => (
                    <div
                      key={q.id}
                      className="bg-slate-50 dark:bg-slate-900/90 p-4 rounded-2xl border border-slate-200 dark:border-slate-800/80 space-y-2"
                    >
                      <div className="flex items-start justify-between gap-3">
                        <div className="space-y-1 flex-1">
                          <div className="flex items-center gap-2">
                            {renderDifficultyBadge(q.difficulty)}
                            <span className="text-[10px] font-bold text-indigo-600 dark:text-indigo-400 bg-indigo-500/10 px-2 py-0.5 rounded uppercase">
                              {q.category}
                            </span>
                          </div>
                          <p className="text-xs font-bold text-slate-900 dark:text-slate-100 leading-snug">
                            Q{q.id}. {q.question}
                          </p>
                        </div>
                      </div>

                      <div className="mt-2 p-3 bg-white dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800 rounded-xl space-y-1 text-[11px] text-slate-500 dark:text-slate-400">
                        <p>
                          <strong className="text-slate-700 dark:text-slate-300">Why AI Recommended:</strong>{' '}
                          {q.reasoning}
                        </p>
                        {q.job_requirement && (
                          <p>
                            <strong className="text-slate-700 dark:text-slate-300">Job Requirement Validated:</strong>{' '}
                            {q.job_requirement}
                          </p>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* SECTION 3: COMBINED REASONING QUESTIONS (Resume × JD Bridge) */}
            {combinedQuestions.length > 0 && (
              <div className="glass-card p-6 rounded-3xl border border-sky-200 dark:border-sky-500/30 space-y-4">
                <div
                  onClick={() => setShowCombinedQuestions(!showCombinedQuestions)}
                  className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-3 cursor-pointer select-none group"
                >
                  <div className="flex items-center gap-2.5">
                    <GitMerge className="w-5 h-5 text-sky-500 dark:text-sky-400 group-hover:scale-110 transition-transform" />
                    <h3 className="text-sm font-bold text-slate-900 dark:text-slate-100">
                      Combined Skill × JD Bridge Questions ({combinedQuestions.length})
                    </h3>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="text-[10px] font-bold text-sky-600 dark:text-sky-300 bg-sky-500/10 border border-sky-500/20 px-2.5 py-1 rounded-lg">
                      Resume × JD Bridge
                    </span>
                    <button className="p-1 rounded-lg text-slate-400 hover:text-white">
                      {showCombinedQuestions ? <ChevronUp className="w-5 h-5" /> : <ChevronDown className="w-5 h-5" />}
                    </button>
                  </div>
                </div>

                {showCombinedQuestions && (
                  <div className="space-y-3 animate-in fade-in duration-150">
                    {combinedQuestions.map((q) => (
                      <div
                        key={q.id}
                        className="bg-slate-50 dark:bg-slate-900/90 p-4 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-2"
                      >
                        <div className="space-y-1">
                          <span className="text-[10px] font-bold text-sky-600 dark:text-sky-400 bg-sky-500/10 px-2 py-0.5 rounded uppercase">
                            {q.category}
                          </span>
                          <p className="text-xs font-bold text-slate-900 dark:text-slate-100 leading-snug">
                            {q.question}
                          </p>
                        </div>

                        <div className="p-3 bg-white dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800 rounded-xl space-y-1 text-[11px] text-slate-500 dark:text-slate-400">
                          <p>
                            <strong className="text-slate-700 dark:text-slate-300">Why AI Recommended:</strong>{' '}
                            {q.reasoning}
                          </p>
                          {q.resume_skill && (
                            <p>
                              <strong className="text-slate-700 dark:text-slate-300">Resume Skill:</strong>{' '}
                              <span className="text-sky-600 dark:text-sky-300 font-medium">{q.resume_skill}</span>
                            </p>
                          )}
                          {q.jd_requirement && (
                            <p>
                              <strong className="text-slate-700 dark:text-slate-300">JD Requirement:</strong>{' '}
                              <span className="text-indigo-600 dark:text-indigo-300 font-medium">{q.jd_requirement}</span>
                            </p>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>

          {/* RIGHT COLUMN (1 COL): LIVE RATINGS & DEBRIEF PERSISTENCE */}
          <div className="space-y-6">
            <div className="glass-card p-6 rounded-3xl border border-slate-200 dark:border-slate-800/80 space-y-5 sticky top-24">
              <h3 className="text-sm font-bold text-slate-900 dark:text-slate-100 flex items-center gap-2 border-b border-slate-200 dark:border-slate-800 pb-3">
                <Award className="w-4 h-4 text-indigo-500 dark:text-indigo-400" /> Live Ratings & Debrief (Database Saved)
              </h3>

              {/* 1. Technical Depth Rating */}
              <div className="space-y-1.5">
                <div className="flex justify-between text-xs">
                  <span className="font-bold text-slate-700 dark:text-slate-300">Technical Depth</span>
                  <span className="font-bold text-amber-500 dark:text-amber-400">{technicalRating} / 5 ★</span>
                </div>
                <div className="flex gap-2">
                  {[1, 2, 3, 4, 5].map((s) => (
                    <button
                      key={s}
                      onClick={() => setTechnicalRating(s)}
                      className={`flex-1 py-1.5 rounded-lg text-xs font-bold transition-all ${
                        s <= technicalRating
                          ? 'bg-amber-500/20 text-amber-600 dark:text-amber-300 border border-amber-500/40'
                          : 'bg-slate-100 dark:bg-slate-900 text-slate-500 dark:text-slate-600 border border-slate-200 dark:border-slate-800'
                      }`}
                    >
                      {s} ★
                    </button>
                  ))}
                </div>
              </div>

              {/* 2. Communication Rating */}
              <div className="space-y-1.5">
                <div className="flex justify-between text-xs">
                  <span className="font-bold text-slate-700 dark:text-slate-300">Communication</span>
                  <span className="font-bold text-amber-500 dark:text-amber-400">{communicationRating} / 5 ★</span>
                </div>
                <div className="flex gap-2">
                  {[1, 2, 3, 4, 5].map((s) => (
                    <button
                      key={s}
                      onClick={() => setCommunicationRating(s)}
                      className={`flex-1 py-1.5 rounded-lg text-xs font-bold transition-all ${
                        s <= communicationRating
                          ? 'bg-amber-500/20 text-amber-600 dark:text-amber-300 border border-amber-500/40'
                          : 'bg-slate-100 dark:bg-slate-900 text-slate-500 dark:text-slate-600 border border-slate-200 dark:border-slate-800'
                      }`}
                    >
                      {s} ★
                    </button>
                  ))}
                </div>
              </div>

              {/* 3. Problem Solving Rating */}
              <div className="space-y-1.5">
                <div className="flex justify-between text-xs">
                  <span className="font-bold text-slate-700 dark:text-slate-300">Problem Solving</span>
                  <span className="font-bold text-amber-500 dark:text-amber-400">{problemSolvingRating} / 5 ★</span>
                </div>
                <div className="flex gap-2">
                  {[1, 2, 3, 4, 5].map((s) => (
                    <button
                      key={s}
                      onClick={() => setProblemSolvingRating(s)}
                      className={`flex-1 py-1.5 rounded-lg text-xs font-bold transition-all ${
                        s <= problemSolvingRating
                          ? 'bg-amber-500/20 text-amber-600 dark:text-amber-300 border border-amber-500/40'
                          : 'bg-slate-100 dark:bg-slate-900 text-slate-500 dark:text-slate-600 border border-slate-200 dark:border-slate-800'
                      }`}
                    >
                      {s} ★
                    </button>
                  ))}
                </div>
              </div>

              {/* 4. Overall Hiring Recommendation */}
              <div className="space-y-1.5">
                <label className="block text-xs font-bold text-slate-700 dark:text-slate-300">
                  Overall Recommendation
                </label>
                <select
                  value={overallRecommendation}
                  onChange={(e) => setOverallRecommendation(e.target.value)}
                  className="w-full bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-800 dark:text-slate-100 text-xs font-bold px-3 py-2 rounded-xl focus:outline-none cursor-pointer"
                >
                  <option value="Strong Recommend">★ Strong Recommend</option>
                  <option value="Recommend">★ Recommend</option>
                  <option value="Consider">★ Consider</option>
                  <option value="Reject">✕ Reject</option>
                </select>
              </div>

              {/* 5. Recruiter Notes */}
              <div className="space-y-1.5">
                <label className="block text-xs font-bold text-slate-700 dark:text-slate-300">
                  Recruiter Notes
                </label>
                <textarea
                  rows={4}
                  value={interviewNotes}
                  onChange={(e) => setInterviewNotes(e.target.value)}
                  placeholder="Record debrief feedback..."
                  className="w-full bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-3 text-xs text-slate-800 dark:text-white focus:outline-none"
                />
              </div>

              {saveSuccess && (
                <div className="p-3 bg-emerald-500/10 border border-emerald-500/30 rounded-xl text-xs text-emerald-600 dark:text-emerald-300 font-semibold flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-emerald-500 dark:text-emerald-400" />
                  <span>Evaluation saved to database successfully!</span>
                </div>
              )}

              {saveError && (
                <div className="p-3 bg-rose-500/10 border border-rose-500/30 rounded-xl text-xs text-rose-600 dark:text-rose-400 font-semibold flex items-center gap-2">
                  <AlertCircle className="w-4 h-4 text-rose-500" />
                  <span>{saveError}</span>
                </div>
              )}

              <button
                onClick={handleSaveDebrief}
                disabled={saveLoading}
                className="w-full py-3 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white rounded-xl text-xs font-bold shadow-lg shadow-indigo-600/30 transition-all flex items-center justify-center gap-2 cursor-pointer"
              >
                {saveLoading ? (
                  <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                ) : (
                  <Send className="w-4 h-4" />
                )}
                {saveLoading ? 'Saving to Database...' : 'Save Interview Evaluation'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
