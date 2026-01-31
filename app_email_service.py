"""
Email Service - Send Organization Invitations
Create new file: app/services/email_service.py
"""

from datetime import datetime
import aiosmtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import os


async def send_invitation_email(
    email: str,
    org_name: str,
    invitation_id: str,
    expires_at: datetime
):
    """Send organization invitation email"""
    
    # Email configuration (from env)
    SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
    SMTP_USER = os.getenv("SMTP_USER")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
    FROM_EMAIL = os.getenv("FROM_EMAIL", SMTP_USER)
    
    FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000")
    
    if not all([SMTP_USER, SMTP_PASSWORD]):
        print(f"Email not sent - SMTP not configured. Would send to: {email}")
        return
    
    # Build email
    subject = f"You're invited to join {org_name} on Ficara"
    
    invitation_link = f"{FRONTEND_URL}/invite/{invitation_id}"
    expires_date = expires_at.strftime("%B %d, %Y")
    
    html_content = f"""
    <html>
        <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <div style="background-color: #f5f5f5; padding: 20px; border-radius: 8px;">
                <h2 style="color: #333;">You're invited to join {org_name}</h2>
                
                <p style="color: #666; font-size: 16px;">
                    You've been invited to join <strong>{org_name}</strong> on Ficara.
                </p>
                
                <div style="background-color: white; padding: 20px; border-radius: 8px; margin: 20px 0;">
                    <a href="{invitation_link}" style="
                        display: inline-block;
                        background-color: #007bff;
                        color: white;
                        padding: 12px 24px;
                        border-radius: 6px;
                        text-decoration: none;
                        font-weight: bold;
                    ">Accept Invitation</a>
                </div>
                
                <p style="color: #999; font-size: 14px;">
                    This invitation will expire on <strong>{expires_date}</strong>.
                    <br>
                    Or copy this link: {invitation_link}
                </p>
                
                <hr style="border: none; border-top: 1px solid #ddd; margin: 20px 0;">
                
                <p style="color: #999; font-size: 12px;">
                    If you didn't expect this invitation, you can safely ignore this email.
                </p>
            </div>
        </body>
    </html>
    """
    
    text_content = f"""
    You're invited to join {org_name}
    
    Accept invitation: {invitation_link}
    
    This invitation expires on {expires_date}.
    
    If you didn't expect this invitation, you can safely ignore this email.
    """
    
    # Send email
    try:
        async with aiosmtplib.SMTP(hostname=SMTP_HOST, port=SMTP_PORT) as smtp:
            await smtp.login(SMTP_USER, SMTP_PASSWORD)
            
            message = MIMEMultipart("alternative")
            message["Subject"] = subject
            message["From"] = FROM_EMAIL
            message["To"] = email
            
            message.attach(MIMEText(text_content, "plain"))
            message.attach(MIMEText(html_content, "html"))
            
            await smtp.send_message(message)
            
        print(f"Invitation email sent to {email}")
    except Exception as e:
        print(f"Failed to send invitation email to {email}: {e}")
        raise


async def send_welcome_email(email: str, name: str):
    """Send welcome email to new user"""
    
    SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
    SMTP_USER = os.getenv("SMTP_USER")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
    FROM_EMAIL = os.getenv("FROM_EMAIL", SMTP_USER)
    
    if not all([SMTP_USER, SMTP_PASSWORD]):
        print(f"Email not sent - SMTP not configured. Would send to: {email}")
        return
    
    subject = "Welcome to Ficara"
    
    html_content = f"""
    <html>
        <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <h2>Welcome to Ficara, {name}!</h2>
            <p>Your account has been created successfully.</p>
            <p>Next steps:</p>
            <ul>
                <li>Set up your LLM API key in Settings</li>
                <li>Create your first project</li>
                <li>Start using Ficara</li>
            </ul>
        </body>
    </html>
    """
    
    try:
        async with aiosmtplib.SMTP(hostname=SMTP_HOST, port=SMTP_PORT) as smtp:
            await smtp.login(SMTP_USER, SMTP_PASSWORD)
            
            message = MIMEMultipart("alternative")
            message["Subject"] = subject
            message["From"] = FROM_EMAIL
            message["To"] = email
            
            message.attach(MIMEText(html_content, "html"))
            await smtp.send_message(message)
            
        print(f"Welcome email sent to {email}")
    except Exception as e:
        print(f"Failed to send welcome email to {email}: {e}")
