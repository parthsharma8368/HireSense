import React, { useState } from 'react';
import { Clock, ChevronRight, Users } from 'lucide-react';
import { type Candidate, type JobCampaign } from '../../api/client';

interface ATSWorkflowBoardProps {
  candidates: Candidate[];
  jobs: JobCampaign[];
  onOpenCandidateWorkspace: (candidate: Candidate) => void;
  onMoveCandidateStage: (candidateId: number, newStage: string) => void;
}

const PIPELINE_STAGES = [
  'Applied',
  'Resume Uploaded',
  'AI Screening',
  'Shortlisted',
  'Technical Interview',
  'Hiring Manager Interview',
  'HR Interview',
  'Offer Extended',
  'Hired',
  'Rejected',
];

// Stage metadata: color token + accent for header bar
const STAGE_META: Record<string, { badge: string; bar: string; dot: string }> = {
  Applied: {
    badge: 'bg-slate-100 dark:bg-slate-900/60 text-slate-600 dark:text-slate-300 border-slate-300 dark:border-slate-700',
    bar: 'bg-slate-400',
    dot: 'bg-slate-400',
  },
  'Resume Uploaded': {
    badge: 'bg-sky-500/10 text-sky-600 dark:text-sky-300 border-sky-500/30',
    bar: 'bg-sky-500',
    dot: 'bg-sky-500',
  },
  'AI Screening': {
    badge: 'bg-purple-500/10 text-purple-600 dark:text-purple-300 border-purple-500/30',
    bar: 'bg-purple-500',
    dot: 'bg-purple-500',
  },
  Shortlisted: {
    badge: 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-300 border-emerald-500/30',
    bar: 'bg-emerald-500',
    dot: 'bg-emerald-500',
  },
  'Technical Interview': {
    badge: 'bg-indigo-500/10 text-indigo-600 dark:text-indigo-300 border-indigo-500/30',
    bar: 'bg-indigo-500',
    dot: 'bg-indigo-500',
  },
  'Hiring Manager Interview': {
    badge: 'bg-blue-500/10 text-blue-600 dark:text-blue-300 border-blue-500/30',
    bar: 'bg-blue-500',
    dot: 'bg-blue-500',
  },
  'HR Interview': {
    badge: 'bg-amber-500/10 text-amber-600 dark:text-amber-300 border-amber-500/30',
    bar: 'bg-amber-500',
    dot: 'bg-amber-500',
  },
  'Offer Extended': {
    badge: 'bg-teal-500/10 text-teal-600 dark:text-teal-300 border-teal-500/30',
    bar: 'bg-teal-500',
    dot: 'bg-teal-500',
  },
  Hired: {
    badge: 'bg-green-500/15 text-green-600 dark:text-green-300 border-green-500/40 font-black',
    bar: 'bg-green-500',
    dot: 'bg-green-500',
  },
  Rejected: {
    badge: 'bg-rose-500/10 text-rose-600 dark:text-rose-300 border-rose-500/30',
    bar: 'bg-rose-500',
    dot: 'bg-rose-500',
  },
};

const getRoleFitTierLabel = (score: number) => {
  if (score >= 95) return 'Exceptional';
  if (score >= 85) return 'Strong Fit';
  if (score >= 70) return 'Good Fit';
  if (score >= 55) return 'Partial Fit';
  return 'Low Fit';
};

const getScoreColor = (score: number) => {
  if (score >= 85) return 'text-emerald-600 dark:text-emerald-400 bg-emerald-500/10 border-emerald-500/25';
  if (score >= 70) return 'text-sky-600 dark:text-sky-400 bg-sky-500/10 border-sky-500/25';
  if (score >= 55) return 'text-amber-600 dark:text-amber-400 bg-amber-500/10 border-amber-500/25';
  return 'text-rose-600 dark:text-rose-400 bg-rose-500/10 border-rose-500/25';
};

export const ATSWorkflowBoard: React.FC<ATSWorkflowBoardProps> = ({
  candidates,
  onOpenCandidateWorkspace,
  onMoveCandidateStage,
}) => {
  const [draggedCandidateId, setDraggedCandidateId] = useState<number | null>(null);
  const [dragOverStage, setDragOverStage] = useState<string | null>(null);

  const getStageCandidates = (stage: string) => {
    return candidates.filter(c => {
      if (c.ats_stage && c.ats_stage !== 'Applied') {
        return c.ats_stage === stage;
      }
      if (stage === 'Applied') {
        return !c.ats_stage || c.ats_stage === 'Applied' || c.status === 'Hold' || c.status === 'Pending';
      }
      if (stage === 'Resume Uploaded' && c.ats_stage === 'Resume Uploaded') return true;
      if (stage === 'AI Screening' && (c.ats_stage === 'Resume Screened' || c.ats_stage === 'AI Screening' || c.status === 'Processing')) return true;
      if (stage === 'Shortlisted' && (c.status === 'Shortlisted' || c.ats_stage === 'Shortlisted')) return true;
      if (stage === 'Technical Interview' && c.ats_stage === 'Technical Interview') return true;
      if (stage === 'Rejected' && (c.status === 'Rejected' || c.ats_stage === 'Rejected')) return true;
      return false;
    });
  };

  const handleDragStart = (e: React.DragEvent, id: number) => {
    setDraggedCandidateId(id);
    e.dataTransfer.setData('text/plain', id.toString());
    e.dataTransfer.effectAllowed = 'move';
  };

  const handleDragEnd = () => {
    setDraggedCandidateId(null);
    setDragOverStage(null);
  };

  const handleDragOver = (e: React.DragEvent, stage: string) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = 'move';
    setDragOverStage(stage);
  };

  const handleDragLeave = () => {
    setDragOverStage(null);
  };

  const handleDrop = (e: React.DragEvent, targetStage: string) => {
    e.preventDefault();
    const idStr = e.dataTransfer.getData('text/plain');
    const id = Number(idStr) || draggedCandidateId;
    if (id) {
      onMoveCandidateStage(id, targetStage);
    }
    setDraggedCandidateId(null);
    setDragOverStage(null);
  };

  return (
    <div className="ats-pipeline-grid w-full">
      {PIPELINE_STAGES.map(stage => {
        const stageCands = getStageCandidates(stage);
        const meta = STAGE_META[stage] || STAGE_META['Applied'];
        const isDropTarget = dragOverStage === stage;

        return (
          <div
            key={stage}
            onDragOver={(e) => handleDragOver(e, stage)}
            onDragLeave={handleDragLeave}
            onDrop={(e) => handleDrop(e, stage)}
            className={`ats-stage-column flex flex-col rounded-2xl border transition-all duration-200 ${
              isDropTarget
                ? 'border-indigo-500/60 bg-indigo-500/5 dark:bg-indigo-500/5 shadow-lg shadow-indigo-500/10 scale-[1.01]'
                : 'border-slate-200 dark:border-slate-800/80 bg-slate-100/50 dark:bg-slate-950/30'
            }`}
          >
            {/* Accent top bar */}
            <div className={`h-1 rounded-t-2xl ${meta.bar} shrink-0`} />

            {/* Column Header */}
            <div className="flex items-center justify-between px-3 py-2.5 border-b border-slate-200 dark:border-slate-800/60 shrink-0">
              <div className="flex items-center gap-2 min-w-0">
                <span className={`w-1.5 h-1.5 rounded-full shrink-0 ${meta.dot}`} />
                <span className={`text-[10px] font-extrabold px-2 py-0.5 rounded-full border truncate ${meta.badge}`}>
                  {stage}
                </span>
              </div>
              <span className="flex items-center gap-1 text-[10px] font-bold text-slate-400 shrink-0 ml-1">
                <Users className="w-2.5 h-2.5" />
                {stageCands.length}
              </span>
            </div>

            {/* Cards Container — vertical scroll inside each column */}
            <div className="flex-1 overflow-y-auto p-2 space-y-2 scrollbar-thin scrollbar-thumb-slate-200 dark:scrollbar-thumb-slate-800 min-h-[120px] max-h-[320px]">
              {stageCands.length === 0 ? (
                <div
                  className={`flex items-center justify-center h-full min-h-[88px] border border-dashed rounded-xl transition-colors ${
                    isDropTarget
                      ? 'border-indigo-400/50 bg-indigo-500/5'
                      : 'border-slate-200 dark:border-slate-800/40'
                  }`}
                >
                  <p className="text-[9px] font-bold uppercase tracking-widest text-slate-400 dark:text-slate-600">
                    {isDropTarget ? 'Drop here' : 'Empty'}
                  </p>
                </div>
              ) : (
                stageCands.map((cand, idx) => {
                  const score = Math.round(cand.score || 0);
                  const tierLabel = getRoleFitTierLabel(score);
                  const scoreColor = getScoreColor(score);
                  const isDragging = draggedCandidateId === cand.id;

                  return (
                    <div
                      key={cand.id}
                      draggable
                      onDragStart={(e) => handleDragStart(e, cand.id)}
                      onDragEnd={handleDragEnd}
                      onClick={() => onOpenCandidateWorkspace(cand)}
                      className={`group glass-card rounded-xl border p-3 cursor-pointer select-none transition-all duration-150 space-y-2 ${
                        isDragging
                          ? 'opacity-40 scale-95 border-indigo-500/50'
                          : 'border-slate-200 dark:border-slate-800 hover:border-indigo-500/50 hover:shadow-md hover:shadow-indigo-600/10'
                      }`}
                    >
                      {/* Card Header: avatar + name + score */}
                      <div className="flex items-start justify-between gap-1.5">
                        <div className="flex items-center gap-2 min-w-0 flex-1">
                          <div className="w-7 h-7 rounded-lg bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 flex items-center justify-center font-extrabold text-[10px] text-indigo-600 dark:text-indigo-300 shrink-0">
                            {cand.full_name?.charAt(0) || 'C'}
                          </div>
                          <div className="min-w-0">
                            <p className="text-[11px] font-bold text-slate-800 dark:text-slate-100 group-hover:text-indigo-600 dark:group-hover:text-indigo-300 transition-colors leading-tight truncate">
                              {cand.full_name}
                            </p>
                            <p className="text-[9px] text-slate-500 dark:text-slate-400 truncate">
                              {cand.experience_years ? `${cand.experience_years}yr` : 'Fresher'} · #{idx + 1}
                            </p>
                          </div>
                        </div>
                        <div className="text-right shrink-0">
                          <span className={`text-[9px] font-black px-1.5 py-0.5 rounded-md border block ${scoreColor}`}>
                            {score}%
                          </span>
                          <span className="text-[8px] font-bold text-slate-400 dark:text-slate-500 block mt-0.5 truncate max-w-[52px]">
                            {tierLabel}
                          </span>
                        </div>
                      </div>

                      {/* Skills strip */}
                      {cand.skills && cand.skills.length > 0 && (
                        <div className="flex gap-1 overflow-hidden">
                          {cand.skills.slice(0, 2).map((s, sIdx) => (
                            <span
                              key={sIdx}
                              className="text-[8px] bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-400 px-1.5 py-0.5 rounded truncate max-w-[70px]"
                            >
                              {s}
                            </span>
                          ))}
                          {cand.skills.length > 2 && (
                            <span className="text-[8px] text-slate-400 dark:text-slate-500 px-1 py-0.5">
                              +{cand.skills.length - 2}
                            </span>
                          )}
                        </div>
                      )}

                      {/* Card Footer */}
                      <div className="pt-1.5 border-t border-slate-200 dark:border-slate-800/60 flex items-center justify-between">
                        <span className="flex items-center gap-1 text-[9px] text-slate-400">
                          <Clock className="w-2.5 h-2.5" />
                          Recent
                        </span>
                        <ChevronRight className="w-3 h-3 text-slate-400 group-hover:text-indigo-500 dark:group-hover:text-indigo-400 transition-colors" />
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
};
