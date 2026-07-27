# Changelog

All notable changes to **HireSense AI** will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [1.0.0] - 2026-07-27

### Added
- **Deterministic 9-Component Candidate Scoring Engine**: Replaced arbitrary LLM scoring with mathematical evaluation across Domain Compatibility (30%), Technical Skills (20%), Project Relevance (15%), Experience (10%), Semantic Vector Similarity (10%), Education Match (5%), Certifications (4%), CGPA/Academic Performance (3%), Resume Formatting Quality (2%), and Keyword Alignment (1%).
- **Domain Mismatch Penalty Engine**: Implemented strict 45% (severe) and 25% (moderate) score scaling for candidates whose background fundamentally mismatches the target role domain.
- **RecruiterGPT AI Copilot**: Interactive recruiter partner powered by Groq `llama-3.3-70b-versatile` with automatic multi-key failover (`GROQ_SECONDARY_API_KEY`).
- **ATS Workflow Kanban Board**: Drag-and-drop applicant pipeline across 10 stages (Applied, Resume Uploaded, AI Screening, Shortlisted, Technical Interview, Hiring Manager, HR, Offer Extended, Hired, Rejected).
- **Candidate Workspace Modal**: Deep-dive analytics modal displaying verified strengths, qualification gaps, PDF resume viewer, interactive AI evaluation breakdowns, and candidate-specific technical interview question kits.
- **Batch Resume Ingestion Pipeline**: Parallel upload processing for up to 20 candidate PDF/DOCX resumes per batch with SHA-256 deduplication.
- **Supabase PostgreSQL & Vector Integration**: Robust relational schema with pooler connection management and local NumPy Cosine Similarity vector search fallback.
- **Interactive Analytics & Hiring Dashboard**: Campaign overview, candidate distribution charts, time-to-hire metrics, and ATS stage progression statistics.
