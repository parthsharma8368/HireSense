# High Level Design (HLD)

## Project

**HireSense AI -- Intelligent Recruitment Copilot**

**Version:** 1.0 (Draft)

------------------------------------------------------------------------

# 1. Purpose

This document describes the high-level architecture of HireSense AI. It
defines the major system components, their responsibilities,
communication flow, and technology choices without going into
implementation details.

------------------------------------------------------------------------

# 2. Architecture Overview

HireSense AI follows a **Modular Service-Oriented Architecture** where
each service is responsible for a specific business capability. This
improves scalability, maintainability, and extensibility.

------------------------------------------------------------------------

# 3. High-Level Architecture

``` text
                           ┌─────────────────────────────┐
                           │        Recruiter UI         │
                           │ React + TypeScript + Vite   │
                           └──────────────┬──────────────┘
                                          │
                                   HTTPS / REST
                                          │
                           ┌──────────────▼──────────────┐
                           │        API Gateway          │
                           │ Auth • Routing • Validation │
                           └──────────────┬──────────────┘
                                          │
        ┌─────────────────────────────────┼────────────────────────────────┐
        ▼                                 ▼                                ▼
┌──────────────────┐             ┌──────────────────┐             ┌──────────────────┐
│ Authentication   │             │ Job Management   │             │ Candidate Mgmt   │
│ Service          │             │ Service          │             │ Service          │
└──────────────────┘             └──────────────────┘             └──────────────────┘
                                          │
                                          ▼
                         ┌────────────────────────────────┐
                         │ Resume Processing Service      │
                         └──────────────┬─────────────────┘
                                        │
      ┌────────────┬─────────────┬────────────┬──────────────┬──────────────┐
      ▼            ▼             ▼            ▼              ▼
 PDF Parser     OCR Engine   Data Cleaner  Entity Extractor Resume JSON
 (PyMuPDF)      PaddleOCR                    Generator
                                        │
                                        ▼
                      ┌──────────────────────────────────┐
                      │ Candidate Intelligence Service   │
                      └──────────────┬───────────────────┘
                                     │
      ┌────────────┬─────────────┬──────────────┬──────────────┬────────────┐
      ▼            ▼             ▼              ▼              ▼
 Embeddings   Skill Extractor  Ranking Engine Explainable AI Duplicate Check
                                     │
                                     ▼
                      ┌──────────────────────────────────┐
                      │ Interview Intelligence Service   │
                      └──────────────┬───────────────────┘
                                     │
      ┌────────────┬────────────┬────────────┬────────────┬──────────────┐
      ▼            ▼            ▼            ▼            ▼
 Questions    Follow-ups   Skill Verify  Coding Kit  Candidate Summary
                                     │
                                     ▼
          ┌────────────────────────────────────────────────────────┐
          │ PostgreSQL + Qdrant Vector Database + Object Storage   │
          └────────────────────────────────────────────────────────┘
```

------------------------------------------------------------------------

# 4. Core Components

## 4.1 Frontend

Responsibilities: - Recruiter Dashboard - Authentication - Resume
Upload - Candidate Search - Analytics - Interview Copilot

Technology: - React - TypeScript - Tailwind CSS - shadcn/ui

------------------------------------------------------------------------

## 4.2 API Gateway

Responsibilities: - Authentication - Request Validation - Routing - Rate
Limiting - Logging

------------------------------------------------------------------------

## 4.3 Authentication Service

Responsibilities: - Login - Registration - JWT Authentication - RBAC -
Password Reset

------------------------------------------------------------------------

## 4.4 Job Management Service

Responsibilities: - Create Job - Update Job - Archive Job - Job
Configuration - Hiring Campaign Management

------------------------------------------------------------------------

## 4.5 Resume Processing Service

Responsibilities: - PDF Parsing - DOCX Parsing - OCR - Resume Cleaning -
Entity Extraction - Structured JSON Generation

Pipeline:

``` text
Resume
   ↓
Parser
   ↓
OCR
   ↓
Cleaning
   ↓
Entity Extraction
   ↓
Resume JSON
```

------------------------------------------------------------------------

## 4.6 Candidate Intelligence Service

Responsibilities: - Skill Extraction - Embedding Generation - Semantic
Search - Candidate Ranking - Explainable AI - Duplicate Detection

------------------------------------------------------------------------

## 4.7 Interview Intelligence Service

Responsibilities: - Candidate Summary - Technical Questions - Coding
Questions - Behavioral Questions - Project Deep Dive - Follow-up
Questions - Skill Verification

------------------------------------------------------------------------

## 4.8 Analytics Service

Responsibilities: - Hiring Funnel - Skill Heatmaps - Candidate
Distribution - Recruiter Dashboard - Insights

------------------------------------------------------------------------

# 5. Data Layer

## PostgreSQL

Stores: - Users - Recruiters - Organizations - Jobs - Candidates -
Resume Metadata - Interview Feedback - Audit Logs

## Vector Database (Qdrant)

Stores: - Resume Embeddings - Job Description Embeddings - Skill
Embeddings - Project Embeddings

Purpose: - Semantic Search - Similarity Matching - Candidate Retrieval

## Object Storage

Stores: - Original Resume Files - Generated Reports - Exported Documents

------------------------------------------------------------------------

# 6. AI Workflow

``` text
Resume
   ↓
Resume Processing
   ↓
Structured JSON
   ↓
Embedding Generation
   ↓
Vector Database
   ↓
Job Description Embedding
   ↓
Hybrid Retrieval
   ↓
LLM Reranking
   ↓
Final Candidate Ranking
   ↓
Interview Copilot
   ↓
Interview Kit
```

------------------------------------------------------------------------

# 7. Communication Flow

``` text
Recruiter
   ↓
Frontend
   ↓
API Gateway
   ↓
Business Services
   ↓
AI Services
   ↓
Database
   ↓
Frontend Dashboard
```

------------------------------------------------------------------------

# 8. Technology Stack

  Layer             Technology
  ----------------- --------------------------------------------
  Frontend          React, TypeScript, Tailwind CSS, shadcn/ui
  Backend           FastAPI
  Authentication    JWT
  Database          PostgreSQL
  Vector Database   Qdrant
  OCR               PaddleOCR
  Parsing           PyMuPDF, pdfplumber, python-docx
  Embeddings        BAAI BGE
  LLM               Gemini / Llama
  Deployment        Docker, Nginx

------------------------------------------------------------------------

# 9. Architectural Principles

-   Modular service-oriented design
-   Separation of concerns
-   Explainable AI
-   Hybrid semantic retrieval
-   Scalable AI services
-   Asynchronous resume processing
-   Secure authentication and authorization
-   Extensible architecture for future integrations

------------------------------------------------------------------------

# 10. Future Expansion

-   Email service integration
-   Calendar integration
-   Video interview analysis
-   Voice transcription
-   Knowledge graph search
-   Enterprise multi-tenancy
-   ATS integrations
