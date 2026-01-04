"""
Task 1: Data Cleaning Module

Handles:
- Duplicate detection and removal
- Text cleaning and sanitization
- Handling ambiguous entries
"""

import re
import hashlib
from typing import Dict, List, Set, Tuple, Optional
from difflib import SequenceMatcher


class DataCleaner:
    """
    Data cleaning pipeline for enterprise requests.

    Features:
    - Exact duplicate detection (based on hash)
    - Fuzzy duplicate detection (based on text similarity)
    - Text sanitization and cleaning
    - Ambiguous entry handling
    """

    def __init__(self, similarity_threshold: float = 0.85):
        """
        Initialize the data cleaner.

        Args:
            similarity_threshold: Threshold for fuzzy duplicate detection (0.0 - 1.0)
        """
        self.similarity_threshold = similarity_threshold
        self.seen_hashes: Set[str] = set()
        self.seen_texts: Dict[str, str] = {}  # text -> request_id mapping

    def _compute_hash(self, text: str, department: str) -> str:
        """Compute hash for exact duplicate detection"""
        normalized = f"{text.lower().strip()}|{department.lower().strip()}"
        return hashlib.md5(normalized.encode()).hexdigest()

    def _compute_text_similarity(self, text1: str, text2: str) -> float:
        """Compute similarity between two texts"""
        return SequenceMatcher(None, text1.lower(), text2.lower()).ratio()

    def clean_text(self, text: str) -> str:
        """
        Clean and sanitize text.

        Operations:
        - Remove control characters
        - Normalize whitespace
        - Remove HTML tags (if any)
        - Handle common encoding issues
        """
        if not text:
            return ""

        # Remove HTML tags
        text = re.sub(r'<[^>]+>', '', text)

        # Remove control characters except newlines and tabs
        text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', '', text)

        # Normalize Unicode characters
        text = text.encode('utf-8', errors='ignore').decode('utf-8')

        # Normalize whitespace
        text = ' '.join(text.split())

        # Remove leading/trailing whitespace
        text = text.strip()

        return text

    def is_exact_duplicate(self, text: str, department: str) -> Tuple[bool, Optional[str]]:
        """
        Check if record is an exact duplicate.

        Returns:
            Tuple of (is_duplicate, duplicate_hash)
        """
        record_hash = self._compute_hash(text, department)

        if record_hash in self.seen_hashes:
            return True, record_hash

        self.seen_hashes.add(record_hash)
        return False, None

    def find_fuzzy_duplicate(self, text: str, request_id: str) -> Tuple[bool, Optional[str], float]:
        """
        Find fuzzy duplicates based on text similarity.

        Returns:
            Tuple of (is_duplicate, duplicate_of_id, similarity_score)
        """
        cleaned_text = self.clean_text(text)

        for existing_text, existing_id in self.seen_texts.items():
            similarity = self._compute_text_similarity(cleaned_text, existing_text)
            if similarity >= self.similarity_threshold:
                return True, existing_id, similarity

        # Not a duplicate, add to seen texts
        self.seen_texts[cleaned_text] = request_id
        return False, None, 0.0

    def is_ambiguous(self, record: Dict) -> Tuple[bool, List[str]]:
        """
        Check if a record is ambiguous and needs clarification.

        Returns:
            Tuple of (is_ambiguous, reasons)
        """
        reasons = []

        text = record.get("request_text", "")
        department_confidence = record.get("department_confidence", 1.0)

        # Check for low department confidence
        if department_confidence < 0.5:
            reasons.append(f"Low department confidence ({department_confidence:.2f})")

        # Check for very short text
        if len(text.split()) < 3:
            reasons.append("Request text too short (less than 3 words)")

        # Check for vague language
        vague_patterns = [
            r'\bhelp\b.*\bwith\b.*\bsomething\b',
            r'\bissue\b.*\bwith\b.*\bstuff\b',
            r'\bneed\b.*\bto\b.*\bdo\b.*\bthings\b',
            r'\bit\'s\b.*\bnot\b.*\bworking\b$',
            r'^(?:hi|hello|hey)\s*$',
        ]

        for pattern in vague_patterns:
            if re.search(pattern, text.lower()):
                reasons.append("Vague or unclear request")
                break

        # Check for multiple departments mentioned
        from app.config import DEPARTMENTS
        mentioned_depts = [d for d in DEPARTMENTS if d.lower() in text.lower()]
        if len(mentioned_depts) > 1:
            reasons.append(f"Multiple departments mentioned: {', '.join(mentioned_depts)}")

        return len(reasons) > 0, reasons

    def remove_sensitive_data(self, text: str) -> Tuple[str, List[str]]:
        """
        Remove or mask potentially sensitive data.

        Masks:
        - Email addresses
        - Phone numbers
        - Credit card numbers
        - SSN patterns

        Returns:
            Tuple of (cleaned_text, masked_items)
        """
        masked_items = []

        # Email addresses
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, text)
        if emails:
            text = re.sub(email_pattern, '[EMAIL]', text)
            masked_items.append(f"Masked {len(emails)} email(s)")

        # Phone numbers (various formats)
        phone_pattern = r'\b(?:\+?1[-.\s]?)?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}\b'
        phones = re.findall(phone_pattern, text)
        if phones:
            text = re.sub(phone_pattern, '[PHONE]', text)
            masked_items.append(f"Masked {len(phones)} phone number(s)")

        # Credit card numbers (basic pattern)
        cc_pattern = r'\b(?:\d{4}[-\s]?){3}\d{4}\b'
        ccs = re.findall(cc_pattern, text)
        if ccs:
            text = re.sub(cc_pattern, '[CREDIT_CARD]', text)
            masked_items.append(f"Masked {len(ccs)} credit card number(s)")

        # SSN pattern
        ssn_pattern = r'\b\d{3}[-\s]?\d{2}[-\s]?\d{4}\b'
        ssns = re.findall(ssn_pattern, text)
        if ssns:
            text = re.sub(ssn_pattern, '[SSN]', text)
            masked_items.append(f"Masked {len(ssns)} SSN pattern(s)")

        return text, masked_items

    def clean_record(self, record: Dict) -> Dict:
        """Clean a single record"""
        # Clean text
        cleaned_text = self.clean_text(record.get("request_text", ""))

        # Mask sensitive data
        cleaned_text, masked_items = self.remove_sensitive_data(cleaned_text)

        # Update record
        record["request_text"] = cleaned_text

        # Add masking notes if any
        if masked_items:
            notes = record.get("normalization_notes", [])
            notes.extend(masked_items)
            record["normalization_notes"] = notes

        return record

    def detect_duplicates(self, records: List[Dict]) -> List[Dict]:
        """
        Process records and mark duplicates.

        Args:
            records: List of normalized records

        Returns:
            Records with duplicate flags set
        """
        self.seen_hashes.clear()
        self.seen_texts.clear()

        for record in records:
            text = record.get("request_text", "")
            department = record.get("department", "")
            request_id = record.get("request_id", "")

            # Check exact duplicate
            is_exact_dup, _ = self.is_exact_duplicate(text, department)

            if is_exact_dup:
                record["is_duplicate"] = True
                record["normalization_notes"] = record.get("normalization_notes", []) + ["Exact duplicate detected"]
                continue

            # Check fuzzy duplicate
            is_fuzzy_dup, dup_of, similarity = self.find_fuzzy_duplicate(text, request_id)

            if is_fuzzy_dup:
                record["is_duplicate"] = True
                record["duplicate_of"] = dup_of
                record["normalization_notes"] = record.get("normalization_notes", []) + [
                    f"Fuzzy duplicate of {dup_of} (similarity: {similarity:.2f})"
                ]

        return records

    def clean_batch(self, records: List[Dict], remove_duplicates: bool = True) -> Tuple[List[Dict], Dict]:
        """
        Clean a batch of records.

        Args:
            records: List of records to clean
            remove_duplicates: Whether to remove duplicates from output

        Returns:
            Tuple of (cleaned_records, summary)
        """
        # Clean each record
        cleaned_records = [self.clean_record(record) for record in records]

        # Detect duplicates
        cleaned_records = self.detect_duplicates(cleaned_records)

        # Count duplicates
        duplicates = [r for r in cleaned_records if r.get("is_duplicate")]

        # Optionally remove duplicates
        if remove_duplicates:
            cleaned_records = [r for r in cleaned_records if not r.get("is_duplicate")]

        summary = {
            "total_processed": len(records),
            "duplicates_found": len(duplicates),
            "records_after_cleaning": len(cleaned_records)
        }

        return cleaned_records, summary
