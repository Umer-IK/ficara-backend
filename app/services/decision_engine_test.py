"""
Test utilities for decision engine.
Run tests: python -m pytest app/services/decision_engine_test.py -v
"""

from app.models import ProjectType
from app.services import DecisionEngine, ArtifactNecessity
from app.schemas import ArtifactTypeEnum


def test_frontend_project():
    """Test frontend project artifact decisions."""
    decisions = DecisionEngine.decide_artifacts(
        project_type=ProjectType.FRONTEND,
        requirements="Modern dashboard for analytics"
    )
    
    assert decisions[ArtifactTypeEnum.DESIGN_CONTRACT] == ArtifactNecessity.REQUIRED
    assert decisions[ArtifactTypeEnum.FRONTEND_DESIGN] == ArtifactNecessity.REQUIRED
    assert decisions[ArtifactTypeEnum.BACKEND_DESIGN] == ArtifactNecessity.NOT_NEEDED
    print("✓ Frontend project test passed")


def test_backend_project():
    """Test backend project artifact decisions."""
    decisions = DecisionEngine.decide_artifacts(
        project_type=ProjectType.BACKEND,
        requirements="RESTful API for e-commerce"
    )
    
    assert decisions[ArtifactTypeEnum.BACKEND_DESIGN] == ArtifactNecessity.REQUIRED
    assert decisions[ArtifactTypeEnum.USER_STORIES] == ArtifactNecessity.RECOMMENDED
    assert decisions[ArtifactTypeEnum.DESIGN_CONTRACT] == ArtifactNecessity.NOT_NEEDED
    print("✓ Backend project test passed")


def test_fullstack_project():
    """Test fullstack project artifact decisions."""
    decisions = DecisionEngine.decide_artifacts(
        project_type=ProjectType.FULLSTACK,
        requirements="Full SaaS platform"
    )
    
    assert decisions[ArtifactTypeEnum.DESIGN_CONTRACT] == ArtifactNecessity.REQUIRED
    assert decisions[ArtifactTypeEnum.FRONTEND_DESIGN] == ArtifactNecessity.REQUIRED
    assert decisions[ArtifactTypeEnum.BACKEND_DESIGN] == ArtifactNecessity.REQUIRED
    assert decisions[ArtifactTypeEnum.USER_STORIES] == ArtifactNecessity.REQUIRED
    print("✓ Fullstack project test passed")


def test_state_machine_keyword_detection():
    """Test state machine detection from keywords."""
    requirements = "Build a payment processing workflow with state transitions"
    decisions = DecisionEngine.decide_artifacts(
        project_type=ProjectType.BACKEND,
        requirements=requirements
    )
    
    assert decisions[ArtifactTypeEnum.STATE_MACHINE] == ArtifactNecessity.REQUIRED
    print("✓ State machine detection test passed")


def test_realtime_keyword_detection():
    """Test real-time feature detection."""
    requirements = "Real-time chat with websocket support"
    decisions = DecisionEngine.decide_artifacts(
        project_type=ProjectType.FULLSTACK,
        requirements=requirements
    )
    
    # Should include real-time architecture recommendation
    assert any("realtime" in str(key).lower() or "realtime_architecture" == str(key) 
               for key in decisions.keys())
    print("✓ Real-time detection test passed")


def test_search_keyword_detection():
    """Test search feature detection."""
    requirements = "Advanced full-text search with elasticsearch integration"
    decisions = DecisionEngine.decide_artifacts(
        project_type=ProjectType.BACKEND,
        requirements=requirements
    )
    
    # Should include search architecture recommendation
    assert any("search" in str(key).lower() 
               for key in decisions.keys())
    print("✓ Search detection test passed")


def test_generation_order():
    """Test artifact generation order."""
    decisions = DecisionEngine.decide_artifacts(
        project_type=ProjectType.FULLSTACK,
        requirements="Build a complete platform"
    )
    
    order = DecisionEngine.get_artifact_generation_order(decisions)
    
    # User stories should come before design
    stories_idx = next(i for i, a in enumerate(order) if a == ArtifactTypeEnum.USER_STORIES)
    design_idx = next(i for i, a in enumerate(order) if a == ArtifactTypeEnum.DESIGN_CONTRACT)
    assert stories_idx < design_idx
    
    # Frontend design should come after design contract
    frontend_idx = next(i for i, a in enumerate(order) if a == ArtifactTypeEnum.FRONTEND_DESIGN)
    assert design_idx < frontend_idx
    
    print("✓ Generation order test passed")


def test_artifact_dependencies():
    """Test artifact dependencies."""
    deps = DecisionEngine.get_artifact_dependencies(ArtifactTypeEnum.FRONTEND_DESIGN)
    assert ArtifactTypeEnum.DESIGN_CONTRACT in deps
    
    deps = DecisionEngine.get_artifact_dependencies(ArtifactTypeEnum.STACK_RECOMMENDATIONS)
    assert ArtifactTypeEnum.FRONTEND_DESIGN in deps
    assert ArtifactTypeEnum.BACKEND_DESIGN in deps
    
    deps = DecisionEngine.get_artifact_dependencies(ArtifactTypeEnum.USER_STORIES)
    assert len(deps) == 0
    
    print("✓ Dependencies test passed")


def test_regenerate_artifacts():
    """Test determining which artifacts to regenerate."""
    old_artifacts = {
        ArtifactTypeEnum.USER_STORIES: {},
        ArtifactTypeEnum.DESIGN_CONTRACT: {},
        ArtifactTypeEnum.FRONTEND_DESIGN: {},
    }
    
    # If description changed, most artifacts need regeneration
    regenerate = DecisionEngine.should_regenerate_artifacts(
        old_artifacts,
        "Updated requirements",
        {"description"}
    )
    
    assert regenerate[ArtifactTypeEnum.USER_STORIES] == True
    assert regenerate[ArtifactTypeEnum.FRONTEND_DESIGN] == True
    
    print("✓ Regeneration test passed")


def test_validate_artifacts():
    """Test artifact validation."""
    # Complete artifacts
    artifacts = {
        ArtifactTypeEnum.DESIGN_CONTRACT: {"brandingGuidelines": {}},
        ArtifactTypeEnum.FRONTEND_DESIGN: {"pages": []},
        ArtifactTypeEnum.BACKEND_DESIGN: {"apiContract": {}},
        ArtifactTypeEnum.USER_STORIES: {"stories": []},
    }
    
    is_valid, issues = DecisionEngine.validate_artifacts(
        artifacts,
        ProjectType.FULLSTACK
    )
    assert is_valid == True
    assert len(issues) == 0
    
    # Missing required artifact
    incomplete = {
        ArtifactTypeEnum.DESIGN_CONTRACT: {"brandingGuidelines": {}},
    }
    
    is_valid, issues = DecisionEngine.validate_artifacts(
        incomplete,
        ProjectType.FULLSTACK
    )
    assert is_valid == False
    assert len(issues) > 0
    
    print("✓ Validation test passed")


if __name__ == "__main__":
    test_frontend_project()
    test_backend_project()
    test_fullstack_project()
    test_state_machine_keyword_detection()
    test_realtime_keyword_detection()
    test_search_keyword_detection()
    test_generation_order()
    test_artifact_dependencies()
    test_regenerate_artifacts()
    test_validate_artifacts()
    
    print("\n✅ All decision engine tests passed!")
