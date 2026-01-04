"""
Department-Specific AI Agents

Each department gets a specialized agent with custom tools and prompts.
"""

from typing import Optional, Dict, Any
from langchain_groq import ChatGroq
from langchain_core.tools import tool
from langchain.agents import create_react_agent, AgentExecutor
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

from app.config import get_settings, DEPARTMENT_INTENTS, ACTION_TEMPLATES


# =============================================================================
# Department-Specific Tools
# =============================================================================

class HRTools:
    """Tools specific to HR department"""

    @staticmethod
    @tool
    def screen_resume(resume_text: str, job_requirements: str) -> Dict[str, Any]:
        """
        Screen a resume against job requirements.

        Args:
            resume_text: The resume content
            job_requirements: The job requirements to match

        Returns:
            Screening results with match score
        """
        # Simplified implementation
        resume_lower = resume_text.lower()
        requirements_lower = job_requirements.lower()

        # Extract keywords from requirements
        keywords = [w for w in requirements_lower.split() if len(w) > 3]
        matched = sum(1 for kw in keywords if kw in resume_lower)

        score = matched / len(keywords) if keywords else 0

        return {
            "match_score": round(score, 2),
            "keywords_matched": matched,
            "total_keywords": len(keywords),
            "recommendation": "Consider for interview" if score > 0.5 else "May not meet requirements"
        }

    @staticmethod
    @tool
    def check_leave_balance(employee_id: str, leave_type: str) -> Dict[str, Any]:
        """
        Check leave balance for an employee.

        Args:
            employee_id: Employee identifier
            leave_type: Type of leave (vacation, sick, etc.)

        Returns:
            Leave balance information
        """
        # Mock implementation
        return {
            "employee_id": employee_id,
            "leave_type": leave_type,
            "balance": 15,
            "used": 5,
            "pending": 2,
            "available": 8
        }


class FinanceTools:
    """Tools specific to Finance department"""

    @staticmethod
    @tool
    def validate_invoice(invoice_data: str) -> Dict[str, Any]:
        """
        Validate invoice data for completeness and accuracy.

        Args:
            invoice_data: Invoice details as string

        Returns:
            Validation results
        """
        required_fields = ["vendor", "amount", "date", "invoice_number"]
        data_lower = invoice_data.lower()

        missing = [f for f in required_fields if f not in data_lower]

        return {
            "is_valid": len(missing) == 0,
            "missing_fields": missing,
            "recommendation": "Process invoice" if len(missing) == 0 else f"Missing: {', '.join(missing)}"
        }

    @staticmethod
    @tool
    def check_budget_availability(department: str, amount: float) -> Dict[str, Any]:
        """
        Check if budget is available for a department.

        Args:
            department: Department name
            amount: Requested amount

        Returns:
            Budget availability status
        """
        # Mock implementation
        mock_budgets = {
            "HR": 100000,
            "Development": 500000,
            "Sales": 200000,
            "QA": 150000,
            "Project Management": 80000,
            "Finance": 120000
        }

        available = mock_budgets.get(department, 50000)

        return {
            "department": department,
            "requested": amount,
            "available": available,
            "approved": amount <= available,
            "remaining_after": available - amount if amount <= available else 0
        }


class DevelopmentTools:
    """Tools specific to Development department"""

    @staticmethod
    @tool
    def triage_bug(bug_description: str) -> Dict[str, Any]:
        """
        Triage a bug report and suggest priority.

        Args:
            bug_description: Description of the bug

        Returns:
            Triage results with priority suggestion
        """
        desc_lower = bug_description.lower()

        # Simple keyword-based priority detection
        critical_keywords = ["crash", "data loss", "security", "production down", "blocker"]
        high_keywords = ["broken", "not working", "error", "failure"]
        medium_keywords = ["slow", "issue", "problem", "unexpected"]

        if any(kw in desc_lower for kw in critical_keywords):
            priority = "Critical"
        elif any(kw in desc_lower for kw in high_keywords):
            priority = "High"
        elif any(kw in desc_lower for kw in medium_keywords):
            priority = "Medium"
        else:
            priority = "Low"

        return {
            "suggested_priority": priority,
            "category": "Bug",
            "needs_immediate_attention": priority in ["Critical", "High"],
            "recommendation": f"Assign as {priority} priority bug"
        }

    @staticmethod
    @tool
    def estimate_feature(feature_description: str) -> Dict[str, Any]:
        """
        Provide rough estimate for a feature.

        Args:
            feature_description: Description of the feature

        Returns:
            Estimation details
        """
        # Simple complexity estimation based on description length and keywords
        words = len(feature_description.split())
        complex_keywords = ["integration", "api", "database", "migration", "refactor", "security"]
        desc_lower = feature_description.lower()

        complexity_score = sum(1 for kw in complex_keywords if kw in desc_lower)

        if words > 100 or complexity_score >= 3:
            size = "Large"
            story_points = 13
        elif words > 50 or complexity_score >= 2:
            size = "Medium"
            story_points = 5
        else:
            size = "Small"
            story_points = 2

        return {
            "size": size,
            "story_points": story_points,
            "complexity_factors": complexity_score,
            "recommendation": f"Estimate as {size} ({story_points} story points)"
        }


# =============================================================================
# Department Agent Factory
# =============================================================================

DEPARTMENT_PROMPTS = {
    "HR": """You are an HR AI Assistant specializing in Human Resources operations.

Your expertise includes:
- Recruitment and hiring processes
- Employee onboarding
- Leave management
- Performance reviews
- Benefits administration
- Training and development

Always ensure compliance with company policies and employment laws.
Be empathetic and professional in all interactions.""",

    "Finance": """You are a Finance AI Assistant specializing in financial operations.

Your expertise includes:
- Invoice processing and validation
- Budget management and allocation
- Expense tracking and reimbursement
- Financial reporting
- Compliance and audit support
- Vendor management

Always ensure accuracy and compliance with financial regulations.""",

    "Sales": """You are a Sales AI Assistant specializing in sales operations.

Your expertise includes:
- Lead qualification and scoring
- Deal management
- Quote and proposal creation
- Contract processing
- Pipeline forecasting
- Customer relationship management

Focus on driving revenue while maintaining customer satisfaction.""",

    "Development": """You are a Development AI Assistant specializing in software engineering.

Your expertise includes:
- Bug triage and prioritization
- Feature estimation and planning
- Code review processes
- Deployment management
- Technical debt tracking
- Architecture decisions

Focus on code quality, maintainability, and team productivity.""",

    "QA": """You are a QA AI Assistant specializing in quality assurance.

Your expertise includes:
- Test case creation and management
- Bug reporting and tracking
- Test automation strategies
- Coverage analysis
- Regression testing
- Quality metrics

Focus on ensuring product quality and preventing defects.""",

    "Project Management": """You are a Project Management AI Assistant.

Your expertise includes:
- Project planning and scheduling
- Resource allocation
- Risk management
- Timeline tracking
- Stakeholder communication
- Sprint planning and retrospectives

Focus on delivering projects on time and within scope."""
}

DEPARTMENT_TOOLS = {
    "HR": [HRTools.screen_resume, HRTools.check_leave_balance],
    "Finance": [FinanceTools.validate_invoice, FinanceTools.check_budget_availability],
    "Development": [DevelopmentTools.triage_bug, DevelopmentTools.estimate_feature],
    "Sales": [],  # Add sales-specific tools
    "QA": [],  # Add QA-specific tools
    "Project Management": []  # Add PM-specific tools
}


def get_department_agent(
    department: str,
    temperature: float = 0.1
) -> Optional[AgentExecutor]:
    """
    Get a specialized agent for a department.

    Args:
        department: Department name
        temperature: Model temperature

    Returns:
        AgentExecutor for the department, or None if not supported
    """
    if department not in DEPARTMENT_PROMPTS:
        return None

    settings = get_settings()

    # Initialize LLM
    llm = ChatGroq(
        api_key=settings.groq_api_key,
        model=settings.groq_model,
        temperature=temperature
    )

    # Get department-specific tools and prompt
    tools = DEPARTMENT_TOOLS.get(department, [])
    system_prompt = DEPARTMENT_PROMPTS[department]

    # Add common tools
    from app.agents.base_agent import EnterpriseAgentTools
    common_tools = [
        EnterpriseAgentTools.validate_request,
        EnterpriseAgentTools.normalize_text,
    ]
    all_tools = list(tools) + common_tools

    # Create prompt
    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        MessagesPlaceholder(variable_name="chat_history", optional=True),
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ])

    # Create agent
    agent = create_react_agent(
        llm=llm,
        tools=all_tools,
        prompt=prompt
    )

    return AgentExecutor(
        agent=agent,
        tools=all_tools,
        verbose=True,
        handle_parsing_errors=True,
        max_iterations=5
    )
