"""
Twilio notification service for WhatsApp and SMS.
"""
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import get_settings
from app.models import Notification, NotificationType, NotificationChannel, NotificationStatus
import logging
import uuid

logger = logging.getLogger(__name__)
settings = get_settings()


def _get_twilio_client():
    try:
        from twilio.rest import Client
        return Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
    except Exception as e:
        logger.error(f"Twilio client init failed: {e}")
        return None


def _gen_id() -> str:
    return str(uuid.uuid4())


async def send_whatsapp(db: AsyncSession, customer_id: str, phone: str, message: str,
                        notification_type: NotificationType = NotificationType.CUSTOM) -> bool:
    notif = Notification(
        id=_gen_id(),
        customer_id=customer_id,
        notification_type=notification_type,
        channel=NotificationChannel.WHATSAPP,
        status=NotificationStatus.PENDING,
        recipient_phone=phone,
        message=message,
    )
    db.add(notif)
    await db.commit()
    await db.refresh(notif)

    if settings.TWILIO_ACCOUNT_SID == "ACxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx" or not settings.TWILIO_ACCOUNT_SID:
        notif.status = NotificationStatus.SKIPPED
        notif.error_detail = "Twilio not configured"
        await db.commit()
        return False

    client = _get_twilio_client()
    if not client:
        notif.status = NotificationStatus.FAILED
        notif.error_detail = "Twilio client unavailable"
        await db.commit()
        return False

    try:
        to_number = f"whatsapp:{phone}" if not phone.startswith("whatsapp:") else phone
        msg = client.messages.create(body=message, from_=settings.TWILIO_WHATSAPP_FROM, to=to_number)
        notif.status = NotificationStatus.SENT
        notif.sent_at = datetime.now()
        await db.commit()
        return True
    except Exception as e:
        notif.status = NotificationStatus.FAILED
        notif.error_detail = str(e)
        await db.commit()
        logger.error(f"WhatsApp send failed: {e}")
        return False


async def send_sms(db: AsyncSession, customer_id: str, phone: str, message: str,
                   notification_type: NotificationType = NotificationType.CUSTOM) -> bool:
    notif = Notification(
        id=_gen_id(),
        customer_id=customer_id,
        notification_type=notification_type,
        channel=NotificationChannel.SMS,
        status=NotificationStatus.PENDING,
        recipient_phone=phone,
        message=message,
    )
    db.add(notif)
    await db.commit()
    await db.refresh(notif)

    client = _get_twilio_client()
    if not client:
        notif.status = NotificationStatus.FAILED
        notif.error_detail = "Twilio client unavailable"
        await db.commit()
        return False

    try:
        msg = client.messages.create(body=message, from_=settings.TWILIO_SMS_FROM, to=phone)
        notif.status = NotificationStatus.SENT
        notif.sent_at = datetime.now()
        await db.commit()
        return True
    except Exception as e:
        notif.status = NotificationStatus.FAILED
        notif.error_detail = str(e)
        await db.commit()
        logger.error(f"SMS send failed: {e}")
        return False


async def send_refill_reminder(db: AsyncSession, customer_id: str, phone: str,
                               customer_name: str, drug_name: str, days_left: int) -> bool:
    message = (
        f"🏥 Refill Reminder — {customer_name},\n\n"
        f"Your medicine *{drug_name}* is likely running out in *{days_left} day(s)*.\n"
        f"Visit us or call to place your order.\n\n"
        f"Stay healthy! 💊"
    )
    return await send_whatsapp(db, customer_id, phone, message, NotificationType.REFILL_REMINDER)
