from fastapi import APIRouter, HTTPException, status, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.config.database import get_db
from app.middleware.auth import get_current_user
from app.models import User
from app.agents import AgentFactory, AgentRole, RoleBasedAgent, MockAgent
from app.services import AgentService

router = APIRouter(prefix="/api/v1/agents", tags=["agents"])


class AgentTestRequest(BaseModel):
    """Test request for agents."""
    role: str  # designer, product, backend, frontend, etc.
    prompt: str
    use_mock: bool = True  # Default to mock for now


class AgentTestResponse(BaseModel):
    """Response from agent test."""
    role: str
    content: str
    model: str
    tokens_used: int
    cost_estimate: float


@router.post("/test", response_model=AgentTestResponse)
async def test_agent(
    request: AgentTestRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Test agent with custom prompt (for development/demo).
    """
    try:
        # Validate role
        if request.role not in [role.value for role in AgentRole]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid agent role. Must be one of: {[r.value for r in AgentRole]}"
            )
        
        # Create agent
        if request.use_mock:
            agent = RoleBasedAgent(MockAgent(), AgentRole(request.role))
        else:
            # TODO: Use actual LLM agent
            agent = RoleBasedAgent(MockAgent(), AgentRole(request.role))
        
        # Generate response
        response = await agent.generate(request.prompt)
        
        return AgentTestResponse(
            role=request.role,
            content=response.content,
            model=response.model,
            tokens_used=response.tokens_used,
            cost_estimate=response.cost_estimate
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Agent error: {str(e)}"
        )


@router.get("/providers")
async def get_available_providers(
    current_user: User = Depends(get_current_user)
):
    """Get list of available LLM providers based on env config."""
    providers = AgentFactory.get_available_providers()
    return {"providers": providers}


@router.get("/roles")
async def get_agent_roles(
    current_user: User = Depends(get_current_user)
):
    """Get list of available agent roles."""
    roles = [role.value for role in AgentRole]
    return {"roles": roles}
