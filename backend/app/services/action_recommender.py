"""
Task 2: Action Recommendation Service

Recommends the next best action based on:
1. Department and intent
2. Current workflow stage
3. Priority level
4. Historical patterns
"""

from typing import Dict, List, Tuple, Optional

from app.config import ACTION_TEMPLATES, get_settings


class ActionRecommender:
    """
    Action recommendation service for enterprise requests.

    Features:
    - Department-specific action templates
    - Priority-aware recommendations
    - Human approval flag logic
    - Explainable recommendations
    """

    # Priority weights for action ordering
    PRIORITY_WEIGHTS = {
        "Critical": 1.0,
        "High": 0.8,
        "Medium": 0.5,
        "Low": 0.3
    }

    # Stage-based action modifiers
    STAGE_ACTIONS = {
        "Initial": ["Review", "Assess", "Validate", "Triage"],
        "In Progress": ["Continue", "Update", "Monitor", "Escalate"],
        "Review": ["Approve", "Reject", "Request changes", "Verify"],
        "Approval": ["Final approve", "Delegate", "Defer", "Expedite"],
        "Completed": ["Archive", "Document", "Follow up", "Close"]
    }

    # High-risk action patterns that require human approval
    HIGH_RISK_PATTERNS = [
        "approve", "approve",
        "hire", "terminate",
        "payment", "transfer",
        "deploy to production",
        "delete", "remove permanently",
        "contract sign",
        "budget approve",
        "access grant"
    ]

    def __init__(self):
        self.settings = get_settings()

    def recommend(
        self,
        department: str,
        intent: str,
        current_stage: Optional[str] = None,
        priority: str = "Medium",
        confidence: float = 0.7
    ) -> Tuple[str, float, bool, str, List[str]]:
        """
        Recommend next best action.

        Args:
            department: The classified department
            intent: The identified intent
            current_stage: Current workflow stage
            priority: Request priority
            confidence: Classification confidence

        Returns:
            Tuple of (recommended_action, action_confidence, requires_human_approval, explanation, alternatives)
        """
        # Get action templates for department and intent
        dept_actions = ACTION_TEMPLATES.get(department, {})
        intent_actions = dept_actions.get(intent, [])

        if not intent_actions:
            # Fallback to generic actions
            intent_actions = self._get_generic_actions(department, intent)

        # Select best action based on stage
        recommended_action, action_confidence = self._select_action(
            intent_actions,
            current_stage,
            priority
        )

        # Determine if human approval is required
        requires_approval = self._requires_human_approval(
            recommended_action,
            confidence,
            priority,
            department
        )

        # Generate explanation
        explanation = self._generate_explanation(
            recommended_action,
            department,
            intent,
            current_stage,
            priority,
            requires_approval
        )

        # Get alternative actions
        alternatives = [a for a in intent_actions if a != recommended_action][:3]

        return recommended_action, action_confidence, requires_approval, explanation, alternatives

    def _select_action(
        self,
        actions: List[str],
        current_stage: Optional[str],
        priority: str
    ) -> Tuple[str, float]:
        """Select the most appropriate action"""
        if not actions:
            return "Review and assess request", 0.5

        # If stage is provided, try to match stage-appropriate actions
        if current_stage:
            stage_keywords = self.STAGE_ACTIONS.get(current_stage, [])
            for action in actions:
                for keyword in stage_keywords:
                    if keyword.lower() in action.lower():
                        priority_weight = self.PRIORITY_WEIGHTS.get(priority, 0.5)
                        return action, 0.7 + (priority_weight * 0.2)

        # Default to first action with priority-based confidence
        priority_weight = self.PRIORITY_WEIGHTS.get(priority, 0.5)
        return actions[0], 0.6 + (priority_weight * 0.2)

    def _get_generic_actions(self, department: str, intent: str) -> List[str]:
        """Get generic actions when templates aren't available"""
        generic_actions = [
            f"Review {intent.lower()} request",
            f"Assess requirements for {intent.lower()}",
            f"Route to {department} team for handling",
            f"Schedule follow-up for {intent.lower()}"
        ]
        return generic_actions

    def _requires_human_approval(
        self,
        action: str,
        confidence: float,
        priority: str,
        department: str
    ) -> bool:
        """Determine if human approval is required"""
        # Check if human review is enabled
        if not self.settings.enable_human_review:
            return False

        # Low confidence always requires approval
        if confidence < self.settings.confidence_threshold:
            return True

        # Critical priority requires approval
        if priority == "Critical":
            return True

        # High-risk actions require approval
        action_lower = action.lower()
        for pattern in self.HIGH_RISK_PATTERNS:
            if pattern in action_lower:
                return True

        # Finance and HR departments have stricter requirements
        if department in ["Finance", "HR"]:
            if confidence < self.settings.high_confidence_threshold:
                return True

        return False

    def _generate_explanation(
        self,
        action: str,
        department: str,
        intent: str,
        current_stage: Optional[str],
        priority: str,
        requires_approval: bool
    ) -> str:
        """Generate explanation for the recommendation"""
        explanation_parts = []

        explanation_parts.append(
            f"Recommended action for {department}/{intent}: '{action}'."
        )

        if current_stage:
            explanation_parts.append(f"Current stage: {current_stage}.")

        explanation_parts.append(f"Priority: {priority}.")

        if requires_approval:
            explanation_parts.append("Human approval required before execution.")

        return " ".join(explanation_parts)

    def get_action_sequence(
        self,
        department: str,
        intent: str,
        current_stage: Optional[str] = None
    ) -> List[Dict[str, str]]:
        """
        Get a sequence of actions for workflow planning.

        Returns:
            List of action dictionaries with action and next_stage
        """
        dept_actions = ACTION_TEMPLATES.get(department, {})
        intent_actions = dept_actions.get(intent, [])

        if not intent_actions:
            intent_actions = self._get_generic_actions(department, intent)

        stages = ["Initial", "In Progress", "Review", "Approval", "Completed"]

        sequence = []
        for i, action in enumerate(intent_actions[:len(stages)]):
            stage = stages[i] if i < len(stages) else stages[-1]
            next_stage = stages[i + 1] if i + 1 < len(stages) else "Completed"

            sequence.append({
                "action": action,
                "current_stage": stage,
                "next_stage": next_stage
            })

        return sequence


# Singleton instance
_recommender_instance: Optional[ActionRecommender] = None


def get_action_recommender() -> ActionRecommender:
    """Get singleton instance of ActionRecommender"""
    global _recommender_instance
    if _recommender_instance is None:
        _recommender_instance = ActionRecommender()
    return _recommender_instance
