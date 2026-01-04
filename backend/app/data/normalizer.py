"""
Task 1: Data Normalization Module

Handles:
- Missing or incorrect department values
- Terminology normalization across departments
- Handling ambiguous entries with confidence scoring
"""

import re
from typing import Dict, List, Optional, Tuple
from difflib import SequenceMatcher
from datetime import datetime

from app.config import DEPARTMENTS, DEPARTMENT_DESCRIPTIONS


class DataNormalizer:
    """
    Data normalization pipeline for enterprise requests.

    Assumptions (as required by Task 1):
    1. Department names may have typos, abbreviations, or variations
    2. Missing departments can be inferred from request text
    3. Terminology may vary across departments (e.g., "bug" vs "issue" vs "defect")
    4. Dates may be in various formats
    5. Priority values may be inconsistent
    """

    # Department name variations and aliases
    DEPARTMENT_ALIASES = {
        "HR": ["hr", "human resources", "human resource", "h.r.", "h.r", "personnel", "people ops", "people operations"],
        "Finance": ["finance", "fin", "accounting", "accounts", "financial", "treasury", "f&a"],
        "Sales": ["sales", "business development", "bd", "biz dev", "commercial", "revenue"],
        "Development": ["development", "dev", "engineering", "eng", "software", "tech", "it", "developers", "software development"],
        "QA": ["qa", "quality assurance", "quality", "testing", "test", "qc", "quality control"],
        "Project Management": ["project management", "pm", "pmo", "project mgmt", "projects", "program management"]
    }

    # Priority normalization
    PRIORITY_ALIASES = {
        "Low": ["low", "l", "minor", "trivial", "p4", "p3"],
        "Medium": ["medium", "med", "m", "normal", "moderate", "p2"],
        "High": ["high", "h", "major", "important", "p1"],
        "Critical": ["critical", "crit", "urgent", "blocker", "emergency", "p0", "highest"]
    }

    # Stage normalization
    STAGE_ALIASES = {
        "Initial": ["initial", "new", "open", "created", "submitted", "start"],
        "In Progress": ["in progress", "in-progress", "ongoing", "active", "working", "processing"],
        "Review": ["review", "reviewing", "pending review", "under review", "awaiting review"],
        "Approval": ["approval", "pending approval", "awaiting approval", "needs approval"],
        "Completed": ["completed", "complete", "done", "closed", "resolved", "finished"]
    }

    # Keywords for department inference
    DEPARTMENT_KEYWORDS = {
        "HR": ["hire", "hiring", "recruit", "resume", "candidate", "employee", "leave", "vacation",
               "onboarding", "performance", "benefits", "training", "salary", "payroll", "termination"],
        "Finance": ["invoice", "budget", "expense", "payment", "reimbursement", "audit", "financial",
                    "vendor", "purchase", "cost", "revenue", "accounting", "tax", "compliance"],
        "Sales": ["lead", "deal", "customer", "client", "quote", "proposal", "contract", "pipeline",
                  "prospect", "opportunity", "discount", "pricing", "commission", "territory"],
        "Development": ["code", "bug", "feature", "deploy", "api", "database", "server", "frontend",
                        "backend", "pull request", "merge", "branch", "release", "sprint", "technical"],
        "QA": ["test", "testing", "quality", "automation", "coverage", "regression", "defect",
               "scenario", "test case", "manual", "automated", "selenium", "cypress"],
        "Project Management": ["project", "timeline", "milestone", "deadline", "resource", "risk",
                               "stakeholder", "status", "sprint planning", "retrospective", "blocker"]
    }

    def __init__(self):
        self.normalization_log: List[str] = []

    def normalize_department(self, department: Optional[str], request_text: str = "") -> Tuple[str, float, List[str]]:
        """
        Normalize department name with confidence scoring.

        Returns:
            Tuple of (normalized_department, confidence, notes)
        """
        notes = []

        # Case 1: Department is provided
        if department and department.strip():
            dept_lower = department.lower().strip()

            # Check for exact match (case-insensitive)
            for std_dept in DEPARTMENTS:
                if dept_lower == std_dept.lower():
                    return std_dept, 1.0, ["Exact match"]

            # Check aliases
            for std_dept, aliases in self.DEPARTMENT_ALIASES.items():
                if dept_lower in aliases:
                    notes.append(f"Normalized '{department}' to '{std_dept}' via alias")
                    return std_dept, 0.95, notes

            # Fuzzy matching
            best_match, similarity = self._fuzzy_match_department(department)
            if similarity > 0.7:
                notes.append(f"Fuzzy matched '{department}' to '{best_match}' (similarity: {similarity:.2f})")
                return best_match, similarity, notes

        # Case 2: Infer from request text
        if request_text:
            inferred_dept, confidence = self._infer_department_from_text(request_text)
            if inferred_dept:
                notes.append(f"Inferred department '{inferred_dept}' from request text (confidence: {confidence:.2f})")
                return inferred_dept, confidence, notes

        # Case 3: Unable to determine
        notes.append("Unable to determine department - defaulting to 'Project Management'")
        return "Project Management", 0.3, notes

    def _fuzzy_match_department(self, department: str) -> Tuple[str, float]:
        """Find best fuzzy match for department name"""
        dept_lower = department.lower().strip()
        best_match = None
        best_similarity = 0.0

        for std_dept in DEPARTMENTS:
            # Check main name
            similarity = SequenceMatcher(None, dept_lower, std_dept.lower()).ratio()
            if similarity > best_similarity:
                best_similarity = similarity
                best_match = std_dept

            # Check aliases
            for alias in self.DEPARTMENT_ALIASES.get(std_dept, []):
                similarity = SequenceMatcher(None, dept_lower, alias.lower()).ratio()
                if similarity > best_similarity:
                    best_similarity = similarity
                    best_match = std_dept

        return best_match or "Project Management", best_similarity

    def _infer_department_from_text(self, text: str) -> Tuple[Optional[str], float]:
        """Infer department from request text using keyword matching"""
        text_lower = text.lower()
        scores = {}

        for dept, keywords in self.DEPARTMENT_KEYWORDS.items():
            score = sum(1 for kw in keywords if kw in text_lower)
            if score > 0:
                scores[dept] = score

        if not scores:
            return None, 0.0

        # Get department with highest score
        best_dept = max(scores, key=scores.get)
        max_score = scores[best_dept]

        # Calculate confidence based on keyword matches
        # More matches = higher confidence, but cap at 0.85 for inference
        confidence = min(0.85, 0.4 + (max_score * 0.1))

        return best_dept, confidence

    def normalize_priority(self, priority: Optional[str]) -> Tuple[str, List[str]]:
        """Normalize priority value"""
        notes = []

        if not priority or not priority.strip():
            notes.append("Missing priority - defaulting to 'Medium'")
            return "Medium", notes

        priority_lower = priority.lower().strip()

        for std_priority, aliases in self.PRIORITY_ALIASES.items():
            if priority_lower in aliases or priority_lower == std_priority.lower():
                if priority_lower != std_priority.lower():
                    notes.append(f"Normalized priority '{priority}' to '{std_priority}'")
                return std_priority, notes

        notes.append(f"Unknown priority '{priority}' - defaulting to 'Medium'")
        return "Medium", notes

    def normalize_stage(self, stage: Optional[str]) -> Tuple[str, List[str]]:
        """Normalize workflow stage"""
        notes = []

        if not stage or not stage.strip():
            notes.append("Missing stage - defaulting to 'Initial'")
            return "Initial", notes

        stage_lower = stage.lower().strip()

        for std_stage, aliases in self.STAGE_ALIASES.items():
            if stage_lower in aliases or stage_lower == std_stage.lower():
                if stage_lower != std_stage.lower():
                    notes.append(f"Normalized stage '{stage}' to '{std_stage}'")
                return std_stage, notes

        notes.append(f"Unknown stage '{stage}' - defaulting to 'Initial'")
        return "Initial", notes

    def normalize_date(self, date_str: Optional[str]) -> Tuple[str, List[str]]:
        """Normalize date to ISO format"""
        notes = []

        if not date_str or not date_str.strip():
            now = datetime.utcnow().isoformat()
            notes.append(f"Missing date - using current timestamp")
            return now, notes

        # Try various date formats
        date_formats = [
            "%Y-%m-%d",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%dT%H:%M:%SZ",
            "%Y-%m-%d %H:%M:%S",
            "%d/%m/%Y",
            "%m/%d/%Y",
            "%d-%m-%Y",
            "%m-%d-%Y",
            "%B %d, %Y",
            "%b %d, %Y",
        ]

        for fmt in date_formats:
            try:
                parsed = datetime.strptime(date_str.strip(), fmt)
                iso_date = parsed.isoformat()
                if date_str.strip() != iso_date:
                    notes.append(f"Normalized date '{date_str}' to ISO format")
                return iso_date, notes
            except ValueError:
                continue

        # If all formats fail, return as-is with note
        notes.append(f"Could not parse date '{date_str}' - keeping original")
        return date_str, notes

    def normalize_text(self, text: str) -> Tuple[str, List[str]]:
        """Clean and normalize request text"""
        notes = []
        original = text

        if not text or not text.strip():
            return "", ["Empty text"]

        # Remove excessive whitespace
        text = " ".join(text.split())

        # Remove special characters that might cause issues (but keep punctuation)
        text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', '', text)

        # Trim to reasonable length
        if len(text) > 5000:
            text = text[:5000]
            notes.append("Text truncated to 5000 characters")

        if text != original:
            notes.append("Text cleaned (whitespace normalized, special chars removed)")

        return text, notes

    def normalize_record(self, record: Dict) -> Dict:
        """Normalize a complete data record"""
        all_notes = []

        # Normalize text first (needed for department inference)
        request_text, text_notes = self.normalize_text(record.get("request_text", ""))
        all_notes.extend(text_notes)

        # Normalize department
        department, dept_confidence, dept_notes = self.normalize_department(
            record.get("department"),
            request_text
        )
        all_notes.extend(dept_notes)

        # Normalize other fields
        priority, priority_notes = self.normalize_priority(record.get("priority"))
        all_notes.extend(priority_notes)

        stage, stage_notes = self.normalize_stage(record.get("current_stage"))
        all_notes.extend(stage_notes)

        created_date, date_notes = self.normalize_date(record.get("created_date"))
        all_notes.extend(date_notes)

        # Generate request_id if missing
        request_id = record.get("request_id")
        if not request_id:
            import uuid
            request_id = str(uuid.uuid4())
            all_notes.append("Generated new request_id")

        return {
            "request_id": request_id,
            "department": department,
            "department_confidence": dept_confidence,
            "request_text": request_text,
            "current_stage": stage,
            "priority": priority,
            "recommended_action": record.get("recommended_action"),
            "created_date": created_date,
            "normalization_notes": all_notes,
            "is_duplicate": False,
            "duplicate_of": None
        }

    def normalize_batch(self, records: List[Dict]) -> List[Dict]:
        """Normalize a batch of records"""
        return [self.normalize_record(record) for record in records]
