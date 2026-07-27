import React, { useState } from 'react';
import { Upload, X, FileText, CheckCircle2, AlertCircle, Sparkles } from 'lucide-react';
import { apiClient, type JobCampaign } from '../../api/client';

interface UploadResumeModalProps {
  isOpen: boolean;
  onClose: () => void;
  jobs: JobCampaign[];
  defaultCampaignId?: number | null;
  onSuccess: () => void;
}

export const UploadResumeModal: React.FC<UploadResumeModalProps> = ({
  isOpen,
  onClose,
  jobs,
  defaultCampaignId,
  onSuccess,
}) => {
  const [availableJobs, setAvailableJobs] = useState<JobCampaign[]>(jobs);

  const resolveCampaignId = (defId?: number | null, jobList: JobCampaign[] = []) => {
    if (defId && defId > 0) return defId;
    return jobList.length > 0 ? jobList[0].id : 0;
  };

  const [selectedCampaignId, setSelectedCampaignId] = useState<number>(
    resolveCampaignId(defaultCampaignId, availableJobs)
  );
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
  const [isUploading, setIsUploading] = useState<boolean>(false);
  const [errorMessage, setErrorMessage] = useState<string>('');
  const [successMessage, setSuccessMessage] = useState<string>('');
  const [isDragActive, setIsDragActive] = useState<boolean>(false);

  React.useEffect(() => {
    setAvailableJobs(jobs);
  }, [jobs]);

  React.useEffect(() => {
    const initModal = async () => {
      if (isOpen) {
        let currentJobList = jobs;
        if (currentJobList.length === 0) {
          try {
            const res = await apiClient.get<JobCampaign[]>('/jobs/');
            if (res.data && res.data.length > 0) {
              currentJobList = res.data;
              setAvailableJobs(res.data);
            }
          } catch (err) {
            console.error('Failed to load campaigns in modal:', err);
          }
        }
        setSelectedCampaignId(resolveCampaignId(defaultCampaignId, currentJobList));
        setSelectedFiles([]);
        setErrorMessage('');
        setSuccessMessage('');
      }
    };
    initModal();
  }, [isOpen, defaultCampaignId, jobs]);

  if (!isOpen) return null;

  const MAX_RESUMES = 20;

  const processFiles = (incomingFiles: File[]) => {
    setErrorMessage('');
    setSuccessMessage('');

    // 1. Filter files by extension (accept only PDF, DOCX)
    const validFormatFiles: File[] = [];
    const invalidFormatFiles: File[] = [];

    incomingFiles.forEach(file => {
      const ext = file.name.split('.').pop()?.toLowerCase();
      if (ext === 'pdf' || ext === 'docx') {
        validFormatFiles.push(file);
      } else {
        invalidFormatFiles.push(file);
      }
    });

    if (invalidFormatFiles.length > 0) {
      setErrorMessage(`Unsupported format: ${invalidFormatFiles.map(f => f.name).join(', ')}. Only PDF and DOCX files are allowed.`);
    }

    if (validFormatFiles.length === 0) return;

    // 2. Filter out duplicates
    const uniqueFiles: File[] = [];
    const duplicateFiles: File[] = [];

    validFormatFiles.forEach(file => {
      const isDuplicate = selectedFiles.some(
        f => f.name === file.name && f.size === file.size
      );
      if (isDuplicate) {
        duplicateFiles.push(file);
      } else {
        uniqueFiles.push(file);
      }
    });

    if (duplicateFiles.length > 0) {
      setErrorMessage(prev => 
        prev 
          ? `${prev} Skipped ${duplicateFiles.length} duplicate file(s).` 
          : `Skipped ${duplicateFiles.length} duplicate file(s) that were already selected.`
      );
    }

    if (uniqueFiles.length === 0) return;

    // 3. Limit to MAX_RESUMES (20)
    const currentTotal = selectedFiles.length;
    const allowedCount = MAX_RESUMES - currentTotal;

    if (uniqueFiles.length > allowedCount) {
      setErrorMessage(prev =>
        prev
          ? `${prev} Limit exceeded: You can upload at most ${MAX_RESUMES} resumes. Extra files were omitted.`
          : `Limit exceeded: You can upload at most ${MAX_RESUMES} resumes. Only added first ${allowedCount} file(s).`
      );
      const filesToAdd = uniqueFiles.slice(0, allowedCount);
      setSelectedFiles(prev => [...prev, ...filesToAdd]);
    } else {
      setSelectedFiles(prev => [...prev, ...uniqueFiles]);
    }
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      processFiles(Array.from(e.target.files));
      // Reset input value to allow selecting same files again if removed
      e.target.value = '';
    }
  };

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setIsDragActive(true);
    } else if (e.type === "dragleave") {
      setIsDragActive(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragActive(false);

    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      processFiles(Array.from(e.dataTransfer.files));
    }
  };

  const handleRemoveFile = (index: number) => {
    setSelectedFiles(prev => {
      const updated = prev.filter((_, i) => i !== index);
      if (updated.length <= MAX_RESUMES) {
        // Clear error if we are back within limits
        setErrorMessage('');
      }
      return updated;
    });
  };

  const handleUploadSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (selectedFiles.length === 0) {
      setErrorMessage('Please select at least one PDF or DOCX resume file to upload.');
      return;
    }
    if (selectedFiles.length > MAX_RESUMES) {
      setErrorMessage(`Maximum batch upload limit is ${MAX_RESUMES} resumes at once. Please remove extra files.`);
      return;
    }
    if (!selectedCampaignId) {
      setErrorMessage('Please select a hiring campaign.');
      return;
    }

    setIsUploading(true);
    setErrorMessage('');
    setSuccessMessage('');

    try {
      const formData = new FormData();
      formData.append('campaign_id', String(selectedCampaignId));
      selectedFiles.forEach(file => {
        formData.append('files', file);
      });

      const res = await apiClient.post('/candidates/upload', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });

      if (res.status === 202 || res.status === 200) {
        setSuccessMessage(`Successfully queued batch of ${selectedFiles.length} candidate resume(s)! AI parsing pipeline initiated.`);
        setSelectedFiles([]);
        setTimeout(() => {
          onSuccess();
          onClose();
          setSuccessMessage('');
        }, 1500);
      }
    } catch (err: any) {
      console.error('Failed to upload resumes:', err);
      setErrorMessage(
        err.response?.data?.detail || 'Failed to upload candidate resumes. Please ensure valid PDF/DOCX files.'
      );
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/40 dark:bg-black/80 backdrop-blur-md flex items-center justify-center p-4">
      <div className="glass-card w-full max-w-lg p-6 rounded-3xl border border-slate-200 dark:border-indigo-500/30 shadow-2xl relative animate-in fade-in zoom-in-95 duration-200">
        <button
          onClick={onClose}
          className="absolute top-5 right-5 p-1.5 text-slate-500 hover:text-slate-950 dark:text-slate-400 dark:hover:text-white rounded-xl bg-slate-100 hover:bg-slate-200 border border-slate-200 dark:bg-slate-900 dark:border-slate-800 transition-all"
        >
          <X className="w-4 h-4" />
        </button>

        <div className="flex items-center gap-3 mb-4">
          <div className="w-10 h-10 rounded-2xl bg-indigo-600/20 border border-indigo-500/30 flex items-center justify-center text-indigo-400">
            <Upload className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-lg font-bold text-slate-900 dark:text-slate-100">Upload Candidate Resumes</h2>
              <span className="text-[10px] font-bold bg-indigo-500/20 text-indigo-600 dark:text-indigo-300 px-2 py-0.5 rounded-md border border-indigo-500/30">
                Max 20 Resumes
              </span>
            </div>
            <p className="text-xs text-slate-550 dark:text-slate-400">Batch upload at most 20 candidate PDF/DOCX resumes at once</p>
          </div>
        </div>

        <form onSubmit={handleUploadSubmit} className="space-y-4">
          {/* Target Job Campaign Dropdown */}
          <div className="space-y-1.5">
            <label className="block text-xs font-bold text-slate-750 dark:text-slate-300">Target Hiring Campaign</label>
            <select
              value={selectedCampaignId}
              onChange={(e) => setSelectedCampaignId(Number(e.target.value))}
              className="w-full bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-800 dark:text-slate-100 text-xs font-bold px-3.5 py-2.5 rounded-xl focus:outline-none focus:border-indigo-500 cursor-pointer"
            >
              {availableJobs.length > 0 ? (
                availableJobs.map((job) => (
                  <option key={job.id} value={job.id}>
                    {job.title} ({job.department || 'Engineering'})
                  </option>
                ))
              ) : (
                <option value={0} disabled>
                  No active campaigns found — Please create a campaign in Hiring Campaigns first
                </option>
              )}
            </select>
          </div>

          {/* Drag & Drop File Select Zone */}
          <div
            onDragEnter={handleDrag}
            onDragOver={handleDrag}
            onDragLeave={handleDrag}
            onDrop={handleDrop}
            className={`border-2 border-dashed rounded-2xl p-6 text-center space-y-3 transition-all cursor-pointer relative group ${
              isDragActive
                ? 'border-indigo-500 bg-indigo-50 dark:bg-indigo-950/20'
                : 'border-slate-200 dark:border-slate-800 hover:border-indigo-500/60 bg-slate-100/40 dark:bg-slate-950/60'
            }`}
          >
            <input
              type="file"
              multiple
              accept=".pdf,.docx"
              onChange={handleFileSelect}
              className="absolute inset-0 opacity-0 cursor-pointer w-full h-full z-10"
            />
            <div className="w-12 h-12 rounded-2xl bg-slate-200 dark:bg-slate-900 border border-slate-300 dark:border-slate-800 flex items-center justify-center mx-auto text-indigo-650 dark:text-indigo-405 group-hover:scale-105 transition-all">
              <Upload className="w-6 h-6" />
            </div>
            <div>
              <p className="text-xs font-bold text-slate-850 dark:text-slate-200">
                Click to browse or drag & drop up to 20 resumes
              </p>
              <p className="text-[11px] text-slate-505 mt-0.5">PDF and DOCX files supported (Max 20 per batch)</p>
            </div>
          </div>

          {/* Selected Files List */}
          {selectedFiles.length > 0 && (
            <div className="space-y-2 max-h-36 overflow-y-auto pr-1">
              <div className="flex justify-between items-center text-[11px] font-bold">
                <span className="text-slate-500 dark:text-slate-400 uppercase tracking-wider">
                  Selected Resumes ({selectedFiles.length} / {MAX_RESUMES}):
                </span>
                <span className="text-emerald-600 dark:text-emerald-500">
                  Within batch limit
                </span>
              </div>
              {selectedFiles.map((file, idx) => (
                <div key={idx} className="flex items-center justify-between p-2.5 bg-slate-100 dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 text-xs">
                  <div className="flex items-center gap-2 overflow-hidden">
                    <FileText className="w-4 h-4 text-indigo-605 dark:text-indigo-400 shrink-0" />
                    <span className="text-slate-750 dark:text-slate-200 truncate font-medium">{file.name}</span>
                    <span className="text-[10px] text-slate-500 shrink-0">({(file.size / 1024).toFixed(0)} KB)</span>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleRemoveFile(idx)}
                    className="p-1 text-slate-500 hover:text-rose-500 transition-all"
                  >
                    <X className="w-3.5 h-3.5" />
                  </button>
                </div>
              ))}
            </div>
          )}

          {/* Notifications */}
          {errorMessage && (
            <div className="p-3 bg-rose-500/10 border border-rose-500/30 rounded-xl text-xs text-rose-600 dark:text-rose-400 font-medium flex items-center gap-2">
              <AlertCircle className="w-4 h-4 text-rose-500 shrink-0" />
              <span className="break-all">{errorMessage}</span>
            </div>
          )}

          {successMessage && (
            <div className="p-3 bg-emerald-500/10 border border-emerald-500/30 rounded-xl text-xs text-emerald-600 dark:text-emerald-305 font-semibold flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-emerald-500 dark:text-emerald-400 shrink-0" />
              <span>{successMessage}</span>
            </div>
          )}

          {/* Actions */}
          <div className="flex justify-end gap-3 pt-2 border-t border-slate-200 dark:border-slate-800/80">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 bg-slate-100 hover:bg-slate-200 dark:bg-slate-900 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-300 rounded-xl text-xs font-semibold border border-slate-200 dark:border-slate-800 transition-all"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isUploading || selectedFiles.length === 0}
              className="flex items-center gap-2 px-5 py-2 bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl text-xs font-bold shadow-lg shadow-indigo-600/30 transition-all disabled:opacity-50"
            >
              <Sparkles className="w-3.5 h-3.5" />
              {isUploading ? 'Ingesting Batch...' : `Upload ${selectedFiles.length} Resume(s)`}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
