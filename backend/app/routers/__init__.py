from app.routers.auth import router as auth
from app.routers.products import router as products
from app.routers.prescriptions import router as prescriptions
from app.routers.batches import router as batches
from app.routers.customers import router as customers
from app.routers.restock import router as restock
from app.routers.reports import router as reports
from app.routers.notifications import router as notifications
from app.routers.tally import router as tally

__all__ = [
    "auth", "products", "prescriptions", "batches",
    "customers", "restock", "reports", "notifications", "tally",
]
