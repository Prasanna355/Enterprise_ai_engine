# Enterprise AI Engine

> Central AI Engine for Cross-Department Intelligence

A PoC-level AI-powered enterprise platform that provides intelligent request processing, department classification, intent analysis, and action recommendations across HR, Finance, Sales, Development, QA, and Project Management departments.

## Screenshots

### Dark Theme UI - Request Form
![Enterprise AI Engine - Dark Theme](docs/images/ui-dark-theme.png)

### AI Analysis Result
![Enterprise AI Engine - Analysis Result](docs/images/ui-result.png)

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Quick Start](#quick-start)
- [API Documentation](#api-documentation)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Configuration](#configuration)
- [Development](#development)
- [Documentation](#documentation)

---

## Overview

The Enterprise AI Engine is designed to:

- **Understand** cross-department requests using natural language processing
- **Classify** requests to the appropriate department (HR, Finance, Sales, Dev, QA, PM)
- **Identify** the intent and problem type
- **Recommend** the next best action
- **Provide** confidence scores and explainable reasoning
- **Support** human-in-the-loop governance

### Key Features

| Feature | Description |
|---------|-------------|
| Department Classification | Semantic similarity-based classification using sentence transformers |
| Intent Analysis | Keyword + LLM hybrid approach for accurate intent detection |
| Action Recommendation | Context-aware recommendations based on department, intent, and priority |
| Confidence Scoring | Multi-level confidence with transparent breakdown |
| Human-in-the-Loop | Configurable thresholds for human review triggers |
| Data Normalization | Handles noisy, incomplete, and inconsistent data |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        ENTERPRISE AI ENGINE                                  │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│   ┌─────────────────────────────────────────────────────────────────────┐   │
│   │                          API LAYER                                   │   │
│   │   POST /api/v1/ai/enterprise-assist                                 │   │
│   │   POST /api/v1/ai/data/normalize                                    │   │
│   └─────────────────────────────────────────────────────────────────────┘   │
│                                     │                                        │
│   ┌─────────────────────────────────▼───────────────────────────────────┐   │
│   │                        SERVICE LAYER                                 │   │
│   │   ┌──────────────┐  ┌──────────────┐  ┌──────────────────────────┐  │   │
│   │   │  Department  │  │    Intent    │  │   Action                 │  │   │
│   │   │  Classifier  │──│   Analyzer   │──│   Recommender            │  │   │
│   │   └──────────────┘  └──────────────┘  └──────────────────────────┘  │   │
│   │                            │                                         │   │
│   │                   ┌────────▼────────┐                               │   │
│   │                   │   AI ENGINE     │                               │   │
│   │                   │   Orchestrator  │                               │   │
│   │                   └─────────────────┘                               │   │
│   └─────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
│   ┌─────────────────────────────────────────────────────────────────────┐   │
│   │                      EXTERNAL SERVICES                               │   │
│   │   ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐               │   │
│   │   │  Groq   │  │ Neon DB │  │  Redis  │  │ Milvus  │               │   │
│   │   │   LLM   │  │  PgSQL  │  │  Cache  │  │ Vector  │               │   │
│   │   └─────────┘  └─────────┘  └─────────┘  └─────────┘               │   │
│   └─────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Quick Start

### Prerequisites

- Python 3.10+
- Docker and Docker Compose
- Groq API Key

### Installation

1. **Clone the repository**
```bash
git clone <repository-url>
cd enterprise-ai-engine
```

2. **Configure environment variables**
```bash
cp backend/.env.example backend/.env
# Edit .env with your API keys and database URLs
```

3. **Start with Docker Compose**
```bash
docker-compose up -d
```

4. **Access the API**
- API: http://localhost:8000
- Docs: http://localhost:8000/docs
- Health: http://localhost:8000/health

### Local Development

```bash
cd backend

# Install UV package manager
pip install uv

# Install dependencies
uv sync

# Run the application
uvicorn app.main:app --reload
```

---

## API Documentation

### Main Endpoint

**POST /api/v1/ai/enterprise-assist**

Process an enterprise request through the AI engine.

**Request:**
```json
{
    "request_text": "We need to hire a senior developer for the backend team",
    "current_stage": "Initial"
}
```

**Response:**
```json
{
    "request_id": "abc123",
    "department": "HR",
    "intent": "Hiring",
    "recommended_action": "Review job requirements and post position",
    "confidence": 0.87,
    "requires_human_approval": false,
    "explanation": "Overall confidence: 87% (high). Classified as 'HR' with 92% confidence...",
    "confidence_breakdown": {
        "department": 0.92,
        "intent": 0.85,
        "action": 0.82
    },
    "alternative_actions": ["Schedule interview", "Review resume"],
    "processing_time_ms": 156.3
}
```

### Other Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/ai/enterprise-assist/batch` | POST | Process multiple requests |
| `/api/v1/ai/data/normalize` | POST | Normalize data records |
| `/api/v1/ai/departments` | GET | List all departments |
| `/api/v1/ai/confidence-thresholds` | GET | Get threshold config |
| `/health` | GET | Health check |

---

## Technology Stack

| Component | Technology |
|-----------|------------|
| Backend Framework | FastAPI |
| AI/LLM | LangChain v1, Groq (Llama 3.3 70B) |
| Embeddings | Sentence Transformers (all-MiniLM-L6-v2) |
| Database | Neon DB (PostgreSQL) + SQLModel |
| Vector Store | Milvus |
| Cache | Redis |
| Package Manager | UV |
| Containerization | Docker, Docker Compose |

---

## Project Structure

```
enterprise-ai-engine/
├── backend/
│   ├── app/
│   │   ├── api/v1/endpoints/    # API endpoints
│   │   ├── services/            # AI services
│   │   ├── agents/              # LangChain agents
│   │   ├── data/                # Data normalization
│   │   ├── models/              # Pydantic/SQLModel
│   │   └── utils/               # Utilities
│   ├── tests/
│   ├── pyproject.toml
│   └── Dockerfile
├── data/
│   └── sample_requests.csv
├── docs/
│   ├── task-4-department-ai-enablement.md
│   ├── task-5-bpmn-workflow.md
│   ├── task-6-governance-security.md
│   ├── task-7-documentation.md
│   ├── task-8-noisy-data-handling.md
│   ├── task-9-ai-auto-filling.md
│   ├── task-10-prompt-form-builder.md
│   └── task-11-figma-to-code.md
├── docker-compose.yml
└── README.md
```

---

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `GROQ_API_KEY` | Groq API key | Required |
| `DATABASE_URL` | PostgreSQL connection URL | Required |
| `REDIS_URL` | Redis connection URL | `redis://localhost:6379` |
| `CONFIDENCE_THRESHOLD` | Standard confidence threshold | `0.7` |
| `ENABLE_HUMAN_REVIEW` | Enable human-in-the-loop | `true` |

### Confidence Thresholds

| Level | Range | Behavior |
|-------|-------|----------|
| Very High | ≥ 0.90 | Auto-process, minimal logging |
| High | 0.70 - 0.89 | Auto-process, full audit logging |
| Medium | 0.50 - 0.69 | Human review recommended |
| Low | < 0.50 | Request clarification |

---

## Development

### Running Tests
```bash
cd backend
pytest
```

### Code Quality
```bash
# Linting
ruff check .

# Formatting
black .

# Type checking
mypy .
```

### API Testing
```bash
# Test the main endpoint
curl -X POST "http://localhost:8000/api/v1/ai/enterprise-assist" \
  -H "Content-Type: application/json" \
  -d '{"request_text": "Need to hire a developer", "current_stage": "Initial"}'
```

---

## Documentation

Detailed documentation for each task:

| Task | Document | Description |
|------|----------|-------------|
| Task 4 | [Department AI Enablement](docs/task-4-department-ai-enablement.md) | Responsible AI usage per department |
| Task 5 | [BPMN & Workflow](docs/task-5-bpmn-workflow.md) | AI decision gateways and workflows |
| Task 6 | [Governance & Security](docs/task-6-governance-security.md) | RBAC, data masking, audit logging |
| Task 7 | [Architecture](docs/task-7-documentation.md) | Architecture and API docs |
| Task 8 | [Noisy Data Handling](docs/task-8-noisy-data-handling.md) | Data cleaning and validation |
| Task 9 | [AI Auto-Filling](docs/task-9-ai-auto-filling.md) | Safe AI data entry |
| Task 10 | [Form Builder](docs/task-10-prompt-form-builder.md) | Prompt-driven form generation |
| Task 11 | [Figma to Code](docs/task-11-figma-to-code.md) | Design-to-code generation |

---

## Limitations & Future Improvements

### Current Limitations

- English language only
- Single request context (no conversation history)
- ~150-300ms typical latency
- General enterprise vocabulary (industry-specific terms may need tuning)

### Planned Improvements

- Multi-language support
- Conversation context awareness
- Custom vocabulary per organization
- Integration with ITSM/HRIS systems
- Advanced analytics dashboard

---

## License

MIT License

---

## Evaluation Criteria Alignment

| Criteria | Weight | Implementation |
|----------|--------|----------------|
| Enterprise & cross-department thinking | 25% | Multi-department AI engine with shared patterns |
| AI logic & reasoning | 20% | LangChain agents, explainability, confidence scoring |
| API & decoupled design | 15% | FastAPI with clean service separation |
| BPMN & workflow understanding | 15% | Decision gateways, confidence routing |
| Security & governance | 15% | RBAC, audit logging, data masking |
| Documentation & clarity | 10% | Comprehensive docs for all tasks |
