"""
Task 1: Data Validation Module

Handles:
- Input schema validation
- Required field checks
- Data type enforcement
- Business rule validation
"""

from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
import re

from app.config import DEPARTMENTS


class ValidationError:
    """Represents a validation error"""

    def __init__(self, field: str, message: str, severity: str = "error"):
        self.field = field
        self.message = message
        self.severity = severity  # "error", "warning", "info"

    def to_dict(self) -> Dict[str, str]:
        return {
            "field": self.field,
            "message": self.message,
            "severity": self.severity
        }


class DataValidator:
    """
    Data validation pipeline for enterprise requests.

    Validates:
    - Required fields presence
    - Field types and formats
    - Business rules
    - Data consistency
    """

    # Required fields and their types
    REQUIRED_FIELDS = {
        "request_text": str,
    }

    OPTIONAL_FIELDS = {
        "request_id": str,
        "department": str,
        "current_stage": str,
        "priority": str,
        "recommended_action": str,
        "created_date": str,
    }

    # Field length constraints
    FIELD_LENGTHS = {
        "request_id": (1, 100),
        "request_text": (1, 5000),
        "department": (1, 50),
        "current_stage": (1, 50),
        "priority": (1, 20),
        "recommended_action": (0, 500),
    }

    # Valid values for categorical fields
    VALID_DEPARTMENTS = DEPARTMENTS
    VALID_PRIORITIES = ["Low", "Medium", "High", "Critical"]
    VALID_STAGES = ["Initial", "In Progress", "Review", "Approval", "Completed"]

    def __init__(self, strict_mode: bool = False):
        """
        Initialize validator.

        Args:
            strict_mode: If True, warnings are treated as errors
        """
        self.strict_mode = strict_mode

    def validate_required_fields(self, record: Dict) -> List[ValidationError]:
        """Check that all required fields are present and non-empty"""
        errors = []

        for field, expected_type in self.REQUIRED_FIELDS.items():
            if field not in record:
                errors.append(ValidationError(
                    field=field,
                    message=f"Required field '{field}' is missing",
                    severity="error"
                ))
            elif record[field] is None:
                errors.append(ValidationError(
                    field=field,
                    message=f"Required field '{field}' is null",
                    severity="error"
                ))
            elif not isinstance(record[field], expected_type):
                errors.append(ValidationError(
                    field=field,
                    message=f"Field '{field}' must be of type {expected_type.__name__}",
                    severity="error"
                ))
            elif isinstance(record[field], str) and not record[field].strip():
                errors.append(ValidationError(
                    field=field,
                    message=f"Required field '{field}' is empty",
                    severity="error"
                ))

        return errors

    def validate_field_lengths(self, record: Dict) -> List[ValidationError]:
        """Validate field lengths"""
        errors = []

        for field, (min_len, max_len) in self.FIELD_LENGTHS.items():
            if field in record and record[field] is not None:
                value = str(record[field])
                if len(value) < min_len:
                    errors.append(ValidationError(
                        field=field,
                        message=f"Field '{field}' is too short (min: {min_len})",
                        severity="warning" if min_len == 0 else "error"
                    ))
                elif len(value) > max_len:
                    errors.append(ValidationError(
                        field=field,
                        message=f"Field '{field}' exceeds maximum length ({max_len})",
                        severity="error"
                    ))

        return errors

    def validate_department(self, department: Optional[str]) -> List[ValidationError]:
        """Validate department value"""
        errors = []

        if department is not None and department.strip():
            # Note: We're lenient here since normalization will handle variations
            # Just check if it's somewhat recognizable
            dept_lower = department.lower().strip()
            is_valid = any(
                valid_dept.lower() in dept_lower or dept_lower in valid_dept.lower()
                for valid_dept in self.VALID_DEPARTMENTS
            )
            if not is_valid:
                errors.append(ValidationError(
                    field="department",
                    message=f"Department '{department}' may not be recognized. Valid departments: {', '.join(self.VALID_DEPARTMENTS)}",
                    severity="warning"
                ))

        return errors

    def validate_priority(self, priority: Optional[str]) -> List[ValidationError]:
        """Validate priority value"""
        errors = []

        if priority is not None and priority.strip():
            priority_lower = priority.lower().strip()
            is_valid = any(
                valid_priority.lower() == priority_lower
                for valid_priority in self.VALID_PRIORITIES
            )
            if not is_valid:
                errors.append(ValidationError(
                    field="priority",
                    message=f"Priority '{priority}' may need normalization. Valid priorities: {', '.join(self.VALID_PRIORITIES)}",
                    severity="warning"
                ))

        return errors

    def validate_date_format(self, date_str: Optional[str]) -> List[ValidationError]:
        """Validate date format"""
        errors = []

        if date_str is not None and date_str.strip():
            # Try to parse as ISO format
            try:
                datetime.fromisoformat(date_str.replace('Z', '+00:00'))
            except ValueError:
                # Try common formats
                common_formats = ["%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y"]
                parsed = False
                for fmt in common_formats:
                    try:
                        datetime.strptime(date_str.strip(), fmt)
                        parsed = True
                        break
                    except ValueError:
                        continue

                if not parsed:
                    errors.append(ValidationError(
                        field="created_date",
                        message=f"Date '{date_str}' may not be in a recognized format",
                        severity="warning"
                    ))

        return errors

    def validate_request_text(self, text: str) -> List[ValidationError]:
        """Validate request text content"""
        errors = []

        # Check for meaningful content
        words = text.split()
        if len(words) < 2:
            errors.append(ValidationError(
                field="request_text",
                message="Request text is too short to be meaningful",
                severity="warning"
            ))

        # Check for potentially problematic content
        problematic_patterns = [
            (r'<script', "Request text may contain script tags"),
            (r'javascript:', "Request text may contain JavaScript"),
            (r'data:', "Request text may contain data URLs"),
        ]

        for pattern, message in problematic_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                errors.append(ValidationError(
                    field="request_text",
                    message=message,
                    severity="warning"
                ))
                break

        return errors

    def validate_record(self, record: Dict) -> Tuple[bool, List[ValidationError]]:
        """
        Validate a complete record.

        Returns:
            Tuple of (is_valid, errors)
        """
        all_errors = []

        # Required fields
        all_errors.extend(self.validate_required_fields(record))

        # Field lengths
        all_errors.extend(self.validate_field_lengths(record))

        # Department
        all_errors.extend(self.validate_department(record.get("department")))

        # Priority
        all_errors.extend(self.validate_priority(record.get("priority")))

        # Date format
        all_errors.extend(self.validate_date_format(record.get("created_date")))

        # Request text content
        if record.get("request_text"):
            all_errors.extend(self.validate_request_text(record["request_text"]))

        # Determine validity
        if self.strict_mode:
            is_valid = len(all_errors) == 0
        else:
            is_valid = not any(e.severity == "error" for e in all_errors)

        return is_valid, all_errors

    def validate_batch(self, records: List[Dict]) -> Tuple[List[Dict], Dict]:
        """
        Validate a batch of records.

        Returns:
            Tuple of (valid_records, summary)
        """
        valid_records = []
        invalid_records = []
        all_warnings = []

        for i, record in enumerate(records):
            is_valid, errors = self.validate_record(record)

            # Add validation results to record
            record["_validation_errors"] = [e.to_dict() for e in errors if e.severity == "error"]
            record["_validation_warnings"] = [e.to_dict() for e in errors if e.severity == "warning"]

            if is_valid:
                valid_records.append(record)
                all_warnings.extend(errors)
            else:
                invalid_records.append({
                    "index": i,
                    "record": record,
                    "errors": [e.to_dict() for e in errors]
                })

        summary = {
            "total_records": len(records),
            "valid_records": len(valid_records),
            "invalid_records": len(invalid_records),
            "total_warnings": len([w for w in all_warnings if w.severity == "warning"]),
            "invalid_details": invalid_records[:10]  # First 10 invalid records
        }

        return valid_records, summary

    def validate_api_request(self, request_text: str, current_stage: Optional[str] = None) -> Tuple[bool, List[str]]:
        """
        Validate an API request (simpler validation for runtime).

        Returns:
            Tuple of (is_valid, error_messages)
        """
        errors = []

        # Check request_text
        if not request_text or not request_text.strip():
            errors.append("request_text is required and cannot be empty")
        elif len(request_text) > 5000:
            errors.append("request_text exceeds maximum length of 5000 characters")
        elif len(request_text.split()) < 2:
            errors.append("request_text is too short to be meaningful")

        # Check current_stage if provided
        if current_stage is not None:
            if len(current_stage) > 50:
                errors.append("current_stage exceeds maximum length of 50 characters")

        return len(errors) == 0, errors
