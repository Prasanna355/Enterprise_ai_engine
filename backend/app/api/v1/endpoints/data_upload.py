"""
Data Upload Endpoints

Handles CSV file upload and bulk data import to the database.
"""

import csv
import io
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, File, UploadFile, HTTPException
from pydantic import BaseModel

from app.models.database import get_engine, Session
from app.data.normalizer import DataNormalizer
from app.data.cleaner import DataCleaner
from app.data.validator import DataValidator


router = APIRouter()


class UploadSummary(BaseModel):
    """Summary of upload operation"""
    total_rows: int
    processed_rows: int
    normalized_rows: int
    duplicates_removed: int
    invalid_rows: int
    inserted_rows: int
    errors: List[str]


class EnterpriseRequest(BaseModel):
    """Model for enterprise request data"""
    request_id: str
    department: Optional[str] = None
    request_text: str
    current_stage: Optional[str] = None
    priority: Optional[str] = None
    recommended_action: Optional[str] = None
    created_date: Optional[str] = None


@router.post("/upload-csv", response_model=UploadSummary)
async def upload_csv(file: UploadFile = File(...)):
    """
    Upload and process a CSV file of enterprise requests.

    The CSV should have columns:
    - request_id
    - department (optional - will be inferred if missing)
    - request_text (required)
    - current_stage (optional)
    - priority (optional)
    - recommended_action (optional)
    - created_date (optional)

    The data will be:
    1. Validated
    2. Normalized (department names, text cleanup)
    3. Deduplicated
    4. Stored in the database
    """
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="File must be a CSV")

    errors = []
    total_rows = 0
    processed_rows = 0
    normalized_rows = 0
    duplicates_removed = 0
    invalid_rows = 0
    inserted_rows = 0

    try:
        # Read CSV content
        content = await file.read()
        text_content = content.decode('utf-8')
        reader = csv.DictReader(io.StringIO(text_content))

        # Initialize processing components
        normalizer = DataNormalizer()
        cleaner = DataCleaner()
        validator = DataValidator()

        # Process rows
        records = []
        seen_texts = set()

        for row in reader:
            total_rows += 1

            # Validate required field
            request_text = row.get('request_text', '').strip()
            if not request_text:
                invalid_rows += 1
                errors.append(f"Row {total_rows}: Missing request_text")
                continue

            # Check for duplicates
            text_hash = request_text.lower()
            if text_hash in seen_texts:
                duplicates_removed += 1
                continue
            seen_texts.add(text_hash)

            # Normalize department
            department = row.get('department', '')
            # normalize_department returns (normalized_dept, confidence, notes)
            norm_dept, confidence, notes = normalizer.normalize_department(department, request_text)
            if norm_dept != department:
                normalized_rows += 1
            department = norm_dept

            # Clean the request text
            cleaned_text = cleaner.clean_text(request_text)

            # Validate priority
            priority = row.get('priority', 'medium').lower()
            if priority not in ['low', 'medium', 'high', 'critical']:
                priority = 'medium'

            # Validate stage
            stage = row.get('current_stage', 'submitted').lower()
            if stage not in ['submitted', 'in_progress', 'review', 'approval', 'completed']:
                stage = 'submitted'

            record = {
                'request_id': row.get('request_id', ''),
                'department': department or 'Unknown',
                'request_text': cleaned_text,
                'current_stage': stage,
                'priority': priority,
                'recommended_action': row.get('recommended_action', ''),
                'created_date': row.get('created_date', datetime.now().strftime('%Y-%m-%d'))
            }
            records.append(record)
            processed_rows += 1

        # Insert into database
        if records:
            engine = get_engine()
            with Session(engine) as session:
                from sqlalchemy import text

                for record in records:
                    try:
                        insert_sql = text("""
                            INSERT INTO request_logs
                            (request_id, request_text, current_stage, created_at)
                            VALUES (:request_id, :request_text, :current_stage, :created_at)
                        """)
                        session.execute(insert_sql, {
                            'request_id': record['request_id'],
                            'request_text': record['request_text'],
                            'current_stage': record['current_stage'],
                            'created_at': datetime.now()
                        })
                        inserted_rows += 1
                    except Exception as e:
                        # Skip duplicate entries silently
                        if 'duplicate' not in str(e).lower():
                            errors.append(f"Insert error: {str(e)[:100]}")
                        session.rollback()
                        continue

                session.commit()

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")

    return UploadSummary(
        total_rows=total_rows,
        processed_rows=processed_rows,
        normalized_rows=normalized_rows,
        duplicates_removed=duplicates_removed,
        invalid_rows=invalid_rows,
        inserted_rows=inserted_rows,
        errors=errors[:10]  # Limit errors returned
    )


@router.post("/load-sample-data", response_model=UploadSummary)
async def load_sample_data():
    """
    Load the sample_requests.csv file into the database.

    This is a convenience endpoint for loading the pre-generated sample data.
    """
    import os

    sample_file = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))),
        "..", "data", "sample_requests.csv"
    )

    # Normalize path
    sample_file = os.path.abspath(sample_file)

    if not os.path.exists(sample_file):
        raise HTTPException(status_code=404, detail=f"Sample file not found: {sample_file}")

    # Read the file and create an UploadFile-like object
    with open(sample_file, 'rb') as f:
        content = f.read()

    # Create a mock UploadFile
    class MockUploadFile:
        def __init__(self, content, filename):
            self.content = content
            self.filename = filename

        async def read(self):
            return self.content

    mock_file = MockUploadFile(content, "sample_requests.csv")

    return await upload_csv(mock_file)


@router.get("/database-stats")
async def get_database_stats():
    """Get statistics about the data in the database"""
    engine = get_engine()

    with Session(engine) as session:
        from sqlalchemy import text

        # Count request logs
        result = session.exec(text("SELECT COUNT(*) FROM request_logs"))
        request_count = result.fetchone()[0]

        # Count AI decisions
        result = session.exec(text("SELECT COUNT(*) FROM ai_decisions"))
        decision_count = result.fetchone()[0]

        # Get department distribution from decisions
        dept_distribution = {}
        try:
            result = session.exec(text("""
                SELECT department, COUNT(*) as count
                FROM ai_decisions
                GROUP BY department
                ORDER BY count DESC
            """))
            for row in result.fetchall():
                dept_distribution[row[0]] = row[1]
        except:
            pass

        # Get average confidence
        avg_confidence = 0.0
        try:
            result = session.exec(text("SELECT AVG(overall_confidence) FROM ai_decisions"))
            avg_confidence = result.fetchone()[0] or 0.0
        except:
            pass

    return {
        "request_logs_count": request_count,
        "ai_decisions_count": decision_count,
        "department_distribution": dept_distribution,
        "average_confidence": round(avg_confidence, 3)
    }
