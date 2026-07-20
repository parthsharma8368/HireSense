# HireSense AI -- Product Requirements Document (PRD)

> **Tagline:** An AI-powered recruitment copilot that automates resume
> screening, candidate ranking, interview preparation, and hiring
> intelligence.

------------------------------------------------------------------------

# Problem Statement

Recruiters spend hours manually reviewing hundreds of resumes.
Traditional ATS solutions rely heavily on keyword matching and often
overlook strong candidates whose skills are described differently.

HireSense AI aims to automate resume processing, intelligently rank
candidates using semantic understanding, explain every recommendation,
and assist interviewers with AI-generated interview preparation.

------------------------------------------------------------------------

# Target Users

## Primary Users

-   HR Recruiters
-   Talent Acquisition Teams
-   Startup Founders
-   Hiring Managers

## Secondary Users

-   College Placement Cells
-   Recruitment Consultancies
-   Freelance Recruiters

------------------------------------------------------------------------

# Core Objectives

-   Process hundreds of resumes automatically.
-   Understand resumes semantically instead of relying only on keywords.
-   Rank candidates fairly and transparently.
-   Generate explainable hiring recommendations.
-   Assist interviewers with personalized interview preparation.
-   Reduce manual hiring effort and screening time.

------------------------------------------------------------------------

# Complete User Flow

``` text
Recruiter Login
        ↓
Create Hiring Campaign
        ↓
Upload Job Description
        ↓
Upload Resumes (PDF / DOCX / ZIP)
        ↓
Resume Processing Pipeline
        ↓
Structured Candidate Database
        ↓
Candidate Ranking
        ↓
AI Analysis
        ↓
Shortlisted Candidates
        ↓
Interview Preparation
        ↓
Interview Notes & Feedback
        ↓
Export Results
```

------------------------------------------------------------------------

# Phase 1 -- MVP Features

## Authentication

-   Recruiter Registration
-   Login
-   JWT Authentication
-   Forgot Password

## Dashboard

-   Total Candidates
-   Today's Uploads
-   Shortlisted
-   Rejected
-   Pending
-   Recent Hiring Campaigns

## Job Creation

-   Job Title
-   Company
-   Department
-   Experience
-   Minimum CGPA
-   Required Skills
-   Preferred Skills
-   Education
-   Location
-   Salary
-   Employment Type
-   Custom Weightage

## Resume Upload

Supported formats: - PDF - DOCX - ZIP

Bulk Upload: - 10 - 50 - 100 - 500 resumes

## Resume Processing

Extract: - Personal Information - Education - CGPA - Skills - Projects -
Experience - Certifications - Achievements - Links - Languages -
Internships

Store as structured JSON.

## Candidate Profile

Each resume becomes a searchable profile containing: - Candidate
Summary - Education - Skills - Experience - Projects - Certifications -
Resume Score

## AI Resume Summary

Example:

> Strong AI/ML candidate with solid backend knowledge, multiple
> internships, excellent projects, limited cloud exposure. Recommended.

## Candidate Ranking

Ranking based on: - Semantic Match - Skill Match - Experience -
Projects - Education - Certifications - Overall Score

## Explainable AI

Instead of showing only a score, explain: - Matching Skills - Missing
Skills - Strengths - Weaknesses - Recommendation

## Recruiter Filters

-   CGPA
-   Experience
-   Skills
-   College
-   Degree
-   Certifications
-   Internship
-   Location

## AI Search

Examples: - Find candidates who built RAG systems. - Show Computer
Vision candidates. - Find backend developers with FastAPI experience.

## Candidate Comparison

Compare two candidates with: - Strengths - Weaknesses - Recommendation

## Resume Analytics

-   Skill Heatmap
-   Average CGPA
-   Top Colleges
-   Experience Distribution
-   Project Categories

------------------------------------------------------------------------

# Phase 2 -- AI Interview Copilot

Generate automatically: - Candidate Summary - Resume Highlights -
Technical Questions - HR Questions - Coding Questions - Project
Deep-Dive Questions - Skill Verification Questions - Follow-up Questions

Difficulty Levels: - Easy - Medium - Hard

## Interview Scorecard

Evaluate: - Communication - Technical Knowledge - Problem Solving -
Leadership - Culture Fit

Generate an AI interview summary.

## Skill Gap Detection

Compare Job Description vs Resume: - Matched Skills - Missing Skills -
Transferable Skills

## Resume Improvement Suggestions

-   Missing GitHub
-   Weak Project Descriptions
-   Missing Metrics
-   ATS Improvements

## Duplicate Resume Detection

Identify: - Multiple Resume Versions - Duplicate Candidates

------------------------------------------------------------------------

# Phase 3 -- Advanced Features

## Recruiter Chatbot

Examples: - Find Python candidates. - Show candidates with LLM
experience. - Who has Docker experience?

## AI Hiring Assistant

Ask: - Should I hire Candidate A or Candidate B?

Receive AI-backed reasoning.

## Email Integration

-   Interview Invites
-   Rejections
-   Offer Letters

## Calendar Integration

Schedule interviews directly.

## Candidate Timeline

Application → Screening → Interview → Offer → Joined

## Recruiter Notes

Private recruiter notes.

## Team Collaboration

Support multiple recruiters.

## Audit Logs

Track recruiter actions.

------------------------------------------------------------------------

# Technology Stack

## Frontend

-   React
-   TypeScript
-   Tailwind CSS
-   shadcn/ui

## Backend

-   FastAPI
-   Python
-   SQLAlchemy
-   Alembic

## Database

-   PostgreSQL

## Vector Database

-   Qdrant (Preferred)
-   FAISS (Local)

## Embeddings

-   BAAI BGE Large
-   Multilingual E5

## LLM

-   Gemini
-   Llama

## Resume Parsing

-   PyMuPDF
-   pdfplumber
-   python-docx
-   PaddleOCR

## Search Pipeline

-   BM25
-   Vector Search
-   Rule Engine
-   LLM Reranker

## Authentication

-   JWT
-   Refresh Tokens

## Storage

-   Local Storage
-   AWS S3 (Future)

## Deployment

-   Docker
-   Nginx
-   GitHub Actions
-   Render / Railway
-   AWS (Future)

------------------------------------------------------------------------

# Project Structure

``` text
frontend/
backend/
models/
parser/
ocr/
embeddings/
ranking/
llm/
database/
prompts/
tests/
docker/
docs/
```

------------------------------------------------------------------------

# AI Pipelines

## Resume Processing

``` text
Resume
  ↓
Parser
  ↓
OCR
  ↓
Cleaning
  ↓
Structured JSON
  ↓
Embeddings
  ↓
Database
```

## Candidate Ranking

``` text
Job Description
      ↓
Embedding
      ↓
Hybrid Search
      ↓
Rule Engine
      ↓
LLM Reranker
      ↓
Top Candidates
```

## Interview Copilot

``` text
Resume JSON
      +
Job Description
      ↓
Prompt Builder
      ↓
LLM
      ↓
Interview Kit
```

------------------------------------------------------------------------

# Performance Goals

-   Process 100 resumes in under 2 minutes.
-   Return ranked candidates in under 5 seconds.
-   Support at least 20 concurrent recruiters.
-   Keep non-AI API response time below 500 ms.

------------------------------------------------------------------------

# Future Roadmap

-   Bias-aware anonymous screening
-   ATS integrations
-   Video interview analysis
-   Voice interview transcription
-   Candidate recommendation engine
-   Recruiter analytics dashboard
-   Multi-language resume support
-   Enterprise multi-tenant deployment

------------------------------------------------------------------------

# Vision

HireSense AI is designed as an AI-powered Recruitment Copilot rather
than a simple resume parser. It combines document intelligence, semantic
search, explainable AI, and interview assistance into a single platform
capable of supporting the complete recruitment lifecycle.
