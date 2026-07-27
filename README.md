# 🤖 HireSense AI — Enterprise Autonomous AI Recruitment Platform

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18+-61DAFB?logo=react&logoColor=black)](https://react.dev)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.0+-3178C6?logo=typescript&logoColor=white)](https://typescriptlang.org)
[![Qdrant](https://img.shields.io/badge/VectorDB-Qdrant-red?logo=qdrant&logoColor=white)](https://qdrant.tech)
[![Groq](https://img.shields.io/badge/LLM-Groq_Llama_3.3_70B-orange)](https://groq.com)

**HireSense AI** is an end-to-end, production-ready AI Recruitment Platform designed to automate candidate resume ingestion, semantic vector retrieval, mathematical role-fit evaluation, ATS workflow tracking, and candidate interview loop generation.

Built with **FastAPI**, **React 18**, **PostgreSQL / Supabase**, **Qdrant Vector DB**, and **Groq Llama-3.3-70B**.

---

## 🌟 Key Features

### 1. 📊 Deterministic 9-Component Candidate Scoring Engine
Unlike naive prompt wrapper tools that produce erratic LLM scores, HireSense AI uses Python-driven mathematical scoring across 9 evidence-backed dimensions:
- **Domain Compatibility (30%)**: Matches canonical domains with automated penalty scaling.
- **Technical Skills Alignment (20%)**: Evaluates mandatory vs preferred skill overlap.
- **Project Relevance (15%)**: Analyzes portfolio projects and technology stacks.
- **Experience Depth (10%)**: Measures years of relevant industrial & internship experience.
- **Semantic Vector Similarity (10%)**: High-dimensional cosine similarity via Qdrant/NumPy embeddings.
- **Academic Degree Alignment (5%)**: Verifies educational background and major alignment.
- **Certifications (4%)**: Checks recognized technical certifications.
- **CGPA & Academic Performance (3%)**: Extracts and evaluates GPA / percentage metrics.
- **Resume Quality (2%)**: Inspects ATS formatting, grammar, and structural clarity.

### 2. 🚨 Domain Mismatch Penalty Engine
Applies automated score scaling for candidates whose background fundamentally mismatches the job requirements (e.g. Mechanical/Mechatronics candidate applying for an AI/ML role):
- **Severe Domain Mismatch (`< 25` domain score)**: 45% score reduction penalty.
- **Moderate Domain Mismatch (`< 50` domain score)**: 25% score reduction penalty.

### 3. 💬 RecruiterGPT AI Copilot
An embedded talent assistant powered by `llama-3.3-70b-versatile` with real-time workspace context. Supports multi-key failover (`GROQ_SECONDARY_API_KEY`) for 99.9% uptime.

### 4. 🗂 ATS Workflow & Kanban Pipeline
Drag-and-drop applicant status tracking across 10 stages: `Applied`, `Resume Uploaded`, `AI Screening`, `Shortlisted`, `Technical Interview`, `Hiring Manager Interview`, `HR Interview`, `Offer Extended`, `Hired`, `Rejected`.

### 5. 🔍 Hybrid Semantic Vector Search
Real-time natural language semantic candidate search powered by Qdrant HNSW vector indexes with local NumPy Cosine Similarity fallback.

---

## ⚙️ Architecture & Tech Stack

```
                       ┌──────────────────────────────────────┐
                       │          React 18 + Vite             │
                       │    TailwindCSS / Lucide Icons        │
                       └──────────────────┬───────────────────┘
                                          │  HTTP / REST API
                                          ▼
                       ┌──────────────────────────────────────┐
                       │           FastAPI Gateway            │
                       │       (Python 3.11 Async Engine)      │
                       └──────┬───────────────────────┬───────┘
                              │                       │
           ┌──────────────────┴──┐                 ┌──┴──────────────────┐
           ▼                     ▼                 ▼                     ▼
┌──────────────────┐  ┌──────────────────┐  ┌──────────────┐  ┌──────────────────┐
│  Groq LLM Engine │  │ Qdrant Vector DB │  │ PostgreSQL   │  │ Supabase Storage │
│ (Llama-3.3-70B)  │  │ (Cosine Embeds)  │  │ (Relational) │  │  (Resume PDFs)   │
└──────────────────┘  └──────────────────┘  └──────────────┘  └──────────────────┘
```

---

## 🚀 Quickstart Guide

### Prerequisites
- **Python 3.11+**
- **Node.js 18+**
- **Docker Desktop** (optional, for local PostgreSQL and Qdrant)

### 1. Repository Setup
```bash
git clone https://github.com/your-username/HireSense.git
cd HireSense
```

### 2. Backend Setup
```bash
# Initialize Python Virtual Environment
python3 -m venv backend/.venv
source backend/.venv/bin/activate
pip install -r backend/requirements.txt

# Configure Environment Variables
cp .env.example .env

# Run FastAPI Server
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open **`http://localhost:3001`** in your browser.

---

## 🧪 Verification & End-to-End Testing

Run the automated E2E platform test suite:
```bash
python backend/test_e2e_workflow.py
```

Expected output:
```text
✅ Auth Login: Success
✅ Job Campaign Creation: HTTP 201
✅ Batch Resume Upload & Ingestion: HTTP 202
✅ Scoring Engine: Evaluated 9 components
✅ Semantic Vector Search: Success
✅ RecruiterGPT Copilot: Verified
```

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).
