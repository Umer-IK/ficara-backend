"""
Seed database with demo data for testing and demo purposes.
Run: python scripts/seed.py
"""

import sys
import os
from datetime import datetime
import uuid

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config.database import SessionLocal, engine
from app.models import (
    User, Organization, OrganizationMember, OrganizationMemberRole,
    Project, ProjectType, Feature, Artifact, ArtifactType, ArtifactStatus
)
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def seed_database():
    """Seed database with demo data."""
    db = SessionLocal()
    
    try:
        # Clear existing data
        print("Clearing existing data...")
        db.query(Artifact).delete()
        db.query(Feature).delete()
        db.query(Project).delete()
        db.query(OrganizationMember).delete()
        db.query(Organization).delete()
        db.query(User).delete()
        db.commit()
        print("✓ Cleared existing data")

        # Create demo user
        print("\nCreating demo user...")
        demo_user = User(
            id=uuid.uuid4(),
            email="demo@ficara.com",
            username="demo_user",
            password_hash=hash_password("demo_password_123"),
            full_name="Demo User",
            is_active=True,
        )
        db.add(demo_user)
        db.commit()
        print(f"✓ Created user: {demo_user.email}")

        # Create demo organization
        print("\nCreating demo organization...")
        demo_org = Organization(
            id=uuid.uuid4(),
            name="Ficara Demo Inc.",
            description="Demo organization for Ficara testing",
            logo_url=None,
        )
        db.add(demo_org)
        db.commit()
        print(f"✓ Created organization: {demo_org.name}")

        # Add user to organization as admin
        print("\nAdding user to organization...")
        org_member = OrganizationMember(
            id=uuid.uuid4(),
            user_id=demo_user.id,
            organization_id=demo_org.id,
            role=OrganizationMemberRole.ADMIN,
        )
        db.add(org_member)
        db.commit()
        print(f"✓ Added user as {org_member.role.value} to organization")

        # Create demo project (fullstack)
        print("\nCreating demo project...")
        demo_project = Project(
            id=uuid.uuid4(),
            name="Admin Dashboard",
            description="A modern admin dashboard for SaaS platforms",
            owner_id=demo_user.id,
            organization_id=demo_org.id,
            project_type=ProjectType.FULLSTACK,
            status="active",
        )
        db.add(demo_project)
        db.commit()
        print(f"✓ Created project: {demo_project.name} ({demo_project.project_type.value})")

        # Create demo design contract artifact
        print("\nCreating design contract artifact...")
        design_contract = Artifact(
            id=uuid.uuid4(),
            project_id=demo_project.id,
            feature_id=None,
            type=ArtifactType.DESIGN_CONTRACT,
            status=ArtifactStatus.ACCEPTED,
            version=1,
            content={
                "brandingGuidelines": {
                    "colorPalette": {
                        "primary": "#6366F1",
                        "secondary": "#8B5CF6",
                        "neutral": "#1F2937",
                        "background": "#F9FAFB"
                    },
                    "typography": {
                        "fontFamily": "Inter",
                        "headingScale": 1.25,
                        "baseSize": 16
                    }
                },
                "productVibe": "Professional, minimalist, modern SaaS",
            },
            summary="Modern SaaS dashboard design with dark mode, Indigo primary color, and Inter typography",
            created_by="designer_agent",
        )
        db.add(design_contract)
        db.commit()
        print(f"✓ Created {design_contract.type.value} artifact")

        # Create demo feature
        print("\nCreating demo feature...")
        auth_feature = Feature(
            id=uuid.uuid4(),
            project_id=demo_project.id,
            name="User Authentication",
            description="Email/password login and JWT-based session management",
            status="accepted",
        )
        db.add(auth_feature)
        db.commit()
        print(f"✓ Created feature: {auth_feature.name}")

        # Create user stories artifact
        print("\nCreating user stories artifact...")
        user_stories = Artifact(
            id=uuid.uuid4(),
            project_id=demo_project.id,
            feature_id=auth_feature.id,
            type=ArtifactType.USER_STORIES,
            status=ArtifactStatus.ACCEPTED,
            version=1,
            content={
                "stories": [
                    {
                        "id": "story_001",
                        "title": "User can login with email",
                        "description": "As a user, I want to authenticate with email and password",
                        "acceptanceCriteria": [
                            "Login form accepts valid email",
                            "Password must be >8 chars",
                            "Error message on invalid credentials",
                        ],
                        "priority": "high",
                    }
                ]
            },
            summary="5 user stories covering authentication flow, session management, and account recovery",
            created_by="product_agent",
        )
        db.add(user_stories)
        db.commit()
        print(f"✓ Created {user_stories.type.value} artifact")

        print("\n" + "="*50)
        print("✓ Database seeded successfully!")
        print("="*50)
        print(f"\nDemo Credentials:")
        print(f"  Email: demo@ficara.com")
        print(f"  Password: demo_password_123")
        print(f"\nDemo Project: {demo_project.name}")
        print(f"  ID: {demo_project.id}")

    except Exception as e:
        db.rollback()
        print(f"✗ Error seeding database: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
