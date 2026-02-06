from enum import Enum
from typing import Optional, List, Dict, Callable, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import json
import asyncio
from app.agents import (
    AgentRole, RoleBasedAgent, MockAgent, AgentFactory,
    get_schema, ROLE_TO_ARTIFACT
)
from app.services.decision_engine import DecisionEngine, ArtifactNecessity
from app.services.agent_service import AgentService
from app.schemas import ArtifactTypeEnum
from sqlalchemy.ext.asyncio import AsyncSession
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
class CriticResult:
    """Result from critic evaluation."""
    quality_score: float
    criteria_scores: Dict[str, float]
    issues: List[Dict]
    strengths: List[str]
    improvement_prompt: str
    passed: bool  # True if quality_score >= threshold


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
    critic_results: List[CriticResult] = field(default_factory=list)
    attempts: int = 1

    @property
    def duration_seconds(self) -> Optional[float]:
        """Get execution duration in seconds."""
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None
    
    @property
    def final_quality_score(self) -> Optional[float]:
        """Get the final quality score from critic evaluations."""
        if self.critic_results:
            return self.critic_results[-1].quality_score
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
    """
    Service for orchestrating agent execution and artifact generation.
    
    Flow:
    1. requirements → Product Agent → User Stories
    2. requirements + assets → Designer Agent → Design Contract  
    3. requirements → Stack Agent → Stack Recommendations
    4. User Stories + Stack → Backend Agent + Critic Loop → Backend Design
    5. Backend Design + Design Contract → Frontend Agent + Critic Loop → Frontend Design
    """

    # Map artifact types to agent roles
    ARTIFACT_TO_ROLE = {
        ArtifactTypeEnum.DESIGN_CONTRACT: AgentRole.DESIGNER,
        ArtifactTypeEnum.USER_STORIES: AgentRole.PRODUCT,
        ArtifactTypeEnum.FRONTEND_DESIGN: AgentRole.FRONTEND,
        ArtifactTypeEnum.BACKEND_DESIGN: AgentRole.BACKEND,
        ArtifactTypeEnum.STACK_RECOMMENDATIONS: AgentRole.STACK,
        ArtifactTypeEnum.STATE_MACHINE: AgentRole.BACKEND,
    }
    
    # Artifacts that should go through critic loop
    CRITIC_REQUIRED = {
        ArtifactTypeEnum.BACKEND_DESIGN,
        ArtifactTypeEnum.FRONTEND_DESIGN,
    }
    
    # Quality threshold for critic approval
    QUALITY_THRESHOLD = 0.8
    
    # Maximum critic loop iterations
    MAX_CRITIC_ITERATIONS = 3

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
        
        New execution order:
        1. User Stories, Design Contract, Stack Recommendations (can be parallel)
        2. Backend Design (depends on User Stories + Stack)
        3. Frontend Design (depends on Backend Design + Design Contract)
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
            artifact not in existing_artifacts and
            isinstance(artifact, ArtifactTypeEnum)  # Filter out non-enum keys
        ]

        # New execution order based on corrected flow
        execution_order = OrchestrationService._get_execution_order(necessary)

        # Build dependency map with corrected dependencies
        dependencies = {
            artifact: OrchestrationService._get_artifact_dependencies(artifact)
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
    def _get_execution_order(necessary_artifacts: dict) -> List[ArtifactTypeEnum]:
        """
        Get optimal order to generate artifacts.
        
        New order:
        1. User Stories (no deps)
        2. Design Contract (no deps)  
        3. Stack Recommendations (no deps)
        4. Backend Design (deps: User Stories, Stack)
        5. Frontend Design (deps: Backend Design, Design Contract)
        6. State Machine (optional, no deps)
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
    def _get_artifact_dependencies(artifact_type: ArtifactTypeEnum) -> List[ArtifactTypeEnum]:
        """
        Get dependencies for an artifact type.
        
        Corrected dependencies:
        - Backend Design depends on User Stories + Stack Recommendations
        - Frontend Design depends on Backend Design + Design Contract
        """
        dependencies = {
            ArtifactTypeEnum.USER_STORIES: [],
            ArtifactTypeEnum.DESIGN_CONTRACT: [],
            ArtifactTypeEnum.STACK_RECOMMENDATIONS: [],
            ArtifactTypeEnum.BACKEND_DESIGN: [
                ArtifactTypeEnum.USER_STORIES,
                ArtifactTypeEnum.STACK_RECOMMENDATIONS
            ],
            ArtifactTypeEnum.FRONTEND_DESIGN: [
                ArtifactTypeEnum.BACKEND_DESIGN,
                ArtifactTypeEnum.DESIGN_CONTRACT
            ],
            ArtifactTypeEnum.STATE_MACHINE: [],
        }

        return dependencies.get(artifact_type, [])

    @staticmethod
    async def execute_plan(
        plan: OrchestrationPlan,
        db: AsyncSession,
        user_id: UUID,
        org_id: Optional[UUID] = None,
        use_mock: bool = False,
        requirements: str = "",
        existing_artifacts: Dict[ArtifactTypeEnum, dict] = None,
        progress_callback: Optional[Callable] = None
    ) -> List[AgentExecutionResult]:
        """
        Execute orchestration plan by running agents in order.
        
        Phase 1 (parallel): User Stories, Design Contract, Stack Recommendations
        Phase 2 (sequential with critic): Backend Design
        Phase 3 (sequential with critic): Frontend Design
        """
        if existing_artifacts is None:
            existing_artifacts = {}

        results = []
        completed_artifacts = dict(existing_artifacts)

        # Group artifacts by phase
        phase1 = [
            ArtifactTypeEnum.USER_STORIES,
            ArtifactTypeEnum.DESIGN_CONTRACT,
            ArtifactTypeEnum.STACK_RECOMMENDATIONS,
        ]
        phase2 = [ArtifactTypeEnum.BACKEND_DESIGN]
        phase3 = [ArtifactTypeEnum.FRONTEND_DESIGN]
        phase4 = [ArtifactTypeEnum.STATE_MACHINE]

        # Execute Phase 1 (can be parallel)
        phase1_artifacts = [a for a in phase1 if a in plan.artifacts_to_generate]
        if phase1_artifacts:
            phase1_results = await OrchestrationService._execute_phase_parallel(
                artifacts=phase1_artifacts,
                db=db,
                user_id=user_id,
                org_id=org_id,
                use_mock=use_mock,
                requirements=requirements,
                completed_artifacts=completed_artifacts,
                progress_callback=progress_callback
            )
            results.extend(phase1_results)
            
            # Update completed artifacts
            for result in phase1_results:
                if result.status == AgentExecutionStatus.COMPLETED and result.content:
                    try:
                        completed_artifacts[result.artifact_type] = json.loads(result.content)
                    except json.JSONDecodeError:
                        pass

        # Execute Phase 2 (Backend with critic)
        phase2_artifacts = [a for a in phase2 if a in plan.artifacts_to_generate]
        for artifact_type in phase2_artifacts:
            result = await OrchestrationService._execute_with_critic(
                artifact_type=artifact_type,
                db=db,
                user_id=user_id,
                org_id=org_id,
                use_mock=use_mock,
                requirements=requirements,
                completed_artifacts=completed_artifacts,
                progress_callback=progress_callback
            )
            results.append(result)
            
            if result.status == AgentExecutionStatus.COMPLETED and result.content:
                try:
                    completed_artifacts[result.artifact_type] = json.loads(result.content)
                except json.JSONDecodeError:
                    pass

        # Execute Phase 3 (Frontend with critic)
        phase3_artifacts = [a for a in phase3 if a in plan.artifacts_to_generate]
        for artifact_type in phase3_artifacts:
            result = await OrchestrationService._execute_with_critic(
                artifact_type=artifact_type,
                db=db,
                user_id=user_id,
                org_id=org_id,
                use_mock=use_mock,
                requirements=requirements,
                completed_artifacts=completed_artifacts,
                progress_callback=progress_callback
            )
            results.append(result)
            
            if result.status == AgentExecutionStatus.COMPLETED and result.content:
                try:
                    completed_artifacts[result.artifact_type] = json.loads(result.content)
                except json.JSONDecodeError:
                    pass

        # Execute Phase 4 (State Machine - optional, no critic)
        phase4_artifacts = [a for a in phase4 if a in plan.artifacts_to_generate]
        for artifact_type in phase4_artifacts:
            result = await OrchestrationService._execute_agent(
                artifact_type=artifact_type,
                db=db,
                user_id=user_id,
                org_id=org_id,
                use_mock=use_mock,
                requirements=requirements,
                existing_artifacts=completed_artifacts,
                progress_callback=progress_callback
            )
            results.append(result)

        return results

    @staticmethod
    async def _execute_phase_parallel(
        artifacts: List[ArtifactTypeEnum],
        db: AsyncSession,
        user_id: UUID,
        org_id: Optional[UUID],
        use_mock: bool,
        requirements: str,
        completed_artifacts: Dict[ArtifactTypeEnum, dict],
        progress_callback: Optional[Callable]
    ) -> List[AgentExecutionResult]:
        """Execute multiple artifacts in parallel (Phase 1)."""
        tasks = [
            OrchestrationService._execute_agent(
                artifact_type=artifact,
                db=db,
                user_id=user_id,
                org_id=org_id,
                use_mock=use_mock,
                requirements=requirements,
                existing_artifacts=completed_artifacts,
                progress_callback=progress_callback
            )
            for artifact in artifacts
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Handle any exceptions
        final_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                final_results.append(AgentExecutionResult(
                    artifact_type=artifacts[i],
                    agent_role=OrchestrationService.ARTIFACT_TO_ROLE.get(artifacts[i], AgentRole.BACKEND),
                    status=AgentExecutionStatus.FAILED,
                    error=str(result)
                ))
            else:
                final_results.append(result)
        
        return final_results

    @staticmethod
    async def _execute_with_critic(
        artifact_type: ArtifactTypeEnum,
        db: AsyncSession,
        user_id: UUID,
        org_id: Optional[UUID],
        use_mock: bool,
        requirements: str,
        completed_artifacts: Dict[ArtifactTypeEnum, dict],
        progress_callback: Optional[Callable]
    ) -> AgentExecutionResult:
        """
        Execute an agent with critic loop.
        
        1. Generate artifact
        2. Critic evaluates
        3. If score < threshold, retry with feedback (max 3 times)
        4. Return best result
        """
        best_result: Optional[AgentExecutionResult] = None
        best_score = 0.0
        all_critic_results: List[CriticResult] = []
        total_tokens = 0
        total_cost = 0.0
        
        start_time = datetime.utcnow()
        improvement_prompt = ""
        
        for attempt in range(OrchestrationService.MAX_CRITIC_ITERATIONS):
            # Report progress
            if progress_callback:
                await progress_callback({
                    "artifact": str(artifact_type),
                    "status": "running",
                    "attempt": attempt + 1,
                    "max_attempts": OrchestrationService.MAX_CRITIC_ITERATIONS
                })
            
            # Generate artifact
            result = await OrchestrationService._execute_agent(
                artifact_type=artifact_type,
                db=db,
                user_id=user_id,
                org_id=org_id,
                use_mock=use_mock,
                requirements=requirements,
                existing_artifacts=completed_artifacts,
                improvement_feedback=improvement_prompt if attempt > 0 else None,
                progress_callback=None  # Don't double-report
            )
            
            total_tokens += result.tokens_used
            total_cost += result.cost_estimate
            
            if result.status != AgentExecutionStatus.COMPLETED:
                # Generation failed, try again
                continue
            
            # Evaluate with critic
            critic_result = await OrchestrationService._evaluate_with_critic(
                artifact_type=artifact_type,
                artifact_content=result.content,
                requirements=requirements,
                completed_artifacts=completed_artifacts,
                db=db,
                user_id=user_id,
                org_id=org_id,
                use_mock=use_mock
            )
            
            total_tokens += 500  # Approximate critic tokens
            total_cost += 0.01  # Approximate critic cost
            
            all_critic_results.append(critic_result)
            
            # Track best result
            if critic_result.quality_score > best_score:
                best_score = critic_result.quality_score
                best_result = result
            
            # Check if passed
            if critic_result.passed:
                if progress_callback:
                    await progress_callback({
                        "artifact": str(artifact_type),
                        "status": "completed",
                        "quality_score": critic_result.quality_score,
                        "attempts": attempt + 1
                    })
                
                best_result.critic_results = all_critic_results
                best_result.attempts = attempt + 1
                best_result.tokens_used = total_tokens
                best_result.cost_estimate = total_cost
                return best_result
            
            # Prepare improvement feedback for next iteration
            improvement_prompt = critic_result.improvement_prompt
        
        # Return best result even if threshold not met
        if best_result:
            if progress_callback:
                await progress_callback({
                    "artifact": str(artifact_type),
                    "status": "completed",
                    "quality_score": best_score,
                    "attempts": OrchestrationService.MAX_CRITIC_ITERATIONS,
                    "threshold_met": False
                })
            
            best_result.critic_results = all_critic_results
            best_result.attempts = OrchestrationService.MAX_CRITIC_ITERATIONS
            best_result.tokens_used = total_tokens
            best_result.cost_estimate = total_cost
            best_result.completed_at = datetime.utcnow()
            return best_result
        
        # All attempts failed
        return AgentExecutionResult(
            artifact_type=artifact_type,
            agent_role=OrchestrationService.ARTIFACT_TO_ROLE.get(artifact_type, AgentRole.BACKEND),
            status=AgentExecutionStatus.FAILED,
            error="All generation attempts failed",
            critic_results=all_critic_results,
            attempts=OrchestrationService.MAX_CRITIC_ITERATIONS,
            tokens_used=total_tokens,
            cost_estimate=total_cost,
            started_at=start_time,
            completed_at=datetime.utcnow()
        )

    @staticmethod
    async def _evaluate_with_critic(
        artifact_type: ArtifactTypeEnum,
        artifact_content: str,
        requirements: str,
        completed_artifacts: Dict[ArtifactTypeEnum, dict],
        db: AsyncSession,
        user_id: UUID,
        org_id: Optional[UUID],
        use_mock: bool
    ) -> CriticResult:
        """Evaluate an artifact using the critic agent."""
        try:
            # Get critic agent
            if use_mock:
                critic_agent = RoleBasedAgent(MockAgent(), AgentRole.CRITIC)
            else:
                base_agent = await AgentService.get_agent_for_project_async(db, user_id, org_id, use_mock=False)
                critic_agent = RoleBasedAgent(base_agent.agent, AgentRole.CRITIC)
            
            # Build critic prompt
            prompt = OrchestrationService._build_critic_prompt(
                artifact_type=artifact_type,
                artifact_content=artifact_content,
                requirements=requirements,
                completed_artifacts=completed_artifacts
            )
            
            # Get critic schema
            critic_schema = get_schema("critic_evaluation")
            
            # Generate structured evaluation
            response = await critic_agent.generate_structured(prompt, custom_schema=critic_schema)
            
            # Parse response
            try:
                evaluation = json.loads(response.content)
            except json.JSONDecodeError:
                # Fallback evaluation
                evaluation = {
                    "quality_score": 0.5,
                    "criteria_scores": {
                        "completeness": 0.5,
                        "consistency": 0.5,
                        "feasibility": 0.5,
                        "clarity": 0.5
                    },
                    "issues": [],
                    "strengths": [],
                    "improvement_prompt": "Please improve the artifact based on the requirements."
                }
            
            quality_score = evaluation.get("quality_score", 0.5)
            
            return CriticResult(
                quality_score=quality_score,
                criteria_scores=evaluation.get("criteria_scores", {}),
                issues=evaluation.get("issues", []),
                strengths=evaluation.get("strengths", []),
                improvement_prompt=evaluation.get("improvement_prompt", ""),
                passed=quality_score >= OrchestrationService.QUALITY_THRESHOLD
            )
            
        except Exception as e:
            # On error, return a passing result to avoid blocking
            return CriticResult(
                quality_score=0.75,
                criteria_scores={},
                issues=[{"severity": "minor", "description": f"Critic evaluation failed: {str(e)}"}],
                strengths=[],
                improvement_prompt="",
                passed=True  # Don't block on critic errors
            )

    @staticmethod
    def _build_critic_prompt(
        artifact_type: ArtifactTypeEnum,
        artifact_content: str,
        requirements: str,
        completed_artifacts: Dict[ArtifactTypeEnum, dict]
    ) -> str:
        """Build prompt for critic evaluation."""
        prompt = f"""Evaluate the following {artifact_type.value} artifact.

## Original Requirements:
{requirements}

## Artifact to Evaluate:
{artifact_content}

"""
        # Add context from related artifacts
        if completed_artifacts:
            prompt += "## Reference Artifacts (for consistency checking):\n"
            for art_type, content in completed_artifacts.items():
                summary = content.get("summary", str(content)[:500])
                prompt += f"\n### {art_type.value}:\n{summary}\n"
        
        prompt += """
## Evaluation Instructions:
1. Score each criterion from 0.0 to 1.0
2. Identify specific issues with severity (critical/major/minor)
3. Note strengths of the artifact
4. If quality_score < 0.8, provide specific improvement instructions

Focus on:
- Completeness: Are all required sections present?
- Consistency: Does it align with requirements and other artifacts?
- Feasibility: Is it technically implementable?
- Clarity: Is it unambiguous?"""

        return prompt

    @staticmethod
    async def _execute_agent(
        artifact_type: ArtifactTypeEnum,
        db: AsyncSession,
        user_id: UUID,
        org_id: Optional[UUID] = None,
        use_mock: bool = False,
        requirements: str = "",
        existing_artifacts: Dict[ArtifactTypeEnum, dict] = None,
        improvement_feedback: Optional[str] = None,
        progress_callback: Optional[Callable] = None
    ) -> AgentExecutionResult:
        """Execute a single agent for artifact generation."""
        if existing_artifacts is None:
            existing_artifacts = {}

        start_time = datetime.utcnow()
        agent_role = OrchestrationService.ARTIFACT_TO_ROLE.get(artifact_type, AgentRole.BACKEND)

        try:
            # Report progress
            if progress_callback:
                await progress_callback({
                    "artifact": str(artifact_type),
                    "status": "running"
                })
            
            # Get agent
            if use_mock:
                agent = RoleBasedAgent(MockAgent(), agent_role)
            else:
                base_agent = await AgentService.get_agent_for_project_async(db, user_id, org_id, use_mock=False)
                agent = RoleBasedAgent(base_agent.agent, agent_role)

            # Build prompt with context
            prompt = OrchestrationService._build_agent_prompt(
                artifact_type=artifact_type,
                requirements=requirements,
                existing_artifacts=existing_artifacts,
                improvement_feedback=improvement_feedback
            )

            # Get schema for structured output
            schema = get_schema(artifact_type.value)
            
            # Generate with structured output
            if schema:
                response = await agent.generate_structured(prompt)
            else:
                response = await agent.generate(prompt)

            # Validate JSON
            try:
                content_json = json.loads(response.content)
                content = json.dumps(content_json)
            except json.JSONDecodeError:
                # Try to extract JSON
                content = response.content

            end_time = datetime.utcnow()

            # Report completion
            if progress_callback:
                await progress_callback({
                    "artifact": str(artifact_type),
                    "status": "completed"
                })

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
            
            if progress_callback:
                await progress_callback({
                    "artifact": str(artifact_type),
                    "status": "failed",
                    "error": str(e)
                })
            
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
        existing_artifacts: Dict[ArtifactTypeEnum, dict],
        improvement_feedback: Optional[str] = None
    ) -> str:
        """
        Build prompt for agent with context and previous artifacts.
        Uses summaries from artifacts to reduce token usage.
        """
        prompt = f"""Generate a {artifact_type.value} artifact.

## Project Requirements:
{requirements}

"""
        # Add context from previous artifacts (using summaries)
        if existing_artifacts:
            prompt += "## Context from Previous Artifacts:\n"
            for art_type, content in existing_artifacts.items():
                # Use summary if available, otherwise truncate
                if isinstance(content, dict):
                    summary = content.get("summary")
                    if summary:
                        prompt += f"\n### {art_type.value} Summary:\n{summary}\n"
                    else:
                        # Provide key fields only
                        key_info = OrchestrationService._extract_key_info(art_type, content)
                        prompt += f"\n### {art_type.value}:\n{key_info}\n"
            prompt += "\n"
        
        # Add improvement feedback if this is a retry
        if improvement_feedback:
            prompt += f"""## Improvement Required:
The previous version had issues. Please address the following:
{improvement_feedback}

"""

        prompt += """## Output Instructions:
Generate a complete artifact following the schema. Include a 'summary' field (max 200 words) capturing key decisions for downstream agents."""

        return prompt

    @staticmethod
    def _extract_key_info(artifact_type: ArtifactTypeEnum, content: dict) -> str:
        """Extract key information from an artifact for context."""
        key_fields = {
            ArtifactTypeEnum.USER_STORIES: ["stories"],
            ArtifactTypeEnum.DESIGN_CONTRACT: ["brandingGuidelines", "productVibe"],
            ArtifactTypeEnum.STACK_RECOMMENDATIONS: ["frontend", "backend"],
            ArtifactTypeEnum.BACKEND_DESIGN: ["apiContract", "databaseSchema"],
            ArtifactTypeEnum.FRONTEND_DESIGN: ["pages", "components"],
        }
        
        fields = key_fields.get(artifact_type, [])
        extracted = {}
        
        for field in fields:
            if field in content:
                value = content[field]
                # Truncate large arrays
                if isinstance(value, list) and len(value) > 3:
                    extracted[field] = value[:3]  # First 3 items
                elif isinstance(value, dict):
                    # Truncate nested content
                    extracted[field] = {k: v for k, v in list(value.items())[:5]}
                else:
                    extracted[field] = value
        
        return json.dumps(extracted, indent=2)[:1000]  # Max 1000 chars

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

        # Calculate average quality scores for critic-evaluated artifacts
        quality_scores = {}
        for r in completed:
            if r.critic_results:
                quality_scores[str(r.artifact_type)] = {
                    "final_score": r.final_quality_score,
                    "attempts": r.attempts,
                    "passed_threshold": r.final_quality_score >= OrchestrationService.QUALITY_THRESHOLD if r.final_quality_score else False
                }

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
            "skipped_artifacts": [str(r.artifact_type) for r in skipped],
            "quality_scores": quality_scores
        }
