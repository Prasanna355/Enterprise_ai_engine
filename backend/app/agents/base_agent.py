"""
LangChain v1 Agent Base Implementation

Uses the new LangChain v1 create_react_agent pattern with LangGraph
for building enterprise AI agents.
"""

from typing import List, Optional, Dict, Any, Callable
from langchain_groq import ChatGroq
from langchain_core.tools import tool, Tool
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.agents import create_react_agent, AgentExecutor
from langchain import hub

from app.config import get_settings


class EnterpriseAgentTools:
    """
    Collection of tools for the Enterprise AI Agent.

    Tools are defined using the @tool decorator for LangChain v1 compatibility.
    """

    @staticmethod
    @tool
    def classify_department(request_text: str) -> Dict[str, Any]:
        """
        Classify the incoming request to the appropriate department.

        Args:
            request_text: The request text to classify

        Returns:
            Dictionary with department and confidence
        """
        from app.services.department_classifier import get_department_classifier

        classifier = get_department_classifier()
        department, confidence, scores, explanation = classifier.classify(request_text)

        return {
            "department": department,
            "confidence": confidence,
            "all_scores": scores,
            "explanation": explanation
        }

    @staticmethod
    @tool
    def analyze_intent(request_text: str, department: str) -> Dict[str, Any]:
        """
        Analyze the intent of the request for a specific department.

        Args:
            request_text: The request text to analyze
            department: The classified department

        Returns:
            Dictionary with intent and confidence
        """
        from app.services.intent_analyzer import get_intent_analyzer

        analyzer = get_intent_analyzer()
        intent, confidence, explanation = analyzer.analyze(request_text, department)

        return {
            "intent": intent,
            "confidence": confidence,
            "explanation": explanation
        }

    @staticmethod
    @tool
    def recommend_action(
        department: str,
        intent: str,
        current_stage: str = "Initial",
        priority: str = "Medium"
    ) -> Dict[str, Any]:
        """
        Recommend the next best action based on department, intent, and context.

        Args:
            department: The classified department
            intent: The identified intent
            current_stage: Current workflow stage
            priority: Request priority

        Returns:
            Dictionary with recommended action and alternatives
        """
        from app.services.action_recommender import get_action_recommender

        recommender = get_action_recommender()
        action, confidence, requires_approval, explanation, alternatives = recommender.recommend(
            department=department,
            intent=intent,
            current_stage=current_stage,
            priority=priority,
            confidence=0.7  # Default confidence for tool-based call
        )

        return {
            "recommended_action": action,
            "confidence": confidence,
            "requires_human_approval": requires_approval,
            "explanation": explanation,
            "alternatives": alternatives
        }

    @staticmethod
    @tool
    def validate_request(request_text: str) -> Dict[str, Any]:
        """
        Validate the incoming request for completeness and quality.

        Args:
            request_text: The request text to validate

        Returns:
            Dictionary with validation results
        """
        from app.data.validator import DataValidator

        validator = DataValidator()
        is_valid, errors = validator.validate_api_request(request_text)

        return {
            "is_valid": is_valid,
            "errors": errors,
            "word_count": len(request_text.split()),
            "character_count": len(request_text)
        }

    @staticmethod
    @tool
    def normalize_text(text: str) -> Dict[str, Any]:
        """
        Clean and normalize request text.

        Args:
            text: The text to normalize

        Returns:
            Dictionary with normalized text and notes
        """
        from app.data.normalizer import DataNormalizer

        normalizer = DataNormalizer()
        cleaned_text, notes = normalizer.normalize_text(text)

        return {
            "original": text,
            "normalized": cleaned_text,
            "notes": notes
        }


def create_enterprise_agent(
    tools: Optional[List[Tool]] = None,
    system_prompt: Optional[str] = None,
    model: Optional[str] = None,
    temperature: float = 0.1
) -> AgentExecutor:
    """
    Create an enterprise AI agent using LangChain v1 patterns.

    Args:
        tools: List of tools for the agent (defaults to enterprise tools)
        system_prompt: Custom system prompt (defaults to enterprise prompt)
        model: Model name (defaults to settings)
        temperature: Model temperature

    Returns:
        AgentExecutor instance
    """
    settings = get_settings()

    # Initialize LLM
    llm = ChatGroq(
        api_key=settings.groq_api_key,
        model=model or settings.groq_model,
        temperature=temperature
    )

    # Default tools if not provided
    if tools is None:
        tools = [
            EnterpriseAgentTools.classify_department,
            EnterpriseAgentTools.analyze_intent,
            EnterpriseAgentTools.recommend_action,
            EnterpriseAgentTools.validate_request,
            EnterpriseAgentTools.normalize_text,
        ]

    # Default system prompt
    if system_prompt is None:
        system_prompt = """You are the Central Enterprise AI Assistant.

Your role is to help process enterprise requests across departments:
- HR (Human Resources)
- Finance
- Sales
- Development (Software Engineering)
- QA (Quality Assurance)
- Project Management

For each request, you should:
1. Validate the request for completeness
2. Classify it to the appropriate department
3. Identify the intent/problem type
4. Recommend the next best action

Always provide clear explanations for your decisions and flag
requests that require human review.

Be professional, accurate, and helpful."""

    # Get the ReAct prompt template
    try:
        prompt = hub.pull("hwchase17/react")
    except Exception:
        # Fallback prompt if hub is unavailable
        prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            MessagesPlaceholder(variable_name="chat_history", optional=True),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),
        ])

    # Create the ReAct agent
    agent = create_react_agent(
        llm=llm,
        tools=tools,
        prompt=prompt
    )

    # Create executor
    agent_executor = AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=True,
        handle_parsing_errors=True,
        max_iterations=5
    )

    return agent_executor


async def run_enterprise_agent(
    request_text: str,
    current_stage: Optional[str] = None,
    context: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Run the enterprise agent on a request.

    Args:
        request_text: The request to process
        current_stage: Current workflow stage
        context: Additional context

    Returns:
        Agent response dictionary
    """
    agent = create_enterprise_agent()

    input_text = f"Process this enterprise request: {request_text}"
    if current_stage:
        input_text += f"\nCurrent stage: {current_stage}"
    if context:
        input_text += f"\nAdditional context: {context}"

    try:
        result = await agent.ainvoke({"input": input_text})
        return {
            "success": True,
            "output": result.get("output", ""),
            "intermediate_steps": result.get("intermediate_steps", [])
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "output": None
        }
