# Software Requirements Specification (SRS)

**Project:** HireSense AI -- Intelligent Recruitment Copilot
**Version:** 1.0 (Draft)\
**Prepared By:** Parth Sharma

------------------------------------------------------------------------

# 1. Introduction

## 1.1 Purpose

The purpose of this document is to define the software requirements for
**HireSense AI**, an AI-powered recruitment intelligence platform
designed to automate resume screening, semantic candidate matching,
interview preparation, and recruiter decision support.

This document serves as the primary reference for system architecture,
implementation, testing, deployment, and future enhancements.

## 1.2 Scope

HireSense AI is a web-based platform that enables recruiters to
efficiently process large volumes of resumes, identify the most suitable
candidates using AI-powered semantic search and ranking, and generate
interview preparation materials tailored to each shortlisted candidate.

The platform aims to reduce manual effort, improve hiring accuracy,
increase transparency in candidate selection, and shorten recruitment
cycles.

## 1.3 Intended Audience

-   Software Developers
-   AI/ML Engineers
-   Backend Engineers
-   Frontend Engineers
-   Product Managers
-   QA Engineers
-   Recruiters
-   Academic Evaluators

## 1.4 Definitions

  -----------------------------------------------------------------------
  Term                         Meaning
  ---------------------------- ------------------------------------------
  ATS                          Applicant Tracking System

  JD                           Job Description

  OCR                          Optical Character Recognition

  LLM                          Large Language Model

  Embedding                    Dense vector representation of text

  Vector Database              Database optimized for semantic similarity
                               search

  Semantic Search              Meaning-based retrieval instead of keyword
                               matching

  Reranking                    AI refinement of search results
  -----------------------------------------------------------------------

------------------------------------------------------------------------

# 2. Overall Description

## 2.1 Product Perspective

HireSense AI is a modular recruitment platform composed of independent
services:

-   Authentication Service
-   Resume Processing Service
-   Candidate Intelligence Engine
-   AI Interview Copilot
-   Recruiter Dashboard
-   Analytics Engine

## 2.2 Product Goals

The platform shall:

-   Process hundreds of resumes automatically.
-   Extract structured information from resumes.
-   Rank candidates according to job requirements.
-   Explain ranking decisions.
-   Generate interview questions.
-   Provide recruiter insights.
-   Export recruitment reports.

## 2.3 User Classes

### Recruiter

-   Create and manage job postings
-   Upload resumes
-   Shortlist candidates
-   Generate interview kits
-   Export reports

### Hiring Manager

-   Review shortlisted candidates
-   Compare candidates
-   Add interview feedback
-   View recruiter notes

### Administrator

-   Manage users
-   Configure organizations
-   Monitor platform health
-   View audit logs
-   Configure AI settings

------------------------------------------------------------------------

# 3. Functional Requirements

## FR-1 Authentication

The system shall support:

-   Registration
-   Login
-   Logout
-   Password Reset
-   JWT Authentication
-   Refresh Tokens

**Priority:** Critical

------------------------------------------------------------------------

## FR-2 Job Management

Recruiters shall be able to:

-   Create jobs
-   Edit jobs
-   Delete jobs
-   Archive jobs
-   Clone existing jobs

Job attributes include:

-   Title
-   Department
-   Experience
-   Required Skills
-   Preferred Skills
-   Minimum CGPA
-   Education
-   Salary
-   Location

**Priority:** Critical

------------------------------------------------------------------------

## FR-3 Resume Upload

Supported formats:

-   PDF
-   DOCX
-   ZIP

Maximum batch upload:

-   100 resumes

Uploads shall be processed asynchronously.

**Priority:** Critical

------------------------------------------------------------------------

## FR-4 Resume Parsing

Automatically extract:

-   Name
-   Email
-   Phone
-   LinkedIn
-   GitHub
-   Education
-   CGPA
-   Skills
-   Projects
-   Experience
-   Certifications
-   Achievements
-   Languages
-   Internships

Store as structured JSON.

**Priority:** Critical

------------------------------------------------------------------------

## FR-5 Resume Validation

The system shall detect:

-   Corrupted files
-   Unsupported formats
-   Password-protected PDFs
-   Duplicate resumes

**Priority:** High

------------------------------------------------------------------------

## FR-6 Candidate Scoring

Generate:

-   Overall Score
-   Skill Score
-   Project Score
-   Experience Score
-   Education Score
-   Certification Score
-   Semantic Similarity Score

**Priority:** Critical

------------------------------------------------------------------------

## FR-7 Candidate Search

Support:

-   Keyword Search
-   Natural Language Search
-   Advanced Filters

Example Queries:

-   Find Python developers.
-   Show candidates with RAG experience.
-   Find Computer Vision engineers.

**Priority:** Critical

------------------------------------------------------------------------

## FR-8 Candidate Ranking

Ranking shall consider:

-   Semantic similarity
-   Skill overlap
-   Experience
-   Project relevance
-   Education
-   Certifications
-   CGPA
-   Rule Engine

**Priority:** Critical

------------------------------------------------------------------------

## FR-9 Explainable AI

Display:

-   Ranking justification
-   Matching skills
-   Missing skills
-   Transferable skills
-   Confidence score

**Priority:** Critical

------------------------------------------------------------------------

## FR-10 Candidate Comparison

Compare candidates based on:

-   Skills
-   Projects
-   Experience
-   Education
-   Certifications

**Priority:** Medium

------------------------------------------------------------------------

## FR-11 Interview Copilot

Generate:

-   Technical Questions
-   Coding Questions
-   Project Questions
-   Behavioral Questions
-   Follow-up Questions
-   Skill Verification Questions

Difficulty Levels:

-   Easy
-   Medium
-   Hard

**Priority:** Critical

------------------------------------------------------------------------

## FR-12 Interview Feedback

Recruiters can:

-   Score candidates
-   Generate AI interview summary
-   Recommend:
    -   Hire
    -   Hold
    -   Reject

**Priority:** Medium

------------------------------------------------------------------------

## FR-13 Analytics Dashboard

Display:

-   Top Skills
-   Average CGPA
-   Top Colleges
-   Hiring Funnel
-   Experience Distribution

**Priority:** Medium

------------------------------------------------------------------------

## FR-14 Export

Supported formats:

-   CSV
-   Excel
-   PDF
-   JSON

**Priority:** Medium

------------------------------------------------------------------------

# 4. Non-Functional Requirements

## Performance

-   Process 100 resumes within 2 minutes.
-   Candidate ranking within 5 seconds.
-   API latency below 500 ms (non-AI endpoints).

## Availability

-   99% uptime target.

## Security

-   JWT Authentication
-   HTTPS
-   Password Hashing
-   Role-Based Access Control
-   Audit Logging
-   Rate Limiting

## Scalability

Support:

-   10,000+ candidates
-   100+ recruiters
-   Multi-organization deployment

## Maintainability

-   Modular architecture
-   Independent AI services
-   Unit testing
-   Reusable components

## Usability

-   Responsive UI
-   Dark Mode
-   Accessible design
-   Minimal learning curve

## Reliability

-   Background processing
-   Automatic retries
-   Error handling
-   Logging

------------------------------------------------------------------------

# 5. External Interfaces

## User Interface

-   React
-   TypeScript
-   Tailwind CSS
-   shadcn/ui

## Backend

-   FastAPI
-   REST APIs
-   JSON
-   JWT Authentication

## Database

-   PostgreSQL

## Vector Database

-   Qdrant (Preferred)
-   FAISS (Development)

## AI Models

-   Gemini
-   Llama
-   BAAI BGE Embeddings

------------------------------------------------------------------------

# 6. Future Enhancements

-   Bias-aware candidate screening
-   ATS integrations
-   Calendar integrations
-   Email automation
-   Video interview analysis
-   Voice transcription
-   Knowledge graph search
-   Multi-language resume support
-   Enterprise multi-tenancy

------------------------------------------------------------------------

# 7. Revision History

  Version   Date        Description
  --------- ----------- ---------------
  1.0       July 2026   Initial draft
