"""
Task 2: Intent Analysis Service

Identifies the intent/problem type from request text using:
1. Department-specific intent patterns
2. LLM-based intent extraction
3. Keyword matching for common patterns
"""

from typing import Dict, List, Tuple, Optional
import re

from app.config import DEPARTMENT_INTENTS, get_settings


class IntentAnalyzer:
    """
    Intent analysis service for enterprise requests.

    Features:
    - Department-aware intent classification
    - Explainable logic output
    - Pattern-based and LLM-based analysis
    """

    # Intent keywords mapping
    INTENT_KEYWORDS = {
        # HR Intents
        "Hiring": ["hire", "hiring", "recruit", "recruitment", "candidate", "interview", "resume", "job posting", "position"],
        "Leave": ["leave", "vacation", "time off", "pto", "sick", "absence", "holiday"],
        "Onboarding": ["onboard", "onboarding", "new hire", "new employee", "orientation", "first day", "welcome"],
        "Performance": ["performance", "review", "evaluation", "feedback", "goals", "appraisal", "rating"],
        "Benefits": ["benefits", "insurance", "health", "dental", "401k", "retirement", "wellness"],
        "Training": ["training", "learning", "course", "certification", "skill", "development program"],
        "Employee Relations": ["complaint", "grievance", "conflict", "harassment", "policy violation"],

        # Finance Intents
        "Invoice": ["invoice", "bill", "billing", "vendor invoice", "payment request"],
        "Budget": ["budget", "allocation", "funds", "funding", "financial plan"],
        "Expense": ["expense", "reimbursement", "receipt", "travel expense", "claim"],
        "Audit": ["audit", "compliance check", "financial review", "internal audit"],
        "Compliance": ["compliance", "regulation", "regulatory", "sox", "gaap"],
        "Payment": ["payment", "pay", "transfer", "remittance", "disbursement"],
        "Report": ["report", "financial report", "statement", "p&l", "balance sheet"],

        # Sales Intents
        "Lead": ["lead", "prospect", "potential customer", "inquiry", "inbound"],
        "Deal": ["deal", "opportunity", "sales opportunity", "close", "win"],
        "Quote": ["quote", "quotation", "pricing", "proposal price", "estimate"],
        "Contract": ["contract", "agreement", "signing", "renewal", "terms"],
        "Forecast": ["forecast", "prediction", "pipeline", "projection", "target"],
        "Pipeline": ["pipeline", "funnel", "stages", "conversion"],
        "Proposal": ["proposal", "rfp", "bid", "pitch"],

        # Development Intents
        "Bug": ["bug", "defect", "error", "issue", "problem", "not working", "broken", "fix"],
        "Feature": ["feature", "enhancement", "new functionality", "improvement", "add"],
        "Review": ["review", "code review", "pr", "pull request", "merge request"],
        "Deploy": ["deploy", "deployment", "release", "production", "go live", "ship"],
        "Technical Debt": ["technical debt", "refactor", "cleanup", "legacy", "maintenance"],
        "Architecture": ["architecture", "design", "system design", "infrastructure"],
        "Documentation": ["documentation", "docs", "readme", "api docs", "wiki"],

        # QA Intents
        "Testing": ["test", "testing", "qa", "quality", "verify", "validation"],
        "Bug Report": ["bug report", "defect report", "issue found", "test failure"],
        "Automation": ["automation", "automated test", "script", "selenium", "cypress"],
        "Coverage": ["coverage", "test coverage", "code coverage", "uncovered"],
        "Regression": ["regression", "regression test", "backward compatibility"],
        "Quality Metrics": ["metrics", "quality metrics", "defect density", "test metrics"],

        # PM Intents
        "Planning": ["plan", "planning", "roadmap", "schedule", "timeline"],
        "Resource": ["resource", "allocation", "capacity", "team", "staffing"],
        "Risk": ["risk", "risk assessment", "mitigation", "contingency"],
        "Timeline": ["timeline", "deadline", "due date", "milestone", "schedule"],
        "Status": ["status", "update", "progress", "report", "standup"],
        "Sprint": ["sprint", "iteration", "agile", "scrum", "backlog"],
        "Milestone": ["milestone", "deliverable", "checkpoint", "phase"],
    }

    def __init__(self):
        self.settings = get_settings()
        self._llm = None

    @property
    def llm(self):
        """Lazy load the LLM"""
        if self._llm is None:
            from langchain_groq import ChatGroq
            self._llm = ChatGroq(
                api_key=self.settings.groq_api_key,
                model=self.settings.groq_model,
                temperature=0.1,  # Low temperature for consistent classification
            )
        return self._llm

    def _keyword_based_analysis(
        self,
        request_text: str,
        department: str
    ) -> Tuple[Optional[str], float, List[str]]:
        """
        Analyze intent using keyword matching.

        Returns:
            Tuple of (intent, confidence, matched_keywords)
        """
        text_lower = request_text.lower()

        # Get valid intents for the department
        valid_intents = DEPARTMENT_INTENTS.get(department, [])

        intent_scores = {}
        intent_keywords = {}

        for intent in valid_intents:
            keywords = self.INTENT_KEYWORDS.get(intent, [])
            matched = [kw for kw in keywords if kw in text_lower]

            if matched:
                intent_scores[intent] = len(matched)
                intent_keywords[intent] = matched

        if not intent_scores:
            return None, 0.0, []

        # Get best intent
        best_intent = max(intent_scores, key=intent_scores.get)
        max_score = intent_scores[best_intent]

        # Calculate confidence based on matches
        confidence = min(0.9, 0.4 + (max_score * 0.15))

        return best_intent, confidence, intent_keywords.get(best_intent, [])

    async def analyze_with_llm(
        self,
        request_text: str,
        department: str
    ) -> Tuple[str, float, str]:
        """
        Analyze intent using LLM for complex cases.

        Returns:
            Tuple of (intent, confidence, reasoning)
        """
        valid_intents = DEPARTMENT_INTENTS.get(department, [])

        prompt = f"""Analyze this enterprise request and identify the primary intent.

Department: {department}
Request: {request_text}

Valid intents for this department: {', '.join(valid_intents)}

Respond in this exact format:
INTENT: <one of the valid intents>
CONFIDENCE: <0.0 to 1.0>
REASONING: <brief explanation>

Be concise and accurate."""

        try:
            response = await self.llm.ainvoke(prompt)
            content = response.content

            # Parse response
            intent_match = re.search(r'INTENT:\s*(.+?)(?:\n|$)', content)
            confidence_match = re.search(r'CONFIDENCE:\s*([\d.]+)', content)
            reasoning_match = re.search(r'REASONING:\s*(.+?)(?:\n|$)', content, re.DOTALL)

            intent = intent_match.group(1).strip() if intent_match else valid_intents[0]
            confidence = float(confidence_match.group(1)) if confidence_match else 0.7
            reasoning = reasoning_match.group(1).strip() if reasoning_match else "LLM analysis"

            # Validate intent is in valid list
            if intent not in valid_intents:
                # Find closest match
                intent = self._find_closest_intent(intent, valid_intents)

            return intent, min(confidence, 0.95), reasoning

        except Exception as e:
            return valid_intents[0] if valid_intents else "General", 0.5, f"LLM analysis failed: {str(e)}"

    def _find_closest_intent(self, intent: str, valid_intents: List[str]) -> str:
        """Find the closest matching valid intent"""
        intent_lower = intent.lower()
        for valid in valid_intents:
            if valid.lower() in intent_lower or intent_lower in valid.lower():
                return valid
        return valid_intents[0] if valid_intents else "General"

    def analyze(
        self,
        request_text: str,
        department: str
    ) -> Tuple[str, float, str]:
        """
        Analyze intent from request text (synchronous version).

        Args:
            request_text: The request text to analyze
            department: The classified department

        Returns:
            Tuple of (intent, confidence, explanation)
        """
        # Try keyword-based analysis first (fast)
        keyword_intent, keyword_confidence, matched_keywords = self._keyword_based_analysis(
            request_text, department
        )

        if keyword_intent and keyword_confidence >= 0.7:
            explanation = f"Intent '{keyword_intent}' identified based on keywords: {', '.join(matched_keywords[:3])}"
            return keyword_intent, keyword_confidence, explanation

        # Fallback to default intent with lower confidence
        valid_intents = DEPARTMENT_INTENTS.get(department, ["General"])

        if keyword_intent:
            explanation = f"Intent '{keyword_intent}' identified with moderate confidence based on keywords: {', '.join(matched_keywords[:3])}"
            return keyword_intent, keyword_confidence, explanation

        # Return first valid intent as default
        default_intent = valid_intents[0]
        explanation = f"Default intent '{default_intent}' assigned for {department} department"
        return default_intent, 0.5, explanation

    async def analyze_async(
        self,
        request_text: str,
        department: str
    ) -> Tuple[str, float, str]:
        """
        Analyze intent from request text (async version with LLM fallback).

        Args:
            request_text: The request text to analyze
            department: The classified department

        Returns:
            Tuple of (intent, confidence, explanation)
        """
        # Try keyword-based analysis first
        keyword_intent, keyword_confidence, matched_keywords = self._keyword_based_analysis(
            request_text, department
        )

        if keyword_intent and keyword_confidence >= 0.7:
            explanation = f"Intent '{keyword_intent}' identified based on keywords: {', '.join(matched_keywords[:3])}"
            return keyword_intent, keyword_confidence, explanation

        # Use LLM for complex cases
        llm_intent, llm_confidence, llm_reasoning = await self.analyze_with_llm(
            request_text, department
        )

        # Combine results if both available
        if keyword_intent and keyword_confidence > 0.4:
            if keyword_intent == llm_intent:
                # Agreement boosts confidence
                final_confidence = min(0.95, (keyword_confidence + llm_confidence) / 2 + 0.1)
                explanation = f"Intent '{llm_intent}' confirmed by both keyword and LLM analysis. {llm_reasoning}"
            else:
                # Use LLM result but note discrepancy
                final_confidence = llm_confidence * 0.9
                explanation = f"LLM analysis: {llm_reasoning}. (Keyword analysis suggested '{keyword_intent}')"
            return llm_intent, final_confidence, explanation

        return llm_intent, llm_confidence, f"LLM analysis: {llm_reasoning}"


# Singleton instance
_analyzer_instance: Optional[IntentAnalyzer] = None


def get_intent_analyzer() -> IntentAnalyzer:
    """Get singleton instance of IntentAnalyzer"""
    global _analyzer_instance
    if _analyzer_instance is None:
        _analyzer_instance = IntentAnalyzer()
    return _analyzer_instance
