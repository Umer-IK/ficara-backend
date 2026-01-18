from enum import Enum
from typing import Optional, List, Dict, Callable
from dataclasses import dataclass
from datetime import datetime
import json
from app.agents import AgentRole, RoleBasedAgent, MockAgent, AgentFactory
from app.services import DecisionEngine, ArtifactNecessity, AgentService
from app.schemas import ArtifactTypeEnum
from sqlalchemy.orm import Session
from uuid import UUID


class OrchestrationStatus(str, Enum):
    """Status of orchestration workflow."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    PAUSED = "paused"


class AgentExecutionStatus(str, Enum):
    """Status of individual agent execution."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class AgentExecutionResult:
    """Result of executing a single agent."""
    artifact_type: ArtifactTypeEnum
    agent_role: AgentRole
    status: AgentExecutionStatus
    content: Optional[str] = None
    error: Optional[str] = None
    tokens_used: int = 0
    cost_estimate: float = 0.0
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    @property
    def duration_seconds(self) -> Optional[float]:
        """Get execution duration in seconds."""
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None


@dataclass
class OrchestrationPlan:
    """Plan for artifact generation."""
    project_id: UUID
    artifacts_to_generate: List[ArtifactTypeEnum]
    dependencies: Dict[ArtifactTypeEnum, List[ArtifactTypeEnum]]
    execution_order: List[ArtifactTypeEnum]
    total_artifacts: int
    estimated_cost: float = 0.0


class OrchestrationService:
    """Service for orchestrating agent execution and artifact generation."""

    # Map artifact types to agent roles
    ARTIFACT_TO_ROLE = {
        ArtifactTypeEnum.DESIGN_CONTRACT: AgentRole.DESIGNER,
        ArtifactTypeEnum.USER_STORIES: AgentRole.PRODUCT,
        ArtifactTypeEnum.FRONTEND_DESIGN: AgentRole.FRONTEND,
        ArtifactTypeEnum.BACKEND_DESIGN: AgentRole.BACKEND,
        ArtifactTypeEnum.STACK_RECOMMENDATIONS: AgentRole.STACK,
        ArtifactTypeEnum.STATE_MACHINE: AgentRole.BACKEND,
    }

    @staticmethod
    def create_orchestration_plan(
        project_id: UUID,
        project_type,
        requirements: str = "",
        existing_artifacts: set = None,
        use_mock: bool = False
    ) -> OrchestrationPlan:
        """
        Create a plan for artifact generation.

        Args:
            project_id: Project ID
            project_type: Type of project
            requirements: Project requirements
            existing_artifacts: Set of artifact types already generated
            use_mock: Use mock agents for testing

        Returns:
            OrchestrationPlan with execution order and dependencies
        """
        if existing_artifacts is None:
            existing_artifacts = set()

        # Decide which artifacts are necessary
        necessary = DecisionEngine.decide_artifacts(
            project_type=project_type,
            requirements=requirements,
            existing_artifacts=existing_artifacts
        )

        # Filter to only necessary artifacts
        artifacts_to_generate = [
            artifact for artifact, necessity in necessary.items()
            if necessity != ArtifactNecessity.NOT_NEEDED and
            artifact not in existing_artifacts
        ]

        # Get execution order
        execution_order = DecisionEngine.get_artifact_generation_order(necessary)

        # Build dependency map
        dependencies = {
            artifact: DecisionEngine.get_artifact_dependencies(artifact)
            for artifact in artifacts_to_generate
        }

        plan = OrchestrationPlan(
            project_id=project_id,
            artifacts_to_generate=artifacts_to_generate,
            dependencies=dependencies,
            execution_order=execution_order,
            total_artifacts=len(artifacts_to_generate),
        )

        return plan

    @staticmethod
    async def execute_plan(
        plan: OrchestrationPlan,
        db: Session,
        user_id: UUID,
        org_id: Optional[UUID] = None,
        use_mock: bool = False,
        requirements: str = "",
        existing_artifacts: Dict[ArtifactTypeEnum, dict] = None,
        progress_callback: Optional[Callable] = None
    ) -> List[AgentExecutionResult]:
        """
        Execute orchestration plan by running agents in order.

        Args:
            plan: OrchestrationPlan from create_orchestration_plan
            db: Database session
            user_id: User ID
            org_id: Organization ID
            use_mock: Use mock agents
            requirements: Project requirements for context
            existing_artifacts: Previously generated artifacts for context
            progress_callback: Async callback for progress updates

        Returns:
            List of AgentExecutionResult for each artifact
        """
        if existing_artifacts is None:
            existing_artifacts = {}

        results = []
        completed_artifacts = {}

        for artifact_type in plan.execution_order:
            # Skip if not in plan
            if artifact_type not in plan.artifacts_to_generate:
                continue

            # Check if dependencies are satisfied
            deps = plan.dependencies.get(artifact_type, [])
            missing_deps = [dep for dep in deps if dep not in completed_artifacts]

            if missing_deps:
                result = AgentExecutionResult(
                    artifact_type=artifact_type,
                    agent_role=OrchestrationService.ARTIFACT_TO_ROLE.get(artifact_type, AgentRole.BACKEND),
                    status=AgentExecutionStatus.SKIPPED,
                    error=f"Missing dependencies: {[str(d) for d in missing_deps]}"
                )
                results.append(result)
                continue

            # Report progress
            if progress_callback:
                await progress_callback({
                    "artifact": str(artifact_type),
                    "status": "running",
                    "progress": len(completed_artifacts) / plan.total_artifacts
                })

            # Execute agent
            try:
                result = await OrchestrationService._execute_agent(
                    artifact_type=artifact_type,
                    db=db,
                    user_id=user_id,
                    org_id=org_id,
                    use_mock=use_mock,
                    requirements=requirements,
                    existing_artifacts={**existing_artifacts, **completed_artifacts}
                )

                # Store completed artifact for next agents
                if result.status == AgentExecutionStatus.COMPLETED and result.content:
                    try:
                        completed_artifacts[artifact_type] = json.loads(result.content)
                    except json.JSONDecodeError:
                        pass

                results.append(result)

                # Report progress
                if progress_callback:
                    await progress_callback({
                        "artifact": str(artifact_type),
                        "status": "completed",
                        "progress": len(completed_artifacts) / plan.total_artifacts
                    })

            except Exception as e:
                result = AgentExecutionResult(
                    artifact_type=artifact_type,
                    agent_role=OrchestrationService.ARTIFACT_TO_ROLE.get(artifact_type, AgentRole.BACKEND),
                    status=AgentExecutionStatus.FAILED,
                    error=str(e)
                )
                results.append(result)

                # Report error
                if progress_callback:
                    await progress_callback({
                        "artifact": str(artifact_type),
                        "status": "failed",
                        "error": str(e)
                    })

        return results

    @staticmethod
    async def _execute_agent(
        artifact_type: ArtifactTypeEnum,
        db: Session,
        user_id: UUID,
        org_id: Optional[UUID] = None,
        use_mock: bool = False,
        requirements: str = "",
        existing_artifacts: Dict[ArtifactTypeEnum, dict] = None
    ) -> AgentExecutionResult:
        """
        Execute a single agent for artifact generation.

        Args:
            artifact_type: Type of artifact to generate
            db: Database session
            user_id: User ID
            org_id: Organization ID
            use_mock: Use mock agent
            requirements: Project requirements
            existing_artifacts: Context from previously generated artifacts

        Returns:
            AgentExecutionResult with generated content or error
        """
        if existing_artifacts is None:
            existing_artifacts = {}

        start_time = datetime.utcnow()
        agent_role = OrchestrationService.ARTIFACT_TO_ROLE.get(artifact_type, AgentRole.BACKEND)

        try:
            # Get agent
            if use_mock:
                from app.agents import RoleBasedAgent
                agent = RoleBasedAgent(MockAgent(), agent_role)
            else:
                agent = AgentService.get_agent_for_project(db, user_id, org_id, use_mock=False)
                # Override role if needed
                agent.role = agent_role
                agent.system_prompt = agent._get_system_prompt(agent_role)

            # Build prompt with context
            prompt = OrchestrationService._build_agent_prompt(
                artifact_type=artifact_type,
                requirements=requirements,
                existing_artifacts=existing_artifacts
            )

            # Generate
            response = await agent.generate(prompt)

            # Validate JSON
            try:
                content_json = AgentService.parse_agent_response_json(response.content)
                AgentService.validate_artifact_json(content_json, artifact_type.value)
                content = json.dumps(content_json)
            except ValueError as e:
                # Return as-is if validation fails, let caller handle
                content = response.content

            end_time = datetime.utcnow()

            return AgentExecutionResult(
                artifact_type=artifact_type,
                agent_role=agent_role,
                status=AgentExecutionStatus.COMPLETED,
                content=content,
                tokens_used=response.tokens_used,
                cost_estimate=response.cost_estimate,
                started_at=start_time,
                completed_at=end_time
            )

        except Exception as e:
            end_time = datetime.utcnow()
            return AgentExecutionResult(
                artifact_type=artifact_type,
                agent_role=agent_role,
                status=AgentExecutionStatus.FAILED,
                error=str(e),
                started_at=start_time,
                completed_at=end_time
            )

    @staticmethod
    def _build_agent_prompt(
        artifact_type: ArtifactTypeEnum,
        requirements: str,
        existing_artifacts: Dict[ArtifactTypeEnum, dict]
    ) -> str:
        """
        Build prompt for agent with context and previous artifacts.

        Args:
            artifact_type: Type of artifact to generate
            requirements: Project requirements
            existing_artifacts: Previously generated artifacts for context

        Returns:
            Formatted prompt string
        """
        prompt = f"""Generate a {artifact_type.value} artifact.

Project Requirements:
{requirements}

"""

        # Add context from previous artifacts
        if existing_artifacts:
            prompt += "Reference Context from Previous Artifacts:\n"
            for artifact_type_ref, content in existing_artifacts.items():
                prompt += f"\n{artifact_type_ref}: {json.dumps(content, indent=2)}"
            prompt += "\n\n"

        prompt += """Output ONLY valid JSON with no markdown, code blocks, or extra text. 
The JSON must follow the schema for this artifact type."""

        return prompt

    @staticmethod
    def calculate_total_cost(results: List[AgentExecutionResult]) -> float:
        """Calculate total cost of all agent executions."""
        return sum(r.cost_estimate for r in results if r.status == AgentExecutionStatus.COMPLETED)

    @staticmethod
    def calculate_total_tokens(results: List[AgentExecutionResult]) -> int:
        """Calculate total tokens used across all executions."""
        return sum(r.tokens_used for r in results if r.status == AgentExecutionStatus.COMPLETED)

    @staticmethod
    def get_execution_summary(results: List[AgentExecutionResult]) -> dict:
        """
        Get summary statistics of orchestration execution.

        Returns:
            Dict with summary info
        """
        completed = [r for r in results if r.status == AgentExecutionStatus.COMPLETED]
        failed = [r for r in results if r.status == AgentExecutionStatus.FAILED]
        skipped = [r for r in results if r.status == AgentExecutionStatus.SKIPPED]

        total_duration = 0.0
        for r in completed:
            if r.duration_seconds:
                total_duration += r.duration_seconds

        return {
            "total_artifacts": len(results),
            "completed": len(completed),
            "failed": len(failed),
            "skipped": len(skipped),
            "success_rate": len(completed) / len(results) if results else 0,
            "total_tokens": OrchestrationService.calculate_total_tokens(results),
            "total_cost": OrchestrationService.calculate_total_cost(results),
            "total_duration_seconds": total_duration,
            "failed_artifacts": [str(r.artifact_type) for r in failed],
            "skipped_artifacts": [str(r.artifact_type) for r in skipped]
        }
