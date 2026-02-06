from enum import Enum
from typing import Set, Optional, List
from app.models import ProjectType
from app.schemas import ArtifactTypeEnum


class ArtifactNecessity(str, Enum):
    """Necessity level for artifacts."""
    REQUIRED = "required"
    RECOMMENDED = "recommended"
    OPTIONAL = "optional"
    NOT_NEEDED = "not_needed"


class DecisionEngine:
    """
    Rule-based decision engine for determining which artifacts are necessary
    based on project type, requirements, and features.
    """

    # Base artifact requirements by project type
    BASE_ARTIFACTS = {
        ProjectType.FRONTEND: {
            ArtifactTypeEnum.DESIGN_CONTRACT: ArtifactNecessity.REQUIRED,
            ArtifactTypeEnum.FRONTEND_DESIGN: ArtifactNecessity.REQUIRED,
            ArtifactTypeEnum.USER_STORIES: ArtifactNecessity.RECOMMENDED,
            ArtifactTypeEnum.STACK_RECOMMENDATIONS: ArtifactNecessity.RECOMMENDED,
            ArtifactTypeEnum.BACKEND_DESIGN: ArtifactNecessity.NOT_NEEDED,
            ArtifactTypeEnum.STATE_MACHINE: ArtifactNecessity.OPTIONAL,
        },
        ProjectType.BACKEND: {
            ArtifactTypeEnum.BACKEND_DESIGN: ArtifactNecessity.REQUIRED,
            ArtifactTypeEnum.USER_STORIES: ArtifactNecessity.REQUIRED,
            ArtifactTypeEnum.STACK_RECOMMENDATIONS: ArtifactNecessity.RECOMMENDED,
            ArtifactTypeEnum.DESIGN_CONTRACT: ArtifactNecessity.NOT_NEEDED,
            ArtifactTypeEnum.FRONTEND_DESIGN: ArtifactNecessity.NOT_NEEDED,
            ArtifactTypeEnum.STATE_MACHINE: ArtifactNecessity.OPTIONAL,
        },
        ProjectType.FULLSTACK: {
            ArtifactTypeEnum.DESIGN_CONTRACT: ArtifactNecessity.REQUIRED,
            ArtifactTypeEnum.FRONTEND_DESIGN: ArtifactNecessity.REQUIRED,
            ArtifactTypeEnum.BACKEND_DESIGN: ArtifactNecessity.REQUIRED,
            ArtifactTypeEnum.USER_STORIES: ArtifactNecessity.REQUIRED,
            ArtifactTypeEnum.STACK_RECOMMENDATIONS: ArtifactNecessity.REQUIRED,
            ArtifactTypeEnum.STATE_MACHINE: ArtifactNecessity.OPTIONAL,
        },
    }

    # Keywords triggering additional artifacts
    STATE_MACHINE_KEYWORDS = {
        "workflow", "state", "status", "payment", "order", "process",
        "transition", "approval", "review", "pending", "completed",
        "cancelled", "machine", "fsm", "statemachine"
    }

    REAL_TIME_KEYWORDS = {
        "real-time", "realtime", "live", "websocket", "notification",
        "push", "streaming", "socket.io", "sse"
    }

    SEARCH_KEYWORDS = {
        "search", "filter", "query", "full-text", "elasticsearch",
        "algolia", "meilisearch", "similarity", "vector"
    }

    @staticmethod
    def decide_artifacts(
        project_type: ProjectType,
        requirements: str = "",
        existing_artifacts: Set[ArtifactTypeEnum] = None
    ) -> dict:
        """
        Decide which artifacts are necessary for a project.

        Args:
            project_type: Type of project (frontend/backend/fullstack)
            requirements: Project requirements/description text
            existing_artifacts: Set of artifacts already generated

        Returns:
            Dict mapping artifact type to necessity level
        """
        if existing_artifacts is None:
            existing_artifacts = set()

        # Start with base artifacts for project type
        necessary = DecisionEngine.BASE_ARTIFACTS.get(
            project_type,
            DecisionEngine.BASE_ARTIFACTS[ProjectType.FULLSTACK]
        ).copy()

        # Analyze requirements for conditional artifacts
        requirements_lower = requirements.lower()

        # State machine decision
        if DecisionEngine._has_state_machine_keywords(requirements_lower):
            necessary[ArtifactTypeEnum.STATE_MACHINE] = ArtifactNecessity.REQUIRED
        elif ArtifactTypeEnum.STATE_MACHINE not in necessary or \
             necessary[ArtifactTypeEnum.STATE_MACHINE] == ArtifactNecessity.NOT_NEEDED:
            necessary[ArtifactTypeEnum.STATE_MACHINE] = ArtifactNecessity.OPTIONAL

        # Don't re-decide artifacts that already exist
        for artifact_type in existing_artifacts:
            if artifact_type in necessary:
                # Upgrade from NOT_NEEDED to OPTIONAL if exists
                if necessary[artifact_type] == ArtifactNecessity.NOT_NEEDED:
                    necessary[artifact_type] = ArtifactNecessity.OPTIONAL

        return necessary

    @staticmethod
    def _has_state_machine_keywords(text: str) -> bool:
        """Check if text contains state machine keywords."""
        return any(keyword in text for keyword in DecisionEngine.STATE_MACHINE_KEYWORDS)

    @staticmethod
    def _has_realtime_keywords(text: str) -> bool:
        """Check if text contains real-time keywords."""
        return any(keyword in text for keyword in DecisionEngine.REAL_TIME_KEYWORDS)

    @staticmethod
    def _has_search_keywords(text: str) -> bool:
        """Check if text contains search keywords."""
        return any(keyword in text for keyword in DecisionEngine.SEARCH_KEYWORDS)

    @staticmethod
    def get_artifact_generation_order(
        necessary_artifacts: dict
    ) -> List[ArtifactTypeEnum]:
        """
        Get optimal order to generate artifacts (dependencies first).

        Updated Order:
        1. User Stories (no dependencies) - defines what to build
        2. Design Contract (no dependencies) - defines how it looks
        3. Stack Recommendations (no dependencies) - defines tech choices
        4. Backend Design (depends on User Stories + Stack) - API/DB design
        5. Frontend Design (depends on Backend + Design Contract) - UI design
        6. State Machine (independent, optional) - workflow logic

        Args:
            necessary_artifacts: Dict from decide_artifacts()

        Returns:
            List of artifact types in generation order
        """
        order = [
            ArtifactTypeEnum.USER_STORIES,
            ArtifactTypeEnum.DESIGN_CONTRACT,
            ArtifactTypeEnum.STACK_RECOMMENDATIONS,
            ArtifactTypeEnum.BACKEND_DESIGN,
            ArtifactTypeEnum.FRONTEND_DESIGN,
            ArtifactTypeEnum.STATE_MACHINE,
        ]

        # Filter to only necessary artifacts
        result = [
            artifact for artifact in order
            if artifact in necessary_artifacts and
            necessary_artifacts[artifact] != ArtifactNecessity.NOT_NEEDED
        ]

        return result

    @staticmethod
    def should_regenerate_artifacts(
        old_artifacts: dict,
        new_requirements: str,
        changed_fields: Set[str]
    ) -> dict:
        """
        Determine which artifacts should be regenerated based on changes.

        Args:
            old_artifacts: Dict of existing artifacts
            new_requirements: Updated requirements text
            changed_fields: Set of field names that changed (e.g., {"name", "description"})

        Returns:
            Dict mapping artifact type to bool (whether to regenerate)
        """
        regenerate = {
            artifact: False
            for artifact in old_artifacts.keys()
        }

        # If description/requirements changed, likely need to update everything
        if "description" in changed_fields or "name" in changed_fields:
            for artifact in regenerate:
                if artifact != ArtifactTypeEnum.STACK_RECOMMENDATIONS:
                    regenerate[artifact] = True

        # If project type changed, need complete regeneration
        if "project_type" in changed_fields:
            for artifact in regenerate:
                regenerate[artifact] = True

        # Check for specific feature additions via keyword analysis
        if DecisionEngine._has_state_machine_keywords(new_requirements):
            if ArtifactTypeEnum.STATE_MACHINE in regenerate:
                regenerate[ArtifactTypeEnum.STATE_MACHINE] = True

        return regenerate

    @staticmethod
    def validate_artifacts(
        artifacts: dict[ArtifactTypeEnum, dict],
        project_type: ProjectType
    ) -> tuple[bool, list[str]]:
        """
        Validate that all necessary artifacts exist and are complete.

        Args:
            artifacts: Dict of artifact type to content
            project_type: Project type for checking requirements

        Returns:
            Tuple (is_valid, list of missing/incomplete artifacts)
        """
        issues = []
        base_required = {
            artifact: necessity
            for artifact, necessity in DecisionEngine.BASE_ARTIFACTS[project_type].items()
            if necessity == ArtifactNecessity.REQUIRED
        }

        for artifact_type, necessity in base_required.items():
            if artifact_type not in artifacts:
                issues.append(f"Missing required artifact: {artifact_type}")
            elif not artifacts[artifact_type]:
                issues.append(f"Empty artifact: {artifact_type}")

        return len(issues) == 0, issues

    @staticmethod
    def get_artifact_dependencies(artifact_type: ArtifactTypeEnum) -> Set[ArtifactTypeEnum]:
        """
        Get dependencies for an artifact type.

        Updated dependencies:
        - User Stories: no dependencies (derives from requirements)
        - Design Contract: no dependencies (derives from requirements + assets)
        - Stack Recommendations: no dependencies (derives from requirements)
        - Backend Design: depends on User Stories + Stack Recommendations
        - Frontend Design: depends on Backend Design + Design Contract
        - State Machine: no dependencies (optional, can be generated anytime)

        Args:
            artifact_type: Type of artifact

        Returns:
            Set of artifact types it depends on
        """
        dependencies = {
            ArtifactTypeEnum.USER_STORIES: set(),
            ArtifactTypeEnum.DESIGN_CONTRACT: set(),
            ArtifactTypeEnum.STACK_RECOMMENDATIONS: set(),
            ArtifactTypeEnum.BACKEND_DESIGN: {
                ArtifactTypeEnum.USER_STORIES,
                ArtifactTypeEnum.STACK_RECOMMENDATIONS
            },
            ArtifactTypeEnum.FRONTEND_DESIGN: {
                ArtifactTypeEnum.BACKEND_DESIGN,
                ArtifactTypeEnum.DESIGN_CONTRACT
            },
            ArtifactTypeEnum.STATE_MACHINE: set(),
        }

        return dependencies.get(artifact_type, set())
