"""
Configuration settings for the Enterprise AI Engine
"""

from functools import lru_cache
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    # Application
    app_name: str = "Enterprise AI Engine"
    app_version: str = "1.0.0"
    debug: bool = False
    log_level: str = "INFO"

    # API
    api_v1_prefix: str = "/api/v1"

    # Groq LLM
    groq_api_key: str
    groq_model: str = "llama-3.3-70b-versatile"

    # Database (Neon PostgreSQL)
    database_url: str

    # Redis Cache
    redis_url: str = "redis://localhost:6379"
    cache_ttl: int = 3600  # 1 hour

    # Milvus Vector Store
    milvus_host: str = "localhost"
    milvus_port: int = 19530
    milvus_collection: str = "enterprise_requests"

    # AI Engine Settings
    confidence_threshold: float = 0.7
    low_confidence_threshold: float = 0.5
    high_confidence_threshold: float = 0.9
    enable_human_review: bool = True

    # Embedding Model
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    # Rate Limiting
    rate_limit_requests: int = 100
    rate_limit_period: int = 60  # seconds

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()


# Department configurations
DEPARTMENTS = [
    "HR",
    "Finance",
    "Sales",
    "Development",
    "QA",
    "Project Management"
]

# Department descriptions for classification
DEPARTMENT_DESCRIPTIONS = {
    "HR": "Human Resources - hiring, recruitment, employee onboarding, leave management, performance reviews, benefits, training, employee relations",
    "Finance": "Finance and Accounting - invoices, budgets, expenses, payments, audits, compliance, financial reports, vendor payments, reimbursements",
    "Sales": "Sales and Business Development - leads, deals, quotes, contracts, customer relationships, pipeline, forecasts, proposals",
    "Development": "Software Development - coding, bugs, features, code reviews, deployments, technical debt, architecture, APIs",
    "QA": "Quality Assurance - testing, test cases, bug reports, automation, coverage, regression, quality metrics",
    "Project Management": "Project Management - planning, timelines, resources, risks, sprints, milestones, status updates, stakeholder communication"
}

# Intent categories per department
DEPARTMENT_INTENTS = {
    "HR": ["Hiring", "Leave", "Onboarding", "Performance", "Benefits", "Training", "Employee Relations"],
    "Finance": ["Invoice", "Budget", "Expense", "Audit", "Compliance", "Payment", "Report"],
    "Sales": ["Lead", "Deal", "Quote", "Contract", "Forecast", "Pipeline", "Proposal"],
    "Development": ["Bug", "Feature", "Review", "Deploy", "Technical Debt", "Architecture", "Documentation"],
    "QA": ["Testing", "Bug Report", "Automation", "Coverage", "Regression", "Quality Metrics"],
    "Project Management": ["Planning", "Resource", "Risk", "Timeline", "Status", "Sprint", "Milestone"]
}

# Action templates per department and intent
ACTION_TEMPLATES = {
    "HR": {
        "Hiring": ["Schedule interview", "Review resume", "Send offer letter", "Conduct background check"],
        "Leave": ["Review leave request", "Check leave balance", "Approve leave", "Notify team"],
        "Onboarding": ["Create employee account", "Assign mentor", "Schedule orientation", "Setup workstation"],
        "Performance": ["Schedule review meeting", "Gather feedback", "Update performance record", "Set goals"],
        "Benefits": ["Explain benefits options", "Process enrollment", "Update beneficiary", "Calculate premium"],
    },
    "Finance": {
        "Invoice": ["Validate invoice", "Process payment", "Send to approval", "Archive invoice"],
        "Budget": ["Review budget request", "Allocate funds", "Generate report", "Notify stakeholders"],
        "Expense": ["Verify expense", "Check policy compliance", "Process reimbursement", "Update records"],
        "Audit": ["Gather documentation", "Schedule audit meeting", "Prepare compliance report", "Address findings"],
        "Payment": ["Verify payment details", "Process payment", "Send confirmation", "Update ledger"],
    },
    "Sales": {
        "Lead": ["Qualify lead", "Assign to representative", "Schedule follow-up", "Update CRM"],
        "Deal": ["Update deal stage", "Schedule demo", "Prepare proposal", "Negotiate terms"],
        "Quote": ["Generate quote", "Apply discounts", "Send for approval", "Share with customer"],
        "Contract": ["Draft contract", "Review terms", "Send for signature", "Archive signed copy"],
        "Forecast": ["Update pipeline", "Calculate probability", "Generate forecast report", "Review with management"],
    },
    "Development": {
        "Bug": ["Triage bug", "Assign to developer", "Set priority", "Link to sprint"],
        "Feature": ["Create specification", "Estimate effort", "Add to backlog", "Schedule planning"],
        "Review": ["Assign reviewers", "Check code quality", "Run tests", "Merge code"],
        "Deploy": ["Prepare release notes", "Run deployment checks", "Execute deployment", "Monitor status"],
        "Technical Debt": ["Document debt item", "Estimate impact", "Prioritize resolution", "Schedule refactoring"],
    },
    "QA": {
        "Testing": ["Create test plan", "Execute test cases", "Document results", "Report status"],
        "Bug Report": ["Validate bug", "Add reproduction steps", "Set severity", "Assign to development"],
        "Automation": ["Identify automation candidates", "Write test scripts", "Integrate with CI", "Monitor results"],
        "Coverage": ["Analyze coverage gaps", "Create coverage report", "Prioritize areas", "Add test cases"],
        "Regression": ["Identify regression scope", "Execute regression suite", "Report findings", "Track resolution"],
    },
    "Project Management": {
        "Planning": ["Define scope", "Create timeline", "Allocate resources", "Set milestones"],
        "Resource": ["Assess capacity", "Assign team members", "Balance workload", "Track utilization"],
        "Risk": ["Identify risks", "Assess impact", "Create mitigation plan", "Monitor risk status"],
        "Timeline": ["Update schedule", "Identify dependencies", "Communicate changes", "Adjust resources"],
        "Status": ["Gather updates", "Prepare status report", "Identify blockers", "Communicate to stakeholders"],
    },
}
