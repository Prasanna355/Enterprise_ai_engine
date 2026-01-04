# Task 8: Handling Unwanted or Noisy Data in Enterprise AI Systems

## Question

In enterprise applications, AI systems often receive unwanted, noisy, or irrelevant data such as free-text user inputs, duplicated records, system logs, or copy-paste errors. How would you design an AI pipeline to handle noisy data effectively?

---

## 1. Data Cleaning and Preprocessing Techniques

### 1.1 Text Cleaning Pipeline

```python
class TextCleaningPipeline:
    """
    Multi-stage text cleaning for enterprise requests
    """

    def clean(self, text: str) -> str:
        # Stage 1: Remove HTML/XML tags
        text = self.remove_html_tags(text)

        # Stage 2: Normalize Unicode characters
        text = self.normalize_unicode(text)

        # Stage 3: Remove control characters
        text = self.remove_control_chars(text)

        # Stage 4: Normalize whitespace
        text = self.normalize_whitespace(text)

        # Stage 5: Mask sensitive data
        text = self.mask_pii(text)

        return text
```

### 1.2 Duplicate Detection

**Exact Duplicate Detection**:
- Hash-based comparison using MD5/SHA256
- Fast O(1) lookup with hash set

**Fuzzy Duplicate Detection**:
- Levenshtein distance for string similarity
- Jaccard similarity for word sets
- Sentence embeddings for semantic similarity

```python
def detect_duplicates(records: List[Dict], threshold: float = 0.85):
    """
    Detect duplicates using both exact and fuzzy matching
    """
    exact_hashes = set()
    seen_texts = {}

    for record in records:
        # Exact match check
        text_hash = hash_text(record['text'])
        if text_hash in exact_hashes:
            record['is_duplicate'] = True
            continue

        exact_hashes.add(text_hash)

        # Fuzzy match check
        for existing_text, existing_id in seen_texts.items():
            similarity = compute_similarity(record['text'], existing_text)
            if similarity >= threshold:
                record['is_duplicate'] = True
                record['duplicate_of'] = existing_id
                break
```

### 1.3 Missing Value Handling

| Field Type | Strategy | Example |
|------------|----------|---------|
| Department | Infer from text | Keywords → Department mapping |
| Priority | Default value | "Medium" as default |
| Date | Current timestamp | Use request time |
| Stage | First stage | "Initial" as default |

---

## 2. AI Input Validation Before Processing

### 2.1 Validation Layers

```
┌─────────────────────────────────────────────────────────────────┐
│                    INPUT VALIDATION PIPELINE                     │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   ┌─────────────────┐                                           │
│   │ Layer 1: Format │  - JSON schema validation                 │
│   │   Validation    │  - Required field checks                  │
│   └────────┬────────┘  - Data type enforcement                  │
│            │                                                     │
│            ▼                                                     │
│   ┌─────────────────┐                                           │
│   │ Layer 2: Content│  - Length constraints                     │
│   │   Validation    │  - Character set validation               │
│   └────────┬────────┘  - Injection prevention                   │
│            │                                                     │
│            ▼                                                     │
│   ┌─────────────────┐                                           │
│   │ Layer 3: Quality│  - Minimum word count                     │
│   │   Validation    │  - Language detection                     │
│   └────────┬────────┘  - Gibberish detection                    │
│            │                                                     │
│            ▼                                                     │
│   ┌─────────────────┐                                           │
│   │ Layer 4: Business│ - Domain-specific rules                  │
│   │   Validation    │  - Cross-field validation                 │
│   └─────────────────┘  - Historical pattern check               │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 2.2 Quality Scoring

```python
def calculate_input_quality(text: str) -> float:
    """
    Score input quality from 0.0 to 1.0
    """
    scores = {
        'length': score_length(text),           # 0.0-1.0
        'coherence': score_coherence(text),     # 0.0-1.0
        'language': score_language(text),       # 0.0-1.0
        'specificity': score_specificity(text)  # 0.0-1.0
    }

    weights = {
        'length': 0.2,
        'coherence': 0.3,
        'language': 0.2,
        'specificity': 0.3
    }

    return sum(s * weights[k] for k, s in scores.items())
```

---

## 3. Confidence Scores and Thresholds

### 3.1 Multi-Level Confidence System

```
┌─────────────────────────────────────────────────────────────────┐
│                  CONFIDENCE-BASED ROUTING                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   Input Quality Score                                            │
│         │                                                        │
│         ▼                                                        │
│   ┌─────────────┐                                               │
│   │  Score ≥ 0.8│───▶ High Quality ───▶ Process with AI        │
│   └─────────────┘                                               │
│         │                                                        │
│         ▼                                                        │
│   ┌─────────────┐                                               │
│   │ 0.5 ≤ S <0.8│───▶ Medium Quality ─▶ Process + Flag Review  │
│   └─────────────┘                                               │
│         │                                                        │
│         ▼                                                        │
│   ┌─────────────┐                                               │
│   │ 0.3 ≤ S <0.5│───▶ Low Quality ────▶ Request Clarification  │
│   └─────────────┘                                               │
│         │                                                        │
│         ▼                                                        │
│   ┌─────────────┐                                               │
│   │  Score < 0.3│───▶ Reject ─────────▶ Return Error           │
│   └─────────────┘                                               │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 3.2 Threshold Configuration

```yaml
confidence_thresholds:
  input_quality:
    high: 0.8
    medium: 0.5
    low: 0.3

  ai_classification:
    auto_approve: 0.9
    standard: 0.7
    review_required: 0.5

  combined:
    process: 0.6  # Both input quality and AI confidence
    reject: 0.3
```

---

## 4. Human Review Triggers

### 4.1 Trigger Conditions

| Trigger | Condition | Action |
|---------|-----------|--------|
| Low Confidence | AI confidence < 0.7 | Route to specialist |
| Anomaly Detected | Pattern differs from norm | Flag for review |
| Sensitive Content | PII detected after masking | Escalate |
| First Occurrence | New pattern/category | Human classification |
| High Stakes | Financial/HR decision | Mandatory review |

### 4.2 Review Workflow

```
┌─────────────────────────────────────────────────────────────────┐
│                    HUMAN REVIEW PROCESS                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   ┌─────────────────┐                                           │
│   │ Review Triggered│                                           │
│   └────────┬────────┘                                           │
│            │                                                     │
│            ▼                                                     │
│   ┌─────────────────┐                                           │
│   │ Assign Reviewer │ Based on:                                 │
│   │                 │ - Department                               │
│   │                 │ - Expertise                                │
│   │                 │ - Availability                             │
│   └────────┬────────┘                                           │
│            │                                                     │
│            ▼                                                     │
│   ┌─────────────────┐                                           │
│   │ Review Interface│ Shows:                                    │
│   │                 │ - Original request                         │
│   │                 │ - AI analysis                              │
│   │                 │ - Confidence breakdown                     │
│   │                 │ - Similar past cases                       │
│   └────────┬────────┘                                           │
│            │                                                     │
│            ▼                                                     │
│   ┌─────────────────┐                                           │
│   │ Reviewer Action │                                           │
│   │  - Approve      │                                           │
│   │  - Modify       │                                           │
│   │  - Reject       │                                           │
│   │  - Request Info │                                           │
│   └────────┬────────┘                                           │
│            │                                                     │
│            ▼                                                     │
│   ┌─────────────────┐                                           │
│   │ Feedback Loop   │ Update AI model with decision             │
│   └─────────────────┘                                           │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 5. Complete Pipeline Design

```python
class EnterpriseDataPipeline:
    """
    Complete pipeline for handling noisy enterprise data
    """

    def __init__(self):
        self.cleaner = TextCleaningPipeline()
        self.validator = InputValidator()
        self.deduplicator = DuplicateDetector()
        self.ai_engine = AIEngine()

    def process(self, request: dict) -> ProcessingResult:
        # Step 1: Clean input
        cleaned = self.cleaner.clean(request['text'])

        # Step 2: Validate
        validation_result = self.validator.validate(cleaned)
        if not validation_result.is_valid:
            return ProcessingResult(
                status='rejected',
                reason=validation_result.errors
            )

        # Step 3: Check for duplicates
        dup_check = self.deduplicator.check(cleaned)
        if dup_check.is_duplicate:
            return ProcessingResult(
                status='duplicate',
                original_id=dup_check.original_id
            )

        # Step 4: AI processing
        ai_result = self.ai_engine.process(cleaned)

        # Step 5: Determine routing
        if ai_result.confidence < 0.5:
            return ProcessingResult(
                status='needs_clarification',
                ai_result=ai_result
            )
        elif ai_result.confidence < 0.7 or ai_result.requires_review:
            return ProcessingResult(
                status='human_review',
                ai_result=ai_result
            )
        else:
            return ProcessingResult(
                status='processed',
                ai_result=ai_result
            )
```

---

## 6. Summary

### Key Principles

1. **Defense in Depth**: Multiple validation layers catch different issues
2. **Fail Gracefully**: Poor quality data triggers clarification, not crashes
3. **Learn from Corrections**: Human feedback improves future handling
4. **Transparent Decisions**: Always explain why data was flagged or rejected
5. **Configurable Thresholds**: Business can adjust sensitivity as needed
