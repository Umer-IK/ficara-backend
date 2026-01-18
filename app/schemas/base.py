from pydantic import BaseModel, EmailStr
from typing import Optional, List
from uuid import UUID
from datetime import datetime
from enum import Enum


class ProjectTypeEnum(str, Enum):
    FRONTEND = "frontend"
    BACKEND = "backend"
    FULLSTACK = "fullstack"


class OrganizationMemberRoleEnum(str, Enum):
    ADMIN = "admin"
    EDITOR = "editor"
    VIEWER = "viewer"


class ArtifactTypeEnum(str, Enum):
    USER_STORIES = "user_stories"
    DESIGN_CONTRACT = "design_contract"
    FRONTEND_DESIGN = "frontend_design"
    BACKEND_DESIGN = "backend_design"
    STATE_MACHINE = "state_machine"
    STACK_RECOMMENDATIONS = "stack_recommendations"


class ArtifactStatusEnum(str, Enum):
    DRAFT = "draft"
    ACCEPTED = "accepted"
    ARCHIVED = "archived"


# User Schemas
class UserBase(BaseModel):
    email: EmailStr
    username: str
    full_name: Optional[str] = None


class UserCreate(UserBase):
    password: str


class UserResponse(UserBase):
    id: UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# Organization Schemas
class OrganizationBase(BaseModel):
    name: str
    description: Optional[str] = None
    logo_url: Optional[str] = None


class OrganizationCreate(OrganizationBase):
    pass


class OrganizationUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    logo_url: Optional[str] = None
    claude_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None
    gemini_api_key: Optional[str] = None


class OrganizationResponse(OrganizationBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# Organization Member Schemas
class OrganizationMemberCreate(BaseModel):
    user_id: UUID
    role: OrganizationMemberRoleEnum = OrganizationMemberRoleEnum.EDITOR


class OrganizationMemberResponse(BaseModel):
    id: UUID
    user_id: UUID
    organization_id: UUID
    role: OrganizationMemberRoleEnum
    created_at: datetime
    user: UserResponse

    class Config:
        from_attributes = True


# Project Schemas
class ProjectBase(BaseModel):
    name: str
    description: Optional[str] = None
    project_type: ProjectTypeEnum = ProjectTypeEnum.FULLSTACK


class ProjectCreate(ProjectBase):
    organization_id: Optional[UUID] = None


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    project_type: Optional[ProjectTypeEnum] = None
    status: Optional[str] = None


class ProjectResponse(ProjectBase):
    id: UUID
    owner_id: UUID
    organization_id: Optional[UUID] = None
    status: str
    created_at: datetime
    updated_at: datetime
    owner: Optional[UserResponse] = None

    class Config:
        from_attributes = True


# Feature Schemas
class FeatureBase(BaseModel):
    name: str
    description: Optional[str] = None


class FeatureCreate(FeatureBase):
    pass


class FeatureUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None


class FeatureResponse(FeatureBase):
    id: UUID
    project_id: UUID
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# Artifact Schemas
class ArtifactBase(BaseModel):
    type: ArtifactTypeEnum
    content: dict
    summary: Optional[str] = None


class ArtifactCreate(ArtifactBase):
    feature_id: Optional[UUID] = None


class ArtifactUpdate(BaseModel):
    content: Optional[dict] = None
    summary: Optional[str] = None
    status: Optional[ArtifactStatusEnum] = None


class ArtifactResponse(ArtifactBase):
    id: UUID
    project_id: UUID
    feature_id: Optional[UUID] = None
    status: ArtifactStatusEnum
    version: int
    created_by: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ArtifactVersionResponse(BaseModel):
    id: UUID
    artifact_id: UUID
    version: int
    content: dict
    summary: Optional[str] = None
    created_by: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# Auth Schemas
class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class SignupRequest(UserCreate):
    pass
