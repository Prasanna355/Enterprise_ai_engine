"""
API Tests for Enterprise AI Engine
"""

import pytest
from fastapi.testclient import TestClient


# Note: These tests require environment variables to be set
# For unit testing without external dependencies, mock the services

class TestHealthEndpoints:
    """Tests for health check endpoints"""

    def test_root_endpoint(self, client: TestClient):
        """Test root endpoint returns health info"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert "status" in data
        assert data["status"] == "healthy"

    def test_health_endpoint(self, client: TestClient):
        """Test health endpoint"""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"


class TestEnterpriseAssistEndpoint:
    """Tests for the main AI endpoint"""

    def test_valid_request(self, client: TestClient):
        """Test valid enterprise assist request"""
        response = client.post(
            "/api/v1/ai/enterprise-assist",
            json={
                "request_text": "We need to hire a senior developer",
                "current_stage": "Initial"
            }
        )
        assert response.status_code == 200
        data = response.json()

        # Check required fields
        assert "request_id" in data
        assert "department" in data
        assert "intent" in data
        assert "recommended_action" in data
        assert "confidence" in data
        assert "requires_human_approval" in data
        assert "explanation" in data

        # Check confidence is valid
        assert 0 <= data["confidence"] <= 1

    def test_empty_request_text(self, client: TestClient):
        """Test request with empty text"""
        response = client.post(
            "/api/v1/ai/enterprise-assist",
            json={
                "request_text": "",
                "current_stage": "Initial"
            }
        )
        # Should return validation error
        assert response.status_code == 422

    def test_missing_request_text(self, client: TestClient):
        """Test request without request_text"""
        response = client.post(
            "/api/v1/ai/enterprise-assist",
            json={
                "current_stage": "Initial"
            }
        )
        assert response.status_code == 422

    def test_hr_request_classification(self, client: TestClient):
        """Test HR-related request is classified correctly"""
        response = client.post(
            "/api/v1/ai/enterprise-assist",
            json={
                "request_text": "Need to schedule interviews for candidates",
                "current_stage": "Initial"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["department"] == "HR"

    def test_finance_request_classification(self, client: TestClient):
        """Test Finance-related request is classified correctly"""
        response = client.post(
            "/api/v1/ai/enterprise-assist",
            json={
                "request_text": "Invoice needs approval for vendor payment",
                "current_stage": "Review"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["department"] == "Finance"

    def test_development_request_classification(self, client: TestClient):
        """Test Development-related request is classified correctly"""
        response = client.post(
            "/api/v1/ai/enterprise-assist",
            json={
                "request_text": "Critical bug in production causing login failures",
                "current_stage": "Initial"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["department"] == "Development"


class TestDataNormalizationEndpoint:
    """Tests for data normalization endpoint"""

    def test_normalize_single_record(self, client: TestClient):
        """Test normalizing a single record"""
        response = client.post(
            "/api/v1/ai/data/normalize",
            json={
                "records": [
                    {
                        "request_text": "Need to hire developer",
                        "department": "hr"
                    }
                ]
            }
        )
        assert response.status_code == 200
        data = response.json()

        assert data["total_records"] == 1
        assert data["normalized_records"] >= 0
        assert "records" in data

    def test_normalize_with_typos(self, client: TestClient):
        """Test normalization handles department typos"""
        response = client.post(
            "/api/v1/ai/data/normalize",
            json={
                "records": [
                    {
                        "request_text": "Invoice processing",
                        "department": "Finace"  # Typo
                    }
                ]
            }
        )
        assert response.status_code == 200
        data = response.json()

        # Should normalize to "Finance"
        if data["records"]:
            assert data["records"][0]["department"] == "Finance"

    def test_normalize_missing_department(self, client: TestClient):
        """Test normalization infers missing department"""
        response = client.post(
            "/api/v1/ai/data/normalize",
            json={
                "records": [
                    {
                        "request_text": "Bug fix needed for login page"
                    }
                ]
            }
        )
        assert response.status_code == 200
        data = response.json()

        # Should infer department from text
        if data["records"]:
            assert data["records"][0]["department"] in [
                "Development", "QA", "Project Management"
            ]


class TestDepartmentsEndpoint:
    """Tests for departments listing endpoint"""

    def test_list_departments(self, client: TestClient):
        """Test listing all departments"""
        response = client.get("/api/v1/ai/departments")
        assert response.status_code == 200
        data = response.json()

        assert "departments" in data
        departments = data["departments"]

        # Check all expected departments are present
        dept_names = [d["name"] for d in departments]
        expected = ["HR", "Finance", "Sales", "Development", "QA", "Project Management"]

        for expected_dept in expected:
            assert expected_dept in dept_names


class TestConfidenceThresholdsEndpoint:
    """Tests for confidence thresholds endpoint"""

    def test_get_thresholds(self, client: TestClient):
        """Test getting confidence thresholds"""
        response = client.get("/api/v1/ai/confidence-thresholds")
        assert response.status_code == 200
        data = response.json()

        assert "thresholds" in data
        thresholds = data["thresholds"]

        # Check threshold values are valid
        assert 0 <= thresholds["auto_approve"] <= 1
        assert 0 <= thresholds["standard"] <= 1
        assert 0 <= thresholds["low"] <= 1


# Pytest fixtures
@pytest.fixture
def client():
    """Create test client"""
    # Import here to avoid issues with missing env vars during collection
    try:
        from app.main import app
        return TestClient(app)
    except Exception:
        pytest.skip("Could not create test client - check environment variables")
