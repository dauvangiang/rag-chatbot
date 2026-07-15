import logging
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session

from app.models import Admin
from .email_service import EmailService

logger = logging.getLogger(__name__)

class NotificationService:
    def __init__(self):
        self.email_service = EmailService()
        
    def notify_admin(
        self,
        admin: Admin,
        notification_type: str,
        data: Dict[str, Any],
        db: Optional[Session] = None
    ) -> bool:
        """
        Send notification to admin based on type
        """
        if notification_type == "welcome":
            return self.send_welcome_notification(admin)
        elif notification_type == "password_reset":
            return self.send_password_reset_notification(admin, data.get("reset_token"))
        elif notification_type == "item_created":
            return self.send_item_created_notification(admin, data.get("item_title"))
        else:
            logger.warning(f"Unknown notification type: {notification_type}")
            return False
            
    def send_welcome_notification(self, admin: Admin) -> bool:
        """
        Send welcome notification to new admin
        """
        return self.email_service.send_welcome_email(admin.email, admin.name)
        
    def send_password_reset_notification(self, admin: Admin, reset_token: str) -> bool:
        """
        Send password reset notification
        """
        if not reset_token:
            logger.error("Reset token is required for password reset notification")
            return False
            
        return self.email_service.send_password_reset_email(
            admin.email, admin.name, reset_token
        )
        
    def send_item_created_notification(self, admin: Admin, item_title: str) -> bool:
        """
        Send notification when item is created
        """
        if not item_title:
            logger.error("Item title is required for item created notification")
            return False
            
        subject = "New Item Created"
        html_content = f"""
        <html>
            <body>
                <h1>New Item Created</h1>
                <p>Hi {admin.name},</p>
                <p>Your item "{item_title}" has been created successfully.</p>
                <p>Best regards,<br>The Team</p>
            </body>
        </html>
        """
        return self.email_service.send_email(admin.email, subject, html_content)
