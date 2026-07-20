# HireSense AI - Project Summary & Technology Guide

This document explains what has been developed so far in **HireSense AI** in simple, easy-to-understand language. It details the technologies we chose, why we used them, and how they help build the recruitment platform.

---

## 1. What We Have Built So Far

We have completed the core backend intelligence pipeline (Phases 1, 2, 3 & 4 of the roadmap). Think of this as the "engine room" of HireSense AI:

1. **The Scaffolding (Project Structure):** Setup a clean folder layout separating database models, API routes, configurations, and core validation logic.
2. **The Database Connection:** Created the pipeline to connect our code to the database (configured for SQLite for easy local testing, but ready for PostgreSQL when we deploy).
3. **User Security & Authentication:** 
   - A recruiter can **register** for an account.
   - A recruiter can **login** securely, receiving a temporary secure key (called a **JWT Token**).
   - The app verifies this key on every sensitive request to ensure only logged-in recruiters can access the system.
4. **Job Campaign Management:** Built endpoints that let recruiters create, read, update, and delete hiring campaigns (specifying required skills, experience levels, and custom ranking weights).
5. **Resume Ingestion & In-depth Text Parsing (Phase 3):**
   - Implemented upload routes supporting Word doc (`.docx`) and PDF file formats.
   - Setup a **FastAPI Background Worker queue** to process uploaded files asynchronously. When files are uploaded, recruiters receive a rapid response while the backend parses text using PyMuPDF and python-docx, matches qualifications case-insensitively, extracts contact info, calculates match scoring matrices, and saves candidates in the database.
   - Integrated full support for **Groq API (primary)** and **Google Gemini API (secondary)** to structure plain-text resumes into clean database fields, with automated fail-safe regex fallback routines in case API keys are absent.
6. **Semantic Vector Search & Hybrid Search (Phase 4):**
   - Configured high-dimensional text embeddings (768 dimensions) using Groq (`nomic-embed-text-v1.5`) and Gemini (`embedding-001`) with deterministic offline local fallbacks.
   - Stored candidate embeddings directly in candidate records inside relational tables, enabling immediate deployment without needing external database servers.
   - Built a REST API endpoint (`GET /api/v1/candidates/search`) that runs vector similarity queries across candidates in a campaign. The search utilizes Qdrant if online, and seamlessly falls back to local numpy matrix cosine similarity scans, returning sorted candidate matches instantly.

---

## 2. Our Backend Ingredients (Requirements) & Why We Use Them

Here is a simple breakdown of the Python libraries we installed in our virtual environment, and why they are necessary:

### Core Framework & Server
* **`fastapi`**
  * *What it is:* The framework we use to write backend routes (endpoints like `/register` or `/jobs`).
  * *Why we use it:* It is extremely fast, modern, and automatically generates interactive test documentation (Swagger UI) at `http://localhost:8000/docs`.
* **`uvicorn`**
  * *What it is:* The web server that hosts our FastAPI application.
  * *Why we use it:* FastAPI is just code; it needs a server to listen to incoming requests from browsers. Uvicorn acts as that listener.

### Database & Configurations
* **`sqlalchemy`**
  * *What it is:* An Object-Relational Mapper (ORM).
  * *Why we use it:* Instead of writing raw SQL commands (like `INSERT INTO users...`), SQLAlchemy allows us to interact with the database using simple Python code (like `db.add(new_user)`). It acts as a translator between Python and database servers.
* **`pydantic` & `pydantic-settings`**
  * *What it is:* Data validation libraries.
  * *Why we use it:* Pydantic ensures that data sent to our API is correct (e.g. checks if a number is actually a number, or if fields are missing). `pydantic-settings` helps us read configurations (like secret tokens) safely from a `.env` file.
* **`python-dotenv`**
  * *What it is:* A tool to load settings from a `.env` file.
  * *Why we use it:* It prevents us from hardcoding sensitive items (like API keys) directly in our source code.

### Security & Accounts
* **`bcrypt`**
  * *What it is:* A secure password hashing library.
  * *Why we use it:* We must **never** store passwords in plain text in a database in case of security breaches. Bcrypt encrypts the password into a secure hash (a long scramble of characters) that cannot be reversed.
* **`python-jose`**
  * *What it is:* A library to generate JSON Web Tokens (JWTs).
  * *Why we use it:* When a recruiter logs in, we give them a signed token. For subsequent requests, the browser sends this token, allowing the backend to immediately confirm their identity without them needing to type their password again.
* **`email-validator`**
  * *What it is:* An email address verifier.
  * *Why we use it:* It guarantees that a user registers with a syntactically correct email format (like `name@company.com`).

### File Uploads & Ingestion
* **`python-multipart`**
  * *What it is:* A library that parses multi-part requests.
  * *Why we use it:* Required by FastAPI to process physical file uploads, such as when a recruiter uploads resumes.

### Resume Parsers (Ready for Phase 3)
* **`pymupdf` (also known as fitz) & `pdfplumber`**
  * *What it is:* PDF readers.
  * *Why we use it:* Most resumes are in PDF format. These libraries open the PDF files and extract the raw text so our AI pipelines can analyze them.
* **`python-docx`**
  * *What it is:* Word Document (.docx) reader.
  * *Why we use it:* Enables the system to support resumes uploaded in Microsoft Word formats.

* **`httpx`**
  * *What it is:* A library to make outbound web requests.
  * *Why we use it:* Allows our backend to talk to external AI services:
    - **Groq API** (Primary): Leverages LPU speeds and open-source models like Llama 3 for ultra-fast, structured JSON parsing.
    - **Google Gemini API** (Secondary): Serves as a fallback for high-quality structured extraction and generating interview kits.

---

## 3. Phase 3 Detail Guide: Resume Ingestion & Parsing

In this phase, we implemented the system to accept resume files and break them down into structured information. Here are the core keywords and what they mean:

### Key Terms & Definitions:
* **Asynchronous Processing:**
  * *What it is:* Performing slow calculations in the background so the user doesn't have to wait.
  * *How we use it:* Uploading a file and parsing it takes time. When a recruiter uploads 50 resumes, we instantly return a success message ("Files received!"). In the background, the server handles them one by one. The recruiter doesn't experience any browser freeze or lag.
* **FastAPI BackgroundTasks:**
  * *What it is:* A built-in FastAPI tool to queue and run background operations.
  * *How we use it:* We offload the resume parsing function (`bg_parse_resume`) onto this background thread right after saving the uploaded files to disk.
* **PyMuPDF (`fitz`) & `python-docx`:**
  * *What it is:* Python libraries that open and read PDF and Word files.
  * *How we use it:* We use them to extract raw, unformatted text from uploaded resumes before sending them to the AI parser.
* **Groq API & Llama-3.3-70b-versatile:**
  * *What it is:* A high-speed AI inference platform (Groq) running Meta's Llama 3.3 model.
  * *How we use it:* We feed the raw text of the resume to this model and instruct it to identify the candidate's name, email, skills, experience, and education history.
* **Structured JSON Schema (Response Format):**
  * *What it is:* Forcing the AI model to return data in a specific rigid formatting layout instead of free-flowing sentences.
  * *How we use it:* By providing a JSON schema to the AI API, it guarantees the candidate profile is returned as a clean dictionary that maps exactly to our database fields.
* **Fallback Regex Parser:**
  * *What it is:* A local, code-based backup parsing routine using regular expressions (regex).
  * *How we use it:* If your internet is down, or if the Groq API key is inactive, this code scans the raw text to pick up email formats, phone numbers, and common pre-defined skill matches so the ingestion doesn't crash.
* **Skill Overlap Score:**
  * *What it is:* A simple initial metric matching an applicant's skills to the campaign requirements.
  * *How we use it:* If a campaign requires `["Python", "FastAPI"]` and the candidate's resume contains both, they receive a `100.0%` overlap score.

---

## 4. Phase 4 Detail Guide: Vector Embeddings & Hybrid Search

This phase is **fully implemented** and verified. Instead of simple keyword matching, we support **semantic understanding** and **hybrid ranking**. Here are the concepts and keywords:

### Key Terms & Definitions:
* **Vector Embeddings:**
  * *What it is:* Representing profiles or search queries as arrays of floating-point numbers (vectors).
  * *How we use it:* We generate high-quality candidate vectors using Groq (`nomic-embed-text-v1.5`) and Gemini (`embedding-001`), with deterministic local NumPy fallbacks.
* **Qdrant (Vector Database):**
  * *What it is:* A database optimized to store and quickly search vectors.
  * *How we use it:* We index applicant vectors in Qdrant collections using pre-filtering payloads (campaign ID, experience boundaries) and fall back to NumPy local matrix calculations offline.
* **Cosine Similarity:**
  * *What it is:* A mathematical formula to calculate the closeness between two vectors.
  * *How we use it:* Yields a score of `1.0` for identical matches down to `0.0` for unrelated matches.
* **Hybrid Score & Custom Ranking Weights:**
  * *What it is:* A scoring system combining semantic similarity, skills overlap, and experience years.
  * *How we use it:* Normalized weights configured per job campaign (`custom_weightage`) resolve coefficients dynamically (defaulting to 30% semantic, 30% skills, 15% experience, 10% education, 10% projects, 5% certifications).
* **Search Parameter Configurations:**
  * *What it is:* Settings files managing search thresholds, limits, and default providers.
  * *How we use it:* Configurations are parsed directly from environment settings (`config.py`).
* **Health Check Probes:**
  * *What it is:* Probes to inspect service connections.
  * *How we use it:* Ingested through `/api/v1/health` verifying Groq, Gemini, and Qdrant database status.
* **Explainability Scorecard:**
  * *What it is:* Human-readable matching justifications.
  * *How we use it:* Exposed through `/api/v1/candidates/{id}/explain` mapping strengths, gaps, and AI match summaries.



