import React, { useEffect, useState } from 'react';
import { Plus, MapPin, IndianRupee, Award, Sliders, X, Trash2, Edit3, Sparkles, AlertCircle } from 'lucide-react';
import { apiClient, type JobCampaign } from '../api/client';

export const CampaignsPage: React.FC = () => {
  const [jobs, setJobs] = useState<JobCampaign[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [showModal, setShowModal] = useState<boolean>(false);
  const [editingCampaign, setEditingCampaign] = useState<JobCampaign | null>(null);
  const [campaignToDelete, setCampaignToDelete] = useState<JobCampaign | null>(null);
  const [isDeleting, setIsDeleting] = useState<boolean>(false);
  const [isSaving, setIsSaving] = useState<boolean>(false);
  const [saveError, setSaveError] = useState<string | null>(null);

  // Form State Hooks
  const [title, setTitle] = useState<string>('');
  const [company, setCompany] = useState<string>('HireSense AI India');
  const [department, setDepartment] = useState<string>('Engineering');
  const [experienceYears, setExperienceYears] = useState<number>(3);
  const [minCgpa, setMinCgpa] = useState<number>(7.0);
  const [requiredSkills, setRequiredSkills] = useState<string>('Python, FastAPI, PostgreSQL');
  const [preferredSkills, setPreferredSkills] = useState<string>('Docker, Qdrant');
  const [location, setLocation] = useState<string>('Bengaluru / Remote');
  const [salary, setSalary] = useState<string>('₹12,00,000 - ₹18,00,000 LPA');
  const [description, setDescription] = useState<string>('');
  const [skillWeight, setSkillWeight] = useState<number>(0.4);
  const [expWeight, setExpWeight] = useState<number>(0.3);
  const [eduWeight, setEduWeight] = useState<number>(0.1);
  const [projectWeight, setProjectWeight] = useState<number>(0.2);
  const [isGeneratingJD, setIsGeneratingJD] = useState<boolean>(false);

  const fetchJobs = async () => {
    try {
      const res = await apiClient.get<JobCampaign[]>('/jobs/');
      setJobs(res.data);
    } catch (err) {
      console.error('Failed to fetch jobs:', err);
    } finally {
      setLoading(false);
    }

  };

  useEffect(() => {
    fetchJobs();
  }, []);

  const handleOpenCreateModal = () => {
    setEditingCampaign(null);
    setTitle('');
    setCompany('HireSense AI India');
    setDepartment('Engineering');
    setExperienceYears(3);
    setRequiredSkills('Python, FastAPI, PostgreSQL');
    setLocation('Bengaluru / Remote');
    setSalary('₹12,00,000 - ₹18,00,000 LPA');
    setDescription('');
    setSkillWeight(0.4);
    setExpWeight(0.3);
    setSaveError(null);
    setShowModal(true);
  };

  const handleOpenEditModal = (job: JobCampaign) => {
    setEditingCampaign(job);
    setTitle(job.title);
    setCompany(job.company);
    setDepartment(job.department || 'Engineering');
    setExperienceYears(job.experience_years);
    setRequiredSkills(job.required_skills?.join(', ') || '');
    setLocation(job.location || 'Bengaluru / Remote');
    setSalary(job.salary || '₹12,00,000 - ₹18,00,000 LPA');
    setDescription(job.description || '');
    if (job.custom_weightage) {
      setSkillWeight(job.custom_weightage.skills ?? 0.4);
      setExpWeight(job.custom_weightage.experience ?? 0.3);
    }
    setSaveError(null);
    setShowModal(true);
  };

  const handleCloseModal = () => {
    setShowModal(false);
    setEditingCampaign(null);
    setSaveError(null);
  };

  const handleSaveCampaign = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSaving(true);
    setSaveError(null);

    const jobTitle = title.trim() || 'Senior Backend Engineer';
    const finalDescription = description.trim() || `${jobTitle} position at ${company}. Required skills: ${requiredSkills}. Location: ${location}. Package: ${salary}.`;

    try {
      const payload = {
        title: jobTitle,
        company: company.trim() || 'HireSense AI India',
        department: department.trim() || 'Engineering',
        experience_years: Math.round(Number(experienceYears) || 0),
        min_cgpa: Number(minCgpa) || 0,
        required_skills: requiredSkills.split(',').map(s => s.trim()).filter(Boolean),
        preferred_skills: preferredSkills.split(',').map(s => s.trim()).filter(Boolean),
        location: location.trim() || 'Bengaluru / Remote',
        salary: salary.trim() || '₹12,00,000 - ₹18,00,000 LPA',
        description: finalDescription,
        custom_weightage: {
          skills: skillWeight,
          experience: expWeight,
          education: eduWeight,
          projects: projectWeight,
        },
      };

      if (editingCampaign) {
        await apiClient.put(`/jobs/${editingCampaign.id}`, payload);
      } else {
        await apiClient.post('/jobs/', payload);
      }
      
      handleCloseModal();
      await fetchJobs();
    } catch (err: any) {
      console.error('Failed to save job campaign:', err);
      const errMsg = err?.response?.data?.detail || err?.message || 'Failed to save job campaign. Please try again.';
      setSaveError(typeof errMsg === 'string' ? errMsg : JSON.stringify(errMsg));
    } finally {
      setIsSaving(false);
    }
  };


  const handleGenerateJD = async () => {
    setIsGeneratingJD(true);
    try {
      const res = await apiClient.post('/jobs/generate-jd', {
        title: title || 'Senior Backend Engineer',
        company: company || 'HireSense AI India',
        department: department || 'Engineering',
        experience_years: Number(experienceYears),
        location: location || 'Bengaluru / Remote',
        salary: salary || '₹12,00,000 - ₹18,00,000 LPA',
        required_skills: requiredSkills.split(',').map(s => s.trim()).filter(Boolean),
        preferred_skills: preferredSkills.split(',').map(s => s.trim()).filter(Boolean)
      });
      if (res.data?.description) {
        setDescription(res.data.description);
      }
    } catch (err) {
      console.error('Failed to generate Job Description:', err);
    } finally {
      setIsGeneratingJD(false);
    }
  };

  const handleConfirmDeleteCampaign = async () => {
    if (!campaignToDelete) return;
    setIsDeleting(true);
    try {
      await apiClient.delete(`/jobs/${campaignToDelete.id}`);
      setJobs(prev => prev.filter(j => j.id !== campaignToDelete.id));
      setCampaignToDelete(null);
    } catch (err) {
      console.error('Failed to delete campaign:', err);
    } finally {
      setIsDeleting(false);
    }
  };

  return (
    <div className="space-y-6 pb-12">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-slate-100">Hiring Campaigns</h1>
          <p className="text-xs text-slate-550 dark:text-slate-400 mt-0.5">Manage job openings, required skills, INR salary ranges, and custom AI ranking weights</p>
        </div>

        <button
          onClick={handleOpenCreateModal}
          className="flex items-center gap-2 bg-indigo-600 hover:bg-indigo-500 text-white px-4 py-2.5 rounded-xl text-xs font-semibold shadow-lg shadow-indigo-600/30 transition-all"
        >
          <Plus className="w-4 h-4" />
          Create Campaign
        </button>
      </div>

      {/* Campaigns Grid */}
      {loading ? (
        <div className="text-center py-12 text-slate-500 text-sm">Loading campaigns...</div>
      ) : jobs.length === 0 ? (
        <div className="glass-card p-12 text-center rounded-3xl border border-dashed border-slate-200 dark:border-slate-800 space-y-4">
          <div className="w-12 h-12 rounded-2xl bg-indigo-500/10 text-indigo-500 flex items-center justify-center mx-auto">
            <Plus className="w-6 h-6" />
          </div>
          <div className="max-w-md mx-auto space-y-1">
            <h3 className="text-base font-bold text-slate-900 dark:text-slate-100">No Hiring Campaigns Yet</h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">Create your first campaign to define job requirements, candidate experience levels, and custom AI evaluation weights.</p>
          </div>
          <button
            onClick={handleOpenCreateModal}
            className="px-5 py-2.5 bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl text-xs font-semibold shadow-lg shadow-indigo-600/30 transition-all inline-flex items-center gap-2"
          >
            <Plus className="w-4 h-4" />
            Create Campaign
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {jobs.map((job) => (
            <div key={job.id} className="glass-card glass-card-hover p-6 rounded-3xl flex flex-col justify-between relative group">
              <div>
                <div className="flex items-center justify-between mb-3">
                  <span className="text-[10px] font-bold bg-indigo-50 dark:bg-indigo-500/20 text-indigo-650 dark:text-indigo-300 px-2.5 py-1 rounded-md border border-indigo-200 dark:border-indigo-500/30">
                    {job.department || 'Engineering'}
                  </span>
                  
                  <div className="flex items-center gap-2">
                    <span className="text-xs text-slate-500">ID: #{job.id}</span>

                    {/* Edit Campaign Button */}
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        handleOpenEditModal(job);
                      }}
                      className="p-1.5 text-indigo-650 dark:text-indigo-400 hover:text-white bg-indigo-500/10 hover:bg-indigo-500/30 border border-indigo-500/20 rounded-lg transition-all"
                      title="Edit Campaign"
                    >
                      <Edit3 className="w-3.5 h-3.5" />
                    </button>

                    {/* Small Delete Campaign Button */}
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        setCampaignToDelete(job);
                      }}
                      className="p-1.5 text-rose-650 dark:text-rose-400 hover:text-white bg-rose-500/10 hover:bg-rose-500/30 border border-rose-500/20 rounded-lg transition-all"
                      title="Delete Campaign"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>

                <h3 className="text-lg font-bold text-slate-900 dark:text-slate-100 mb-1">{job.title}</h3>
                <p className="text-xs text-slate-500 dark:text-slate-400 mb-4">{job.company}</p>

                <div className="space-y-2 text-xs text-slate-600 dark:text-slate-300 mb-4">
                  <div className="flex items-center gap-2">
                    <Award className="w-4 h-4 text-indigo-500 dark:text-indigo-400" />
                    <span>Min. Experience: <strong className="text-slate-800 dark:text-white">{job.experience_years} years</strong></span>
                  </div>
                  <div className="flex items-center gap-2">
                    <MapPin className="w-4 h-4 text-sky-500 dark:text-sky-400" />
                    <span>{job.location || 'Bengaluru / Remote'}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <IndianRupee className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
                    <span className="font-semibold text-emerald-600 dark:text-emerald-400">{job.salary || '₹12,00,000 - ₹18,00,000 LPA'}</span>
                  </div>
                </div>

                {/* Required Skills Badges */}
                <div className="mb-4">
                  <p className="text-[11px] font-semibold text-slate-500 dark:text-slate-400 mb-1.5">Required Skills:</p>
                  <div className="flex flex-wrap gap-1.5">
                    {job.required_skills?.map((sk, idx) => (
                      <span key={idx} className="text-[11px] bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-650 dark:text-slate-300 px-2 py-0.5 rounded-lg">
                        {sk}
                      </span>
                    ))}
                  </div>
                </div>
              </div>

              <div className="pt-4 border-t border-slate-200 dark:border-slate-800/80 flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-500 dark:text-slate-400">Status: <strong className="text-emerald-600 dark:text-emerald-400">Active</strong></span>
                <a href="/candidates" className="text-xs font-semibold text-indigo-650 dark:text-indigo-400 hover:underline">
                  Manage Resumes ➔
                </a>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* CONFIRM DELETE CAMPAIGN POPUP MODAL */}
      {campaignToDelete && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 dark:bg-black/85 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-md glass-card p-6 rounded-3xl border border-rose-500/40 shadow-2xl space-y-4 animate-in zoom-in-95 duration-150">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-rose-500/10 border border-rose-500/30 flex items-center justify-center text-rose-500 dark:text-rose-400">
                <Trash2 className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-base font-bold text-slate-900 dark:text-slate-100">Delete Hiring Campaign?</h3>
                <p className="text-xs text-slate-500 dark:text-slate-400">Campaign: <strong className="text-slate-700 dark:text-slate-200">{campaignToDelete.title}</strong></p>
              </div>
            </div>

            <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed bg-slate-50 dark:bg-slate-955 p-3.5 rounded-2xl border border-slate-200 dark:border-slate-800">
              Are you sure you want to delete this hiring campaign? This will permanently delete the campaign record and remove all associated candidate data.
            </p>

            <div className="flex items-center justify-end gap-3 pt-2">
              <button
                onClick={() => setCampaignToDelete(null)}
                className="px-4 py-2 bg-slate-100 hover:bg-slate-200 text-slate-700 dark:bg-slate-900 dark:hover:bg-slate-800 dark:text-slate-300 rounded-xl text-xs font-bold border border-slate-200 dark:border-slate-800 transition-all"
              >
                Cancel
              </button>
              <button
                onClick={handleConfirmDeleteCampaign}
                disabled={isDeleting}
                className="px-4 py-2 bg-rose-650 hover:bg-rose-550 dark:bg-rose-600 dark:hover:bg-rose-500 text-white rounded-xl text-xs font-bold shadow-lg shadow-rose-600/30 transition-all disabled:opacity-50"
              >
                {isDeleting ? 'Deleting...' : 'Delete Campaign'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Create / Edit Job Campaign Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 dark:bg-black/70 backdrop-blur-md flex items-center justify-center p-4 overflow-y-auto">
          <div className="glass-card w-full max-w-2xl p-6 rounded-3xl border border-slate-200 dark:border-slate-800 shadow-2xl relative animate-in fade-in zoom-in duration-200">
            <button
              onClick={handleCloseModal}
              className="absolute top-5 right-5 p-1 text-slate-500 hover:text-slate-950 dark:text-slate-400 dark:hover:text-white rounded-lg"
            >
              <X className="w-5 h-5" />
            </button>

            <div className="mb-4">
              <h2 className="text-xl font-bold text-slate-900 dark:text-slate-100 mb-0.5">
                {editingCampaign ? 'Edit Hiring Campaign' : 'Create Hiring Campaign'}
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">Specify candidate requirements, INR salary package, and AI evaluation weights</p>
            </div>

            {saveError && (
              <div className="mb-4 p-3 bg-rose-500/10 border border-rose-500/30 rounded-xl flex items-center gap-2 text-xs text-rose-600 dark:text-rose-400">
                <AlertCircle className="w-4 h-4 shrink-0" />
                <span>{saveError}</span>
              </div>
            )}

            <form onSubmit={handleSaveCampaign} className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">Job Title</label>
                  <input
                    type="text"
                    required
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    placeholder="Senior Backend Engineer"
                    className="w-full bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl px-3.5 py-2 text-xs text-slate-850 dark:text-white focus:outline-none focus:border-indigo-500"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">Company</label>
                  <input
                    type="text"
                    required
                    value={company}
                    onChange={(e) => setCompany(e.target.value)}
                    className="w-full bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl px-3.5 py-2 text-xs text-slate-850 dark:text-white focus:outline-none focus:border-indigo-500"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">Department</label>
                  <input
                    type="text"
                    value={department}
                    onChange={(e) => setDepartment(e.target.value)}
                    className="w-full bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl px-3.5 py-2 text-xs text-slate-850 dark:text-white focus:outline-none focus:border-indigo-500"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">Min. Experience (Years)</label>
                  <input
                    type="number"
                    value={experienceYears}
                    onChange={(e) => setExperienceYears(Number(e.target.value))}
                    className="w-full bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl px-3.5 py-2 text-xs text-slate-850 dark:text-white focus:outline-none focus:border-indigo-500"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">Salary Package (LPA / ₹)</label>
                  <input
                    type="text"
                    required
                    value={salary}
                    onChange={(e) => setSalary(e.target.value)}
                    placeholder="₹12,00,000 - ₹18,00,000 LPA"
                    className="w-full bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl px-3.5 py-2 text-xs text-slate-850 dark:text-white focus:outline-none focus:border-indigo-500"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">Location</label>
                  <input
                    type="text"
                    value={location}
                    onChange={(e) => setLocation(e.target.value)}
                    placeholder="Bengaluru / Remote"
                    className="w-full bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl px-3.5 py-2 text-xs text-slate-850 dark:text-white focus:outline-none focus:border-indigo-500"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">Required Skills (Comma separated)</label>
                <input
                  type="text"
                  required
                  value={requiredSkills}
                  onChange={(e) => setRequiredSkills(e.target.value)}
                  placeholder="Python, FastAPI, PostgreSQL"
                  className="w-full bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl px-3.5 py-2 text-xs text-slate-850 dark:text-white focus:outline-none focus:border-indigo-500"
                />
              </div>

              {/* Job Description Text Area & Auto-Generate Button */}
              <div className="space-y-1">
                <div className="flex items-center justify-between">
                  <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300">Job Description (JD)</label>
                  <button
                    type="button"
                    onClick={handleGenerateJD}
                    disabled={isGeneratingJD}
                    className="flex items-center gap-1 text-[11px] font-bold text-indigo-650 dark:text-indigo-400 hover:text-indigo-550 transition-colors disabled:opacity-50"
                  >
                    <Sparkles className="w-3.5 h-3.5" />
                    {isGeneratingJD ? 'Generating JD with AI...' : 'Auto-Generate JD'}
                  </button>
                </div>
                <textarea
                  rows={4}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Enter detailed job description here, or click Auto-Generate JD to create one based on form inputs..."
                  className="w-full bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl px-3.5 py-2.5 text-xs text-slate-750 dark:text-slate-205 focus:outline-none focus:border-indigo-500 font-sans leading-relaxed"
                />
              </div>

              {/* AI Custom Weightage Sliders */}
              <div className="p-4 bg-slate-100 dark:bg-slate-900/80 border border-slate-200 dark:border-slate-800 rounded-2xl space-y-3">
                <div className="flex items-center gap-2 text-xs font-bold text-indigo-600 dark:text-indigo-400">
                  <Sliders className="w-4 h-4" />
                  <span>Custom AI Ranking Weights</span>
                </div>

                <div className="grid grid-cols-2 gap-4 text-xs">
                  <div>
                    <div className="flex justify-between text-[11px] text-slate-500 dark:text-slate-400 mb-1">
                      <span>Skill Match:</span>
                      <span className="font-bold text-slate-850 dark:text-white">{Math.round(skillWeight * 100)}%</span>
                    </div>
                    <input
                      type="range" min="0" max="1" step="0.05"
                      value={skillWeight} onChange={(e) => setSkillWeight(Number(e.target.value))}
                      className="w-full accent-indigo-500"
                    />
                  </div>

                  <div>
                    <div className="flex justify-between text-[11px] text-slate-500 dark:text-slate-400 mb-1">
                      <span>Experience:</span>
                      <span className="font-bold text-slate-850 dark:text-white">{Math.round(expWeight * 100)}%</span>
                    </div>
                    <input
                      type="range" min="0" max="1" step="0.05"
                      value={expWeight} onChange={(e) => setExpWeight(Number(e.target.value))}
                      className="w-full accent-indigo-500"
                    />
                  </div>
                </div>
              </div>

              <div className="flex justify-end gap-3 pt-2">
                <button
                  type="button" onClick={handleCloseModal}
                  className="px-4 py-2 bg-slate-100 hover:bg-slate-200 text-slate-650 dark:bg-slate-900 dark:hover:bg-slate-800 dark:text-slate-400 text-xs font-semibold rounded-xl"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isSaving}
                  className="px-5 py-2 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold rounded-xl shadow-lg shadow-indigo-600/30 disabled:opacity-50 transition-all flex items-center gap-2"
                >
                  {isSaving ? 'Saving Campaign...' : 'Save Campaign'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
