import axios from 'axios';

const API_BASE_URL = '/api/v1';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Interceptor to attach Auth JWT Bearer token automatically
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('hiresense_token');
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Interceptor for 401 Unauthorized handling
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('hiresense_token');
      localStorage.removeItem('hiresense_user');
      window.dispatchEvent(new CustomEvent('hiresense_unauthorized'));
    }
    return Promise.reject(error);
  }
);

export interface UserProfile {
  id: number;
  email: string;
  full_name: string;
  organization?: string;
  is_active: boolean;
}

export interface JobCampaign {
  id: number;
  title: string;
  company: string;
  department?: string;
  experience_years: number;
  min_cgpa?: number;
  required_skills: string[];
  preferred_skills?: string[];
  education_requirements?: string;
  location?: string;
  salary?: string;
  employment_type?: string;
  custom_weightage?: Record<string, number>;
  description?: string;
  created_at?: string;
}

export interface Candidate {
  id: number;
  campaign_id: number;
  full_name: string;
  email: string;
  phone?: string;
  linkedin?: string;
  github?: string;
  portfolio?: string;
  skills: string[];
  categorized_skills?: Record<string, string[]>;
  experience_years: number;
  experience?: Array<{ role?: string; company?: string; years?: number; description?: string }>;
  education?: any;
  projects?: Array<{ title?: string; name?: string; description?: string; technologies?: string[]; impact?: string; github?: string; link?: string }>;
  certifications?: string[];
  summary?: string;
  raw_text?: string;
  cgpa?: number;
  score: number;
  status: string;
  ats_stage?: string;
  processing_stage?: string;
  timeline_events?: Array<{ event: string; timestamp: string; details: string }>;
  notes?: Array<{ id: string; text: string; author: string; date: string }>;
  comments?: Array<{ id: string; text: string; author: string; date: string }>;
  technology_depth?: Array<{ tech: string; stars: number; reasoning: string }>;
  resume_quality?: { score: number; ats_score: number; suggestions: string[]; strengths: string[] };
  candidate_profile?: {
    professional_summary: string;
    hiring_probability: number;
    candidate_category: string;
    ai_suitability_summary?: string;
    verified_strengths?: Array<{ strength: string; evidence?: string }>;
    qualification_gaps?: Array<{ gap: string; explanation?: string }>;
  };
  match_details?: {
    matching_skills?: string[];
    missing_skills?: string[];
    hybrid_score_breakdown?: {
      semantic_similarity_weighted?: number;
      skills_overlap_weighted?: number;
      experience_weighted?: number;
      education_weighted?: number;
      overall_hybrid_score?: number;
      skills_match_score?: number;
      experience_match_score?: number;
      education_match_score?: number;
      projects_match_score?: number;
      semantic_similarity_score?: number;
      weights_applied?: {
        semantic: number;
        skills: number;
        experience: number;
        projects: number;
        education: number;
      };
      independent_breakdown?: Record<string, number>;
    };
  };
  resume_file_path?: string;
}

export interface DashboardMetrics {
  funnel: {
    total: number;
    screened: number;
    shortlisted: number;
    interview: number;
    offered: number;
    hired: number;
  };
  skills: Array<{ skill: string; count: number }>;
  top_skills?: Array<{ skill: string; count: number }>;
  colleges: Array<{ college: string; count: number }>;
  cgpa: {
    average_cgpa: number;
  };
  experience: Record<string, number>;
  campaigns: Array<{ id: number; title: string; candidate_count: number }>;
  processing_status: {
    pending: number;
    processing: number;
    completed: number;
    failed: number;
  };
  activity: string[];
  insights: string[];
}

export interface InterviewEvaluation {
  id?: number;
  candidate_id: number;
  campaign_id: number;
  technical_rating: number;
  communication_rating: number;
  problem_solving_rating: number;
  overall_recommendation: string;
  recruiter_notes?: string;
  question_ratings?: Record<string, any>;
  created_at?: string;
  updated_at?: string;
}

export const saveInterviewEvaluation = async (evaluation: InterviewEvaluation): Promise<InterviewEvaluation> => {
  const res = await apiClient.post<InterviewEvaluation>('/interviews/evaluation', evaluation);
  return res.data;
};

export const getInterviewEvaluation = async (candidateId: number, campaignId: number): Promise<InterviewEvaluation | null> => {
  const res = await apiClient.get<InterviewEvaluation | null>(`/interviews/evaluation?candidate_id=${candidateId}&campaign_id=${campaignId}`);
  return res.data;
};

