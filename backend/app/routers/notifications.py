from fastapi import APIRouter, Depends, Query, HTTPException
from pydantic import BaseModel
from typing import Optional
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Customer, Notification, NotificationStatus
from app.services.notification_service import send_whatsapp, send_sms, send_refill_reminder
from app.services.refill_predictor import get_customers_due_for_refill
from app.models.notification import NotificationType
from app.routers.auth import get_current_user
from app.database import get_db

router = APIRouter(prefix="/notifications", tags=["notifications"])

class SendMessagePayload(BaseModel):
    customer_id: str
    message: str
    channel: str = "whatsapp"  # whatsapp | sms

@router.get("")
async def list_notifications(
    status: Optional[NotificationStatus] = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=200),
    _=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Notification)
    if status:
        stmt = stmt.where(Notification.status == status)
        
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = await db.scalar(count_stmt) or 0
    
    stmt = stmt.order_by(Notification.created_at.desc()).offset((page - 1) * size).limit(size)
    result = await db.execute(stmt)
    items = result.scalars().all()
    
    return {
        "total": total,
        "items": [
            {
                "id": str(n.id), "customer_id": str(n.customer_id) if n.customer_id else None, 
                "type": n.notification_type.value if n.notification_type else None,
                "channel": n.channel.value if n.channel else None, "status": n.status.value if n.status else None,
                "recipient_phone": n.recipient_phone, "message": n.message,
                "sent_at": n.sent_at.isoformat() if n.sent_at else None,
                "error_detail": n.error_detail,
                "created_at": n.created_at.isoformat() if n.created_at else None,
            }
            for n in items
        ],
    }

@router.post("/send")
async def send_message(payload: SendMessagePayload, _=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    stmt = select(Customer).where(Customer.id == payload.customer_id)
    result = await db.execute(stmt)
    customer = result.scalars().first()
    
    if not customer:
        raise HTTPException(404, "Customer not found")
        
    phone = customer.whatsapp_number or customer.phone
    if not phone:
        raise HTTPException(400, "Customer has no phone number")
        
    if payload.channel == "sms":
        ok = await send_sms(db, customer.id, phone, payload.message)
    else:
        ok = await send_whatsapp(db, customer.id, phone, payload.message)
        
    return {"success": ok, "phone": phone}


@router.post("/send-refill-reminders")
async def send_bulk_refill_reminders(within_days: int = Query(7), _=Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """Manually trigger refill reminders for all customers due within N days."""
    due = await get_customers_due_for_refill(db, within_days)
    results = []
    for c in due:
        if not c["whatsapp_opted_in"]:
            results.append({"customer_id": str(c["customer_id"]), "status": "skipped_no_opt_in"})
            continue
        phone = c.get("whatsapp_number") or c.get("phone")
        if not phone:
            results.append({"customer_id": str(c["customer_id"]), "status": "skipped_no_phone"})
            continue
        days = c.get("days_until_refill", 0)
        ok = await send_refill_reminder(db, c["customer_id"], phone, c["name"], "your medicine", days)
        results.append({"customer_id": str(c["customer_id"]), "status": "sent" if ok else "failed"})
    return {"sent": sum(1 for r in results if r["status"] == "sent"), "total": len(due), "results": results}
