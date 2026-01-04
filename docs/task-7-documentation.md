# Task 7: Architecture & Documentation

## 1. Architecture Overview

### System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    ENTERPRISE AI ENGINE ARCHITECTURE                         │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│   ┌─────────────┐     ┌─────────────────────────────────────────────┐       │
│   │   Client    │     │              API GATEWAY                     │       │
│   │   Apps      │────▶│  - Rate Limiting    - Authentication        │       │
│   └─────────────┘     │  - Request Routing  - CORS                  │       │
│                       └─────────────────────┬───────────────────────┘       │
│                                             │                                │
│   ┌─────────────────────────────────────────┼───────────────────────────┐   │
│   │                         FASTAPI BACKEND                              │   │
│   │                                         │                            │   │
│   │   ┌─────────────────────────────────────▼─────────────────────────┐ │   │
│   │   │                      API LAYER (v1)                            │ │   │
│   │   │  POST /ai/enterprise-assist   POST /ai/data/normalize         │ │   │
│   │   │  GET /ai/departments          GET /ai/confidence-thresholds   │ │   │
│   │   └─────────────────────────────────┬─────────────────────────────┘ │   │
│   │                                     │                                │   │
│   │   ┌─────────────────────────────────▼─────────────────────────────┐ │   │
│   │   │                    SERVICE LAYER                               │ │   │
│   │   │  ┌─────────────┐ ┌─────────────┐ ┌─────────────────────────┐  │ │   │
│   │   │  │ Department  │ │   Intent    │ │   Action                │  │ │   │
│   │   │  │ Classifier  │ │   Analyzer  │ │   Recommender           │  │ │   │
│   │   │  └──────┬──────┘ └──────┬──────┘ └────────────┬────────────┘  │ │   │
│   │   │         │               │                     │               │ │   │
│   │   │         └───────────────┼─────────────────────┘               │ │   │
│   │   │                         │                                     │ │   │
│   │   │                ┌────────▼────────┐                            │ │   │
│   │   │                │   AI ENGINE     │                            │ │   │
│   │   │                │   Orchestrator  │                            │ │   │
│   │   │                └────────┬────────┘                            │ │   │
│   │   └─────────────────────────┼─────────────────────────────────────┘ │   │
│   │                             │                                        │   │
│   │   ┌─────────────────────────▼─────────────────────────────────────┐ │   │
│   │   │                    AGENT LAYER                                 │ │   │
│   │   │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐ │ │   │
│   │   │  │   HR    │ │ Finance │ │  Sales  │ │   Dev   │ │   QA    │ │ │   │
│   │   │  │  Agent  │ │  Agent  │ │  Agent  │ │  Agent  │ │  Agent  │ │ │   │
│   │   │  └─────────┘ └─────────┘ └─────────┘ └─────────┘ └─────────┘ │ │   │
│   │   └───────────────────────────────────────────────────────────────┘ │   │
│   └─────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
│   ┌─────────────────────────────────────────────────────────────────────┐   │
│   │                      EXTERNAL SERVICES                               │   │
│   │                                                                      │   │
│   │   ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌───────────┐  │   │
│   │   │   Groq LLM  │  │   Neon DB   │  │    Redis    │  │  Milvus   │  │   │
│   │   │   API       │  │   (PgSQL)   │  │   Cache     │  │  Vector   │  │   │
│   │   └─────────────┘  └─────────────┘  └─────────────┘  └───────────┘  │   │
│   │                                                                      │   │
│   └─────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. AI Design Decisions

### 2.1 Classification Approach: Semantic Similarity

**Decision**: Use Sentence Transformers (all-MiniLM-L6-v2) for department classification instead of traditional ML models.

**Reasoning**:
- Works with limited training data
- Captures semantic meaning, not just keywords
- Fast inference (~10ms per classification)
- No need for labeled training data - uses department descriptions

**Trade-offs**:
- Slightly less accurate than fine-tuned models
- Depends on quality of department descriptions
- May not capture domain-specific terminology

### 2.2 Intent Analysis: Hybrid Approach

**Decision**: Combine keyword matching with LLM fallback.

**Reasoning**:
- Keywords provide fast, reliable results for common patterns
- LLM handles ambiguous or complex cases
- Reduces API costs by avoiding LLM for simple cases

**Trade-offs**:
- Keyword lists need maintenance
- LLM calls add latency for complex cases

### 2.3 Confidence Scoring Strategy

**Decision**: Weighted aggregation of component confidences.

```
Overall Confidence = 0.4 × Dept + 0.35 × Intent + 0.25 × Action
```

**Reasoning**:
- Department classification influences all downstream decisions
- Intent is critical for action relevance
- Action confidence is derivative of earlier steps

### 2.4 Human-in-the-Loop Triggers

**Decision**: Multi-factor approach to human review triggers.

**Factors**:
1. Confidence below threshold (< 0.7)
2. High-risk action patterns
3. Critical priority requests
4. Finance/HR department sensitivity

---

## 3. API Usage Guide

### 3.1 Main Endpoint

**POST /api/v1/ai/enterprise-assist**

```bash
curl -X POST "http://localhost:8000/api/v1/ai/enterprise-assist" \
  -H "Content-Type: application/json" \
  -d '{
    "request_text": "We need to hire a senior developer for the backend team",
    "current_stage": "Initial"
  }'
```

**Response**:
```json
{
  "request_id": "abc123",
  "department": "HR",
  "intent": "Hiring",
  "recommended_action": "Review job requirements and post position",
  "confidence": 0.87,
  "requires_human_approval": false,
  "explanation": "Overall confidence: 87% (high). Classified as 'HR' with 92% confidence. Intent 'Hiring' identified based on keywords: hire, senior, developer.",
  "confidence_breakdown": {
    "department": 0.92,
    "intent": 0.85,
    "action": 0.82
  },
  "alternative_actions": [
    "Schedule interview",
    "Review resume"
  ],
  "processing_time_ms": 156.3
}
```

### 3.2 Data Normalization

**POST /api/v1/ai/data/normalize**

```bash
curl -X POST "http://localhost:8000/api/v1/ai/data/normalize" \
  -H "Content-Type: application/json" \
  -d '{
    "records": [
      {"request_text": "need to hire developer", "department": "hr"},
      {"request_text": "invoice needs approval", "department": "fin"}
    ]
  }'
```

### 3.3 Error Handling

| Status Code | Meaning | Example |
|------------|---------|---------|
| 200 | Success | Request processed |
| 400 | Bad Request | Invalid input |
| 422 | Validation Error | Missing required field |
| 500 | Server Error | AI engine failure |

---

## 4. Limitations

### Current Limitations

1. **Language Support**: English only
2. **Domain Knowledge**: General enterprise vocabulary; industry-specific terms may need tuning
3. **Context Window**: Single request processing; no conversation history
4. **Accuracy**: ~85-90% for common patterns; lower for ambiguous requests
5. **Latency**: ~150-300ms typical; may increase with LLM calls

### Known Edge Cases

- Very short requests (< 5 words) have lower confidence
- Cross-department requests may be misclassified
- Technical jargon from specific industries not well understood

---

## 5. Future Improvements

### Short-term (Next Quarter)

1. **Multi-language Support**: Add support for major languages
2. **Context Awareness**: Maintain conversation history
3. **Custom Vocabularies**: Department-specific terminology
4. **Batch Optimization**: Parallel processing for batch requests

### Medium-term (6-12 months)

1. **Feedback Learning**: Improve from human approval decisions
2. **Anomaly Detection**: Identify unusual request patterns
3. **Integration APIs**: Connect with ITSM, HRIS systems
4. **Advanced Analytics**: Department performance dashboards

### Long-term (12+ months)

1. **Multi-modal Input**: Support attachments, images
2. **Predictive Routing**: Anticipate request outcomes
3. **Autonomous Actions**: Execute approved actions automatically
4. **Custom Models**: Fine-tuned models per organization
