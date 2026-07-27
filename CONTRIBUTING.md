# Contributing to HireSense AI

Thank you for your interest in contributing to **HireSense AI**! We welcome contributions from developers, recruiters, AI researchers, and DevOps engineers.

---

## 🛠 Development Setup

### Prerequisites
- **Python 3.11+**
- **Node.js 18+** and **npm**
- **Docker Desktop** (for PostgreSQL and Qdrant Vector Engine)
- **Groq API Key**

### 1. Clone & Set Up Backend
```bash
git clone https://github.com/your-username/HireSense.git
cd HireSense

# Set up Python virtual environment
python3 -m venv backend/.venv
source backend/.venv/bin/activate
pip install -r backend/requirements.txt

# Copy environment variables
cp .env.example .env
```

### 2. Set Up Frontend
```bash
cd frontend
npm install
```

### 3. Run Development Servers
```bash
# Terminal 1: Backend FastAPI Server
uvicorn backend.app.main:app --reload --port 8000

# Terminal 2: Frontend Vite App
cd frontend && npm run dev
```

Visit `http://localhost:3001` in your browser.

---

## 🔀 Branch Strategy & Pull Requests

1. **Fork the Repository** and create a descriptive branch:
   ```bash
   git checkout -b feature/your-feature-name
   ```
2. **Follow Coding Standards**:
   - Python: Flake8 / Black guidelines, type hints on function signatures.
   - React/TypeScript: Functional components with explicit interfaces.
3. **Run Verification Suite**:
   ```bash
   python backend/test_e2e_workflow.py
   ```
4. **Submit a Pull Request** targeting the `docker-integration` or `main` branch with detailed descriptions of changes and tests performed.

---

## 📜 Code of Conduct

All contributors are expected to follow our [Code of Conduct](CODE_OF_CONDUCT.md). Please report any unacceptable behavior to the project maintainers.
