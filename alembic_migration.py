"""
Database Migration Script for New Models
Run: alembic upgrade head
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# Upgrade
def upgrade():
    """Create new tables for LLM config, token tracking, and invitations"""
    
    # UserLLMConfig
    op.create_table(
        'user_llm_configs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False, unique=True),
        sa.Column('provider', sa.String(50), nullable=False),
        sa.Column('model_id', sa.String(100), nullable=False),
        sa.Column('api_key_encrypted', sa.String(500), nullable=False),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
    )
    op.create_index('idx_user_llm_active', 'user_llm_configs', ['user_id', 'is_active'])
    
    # OrganizationLLMConfig
    op.create_table(
        'organization_llm_configs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('organization_id', postgresql.UUID(as_uuid=True), nullable=False, unique=True),
        sa.Column('provider', sa.String(50), nullable=False),
        sa.Column('model_id', sa.String(100), nullable=False),
        sa.Column('api_key_encrypted', sa.String(500), nullable=False),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('set_by_user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['organization_id'], ['organizations.id']),
        sa.ForeignKeyConstraint(['set_by_user_id'], ['users.id']),
    )
    op.create_index('idx_org_llm_active', 'organization_llm_configs', ['organization_id', 'is_active'])
    
    # TokenUsageLog
    op.create_table(
        'token_usage_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('scope', sa.String(20), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True)),
        sa.Column('organization_id', postgresql.UUID(as_uuid=True)),
        sa.Column('project_id', postgresql.UUID(as_uuid=True)),
        sa.Column('provider', sa.String(50), nullable=False),
        sa.Column('model_id', sa.String(100), nullable=False),
        sa.Column('input_tokens', sa.Integer(), default=0),
        sa.Column('output_tokens', sa.Integer(), default=0),
        sa.Column('total_tokens', sa.Integer(), default=0),
        sa.Column('cost_usd', sa.Float(), default=0.0),
        sa.Column('api_request_id', sa.String(255)),
        sa.Column('status', sa.String(20), default='success'),
        sa.Column('error_message', sa.String(500)),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.ForeignKeyConstraint(['organization_id'], ['organizations.id']),
        sa.ForeignKeyConstraint(['project_id'], ['projects.id']),
    )
    op.create_index('idx_user_created', 'token_usage_logs', ['user_id', 'created_at'])
    op.create_index('idx_org_created', 'token_usage_logs', ['organization_id', 'created_at'])
    op.create_index('idx_project_created', 'token_usage_logs', ['project_id', 'created_at'])
    op.create_index('idx_scope_created', 'token_usage_logs', ['scope', 'created_at'])
    op.create_index('idx_provider_created', 'token_usage_logs', ['provider', 'created_at'])
    op.create_index('idx_created_at', 'token_usage_logs', ['created_at'])
    
    # TokenUsageAggregate
    op.create_table(
        'token_usage_aggregates',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('scope', sa.String(20), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True)),
        sa.Column('organization_id', postgresql.UUID(as_uuid=True)),
        sa.Column('period', sa.String(20), nullable=False),
        sa.Column('period_start', sa.DateTime(), nullable=False),
        sa.Column('period_end', sa.DateTime(), nullable=False),
        sa.Column('total_input_tokens', sa.Integer(), default=0),
        sa.Column('total_output_tokens', sa.Integer(), default=0),
        sa.Column('total_tokens', sa.Integer(), default=0),
        sa.Column('total_cost_usd', sa.Float(), default=0.0),
        sa.Column('provider_breakdown', postgresql.JSON()),
        sa.Column('api_call_count', sa.Integer(), default=0),
        sa.Column('success_count', sa.Integer(), default=0),
        sa.Column('error_count', sa.Integer(), default=0),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.ForeignKeyConstraint(['organization_id'], ['organizations.id']),
    )
    op.create_index('idx_agg_user_period', 'token_usage_aggregates', ['user_id', 'period', 'period_start'])
    op.create_index('idx_agg_org_period', 'token_usage_aggregates', ['organization_id', 'period', 'period_start'])
    op.create_index('idx_agg_period_start', 'token_usage_aggregates', ['period_start'])
    
    # OrganizationInvitation
    op.create_table(
        'organization_invitations',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('organization_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('invited_email', sa.String(255), nullable=False),
        sa.Column('invited_by_user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('status', sa.String(20), default='pending'),
        sa.Column('expires_at', sa.DateTime(), nullable=False),
        sa.Column('accepted_by_user_id', postgresql.UUID(as_uuid=True)),
        sa.Column('accepted_at', sa.DateTime()),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['organization_id'], ['organizations.id']),
        sa.ForeignKeyConstraint(['invited_by_user_id'], ['users.id']),
        sa.ForeignKeyConstraint(['accepted_by_user_id'], ['users.id']),
        sa.UniqueConstraint('organization_id', 'invited_email', 'status', name='uq_org_email_pending'),
    )
    op.create_index('idx_org_invitations', 'organization_invitations', ['organization_id', 'status'])
    op.create_index('idx_email_status', 'organization_invitations', ['invited_email', 'status'])
    op.create_index('idx_expires_at', 'organization_invitations', ['expires_at'])
    
    # BackgroundJob
    op.create_table(
        'background_jobs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('job_type', sa.String(100), nullable=False),
        sa.Column('status', sa.String(20), default='pending'),
        sa.Column('priority', sa.Integer(), default=5),
        sa.Column('params', postgresql.JSON()),
        sa.Column('started_at', sa.DateTime()),
        sa.Column('completed_at', sa.DateTime()),
        sa.Column('failed_at', sa.DateTime()),
        sa.Column('result', sa.Text()),
        sa.Column('error_message', sa.Text()),
        sa.Column('retry_count', sa.Integer(), default=0),
        sa.Column('max_retries', sa.Integer(), default=3),
        sa.Column('scheduled_for', sa.DateTime(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
    )
    op.create_index('idx_jobs_status_scheduled', 'background_jobs', ['status', 'scheduled_for'])
    op.create_index('idx_jobs_type', 'background_jobs', ['job_type'])
    op.create_index('idx_jobs_created', 'background_jobs', ['created_at'])


# Downgrade
def downgrade():
    """Drop all new tables"""
    op.drop_table('background_jobs')
    op.drop_table('organization_invitations')
    op.drop_table('token_usage_aggregates')
    op.drop_table('token_usage_logs')
    op.drop_table('organization_llm_configs')
    op.drop_table('user_llm_configs')
