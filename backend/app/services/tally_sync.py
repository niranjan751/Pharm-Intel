"""
Tally XML API sync service.
Pulls Sales Vouchers, Stock Items, and Party Ledger from Tally via HTTP XML.
"""
import httpx
import xml.etree.ElementTree as ET
from datetime import datetime, date
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import get_settings
from app.models import Product, Sale, TallySyncLog, SyncStatus, DrugSchedule
import logging
import uuid

logger = logging.getLogger(__name__)
settings = get_settings()

SALES_XML = """<ENVELOPE>
  <HEADER>
    <TALLYREQUEST>Export Data</TALLYREQUEST>
  </HEADER>
  <BODY>
    <EXPORTDATA>
      <REQUESTDESC>
        <REPORTNAME>Voucher Register</REPORTNAME>
        <STATICVARIABLES>
          <VOUCHERTYPENAME>Sales</VOUCHERTYPENAME>
          <SVFROMDATE>{from_date}</SVFROMDATE>
          <SVTODATE>{to_date}</SVTODATE>
        </STATICVARIABLES>
      </REQUESTDESC>
    </EXPORTDATA>
  </BODY>
</ENVELOPE>"""

STOCK_XML = """<ENVELOPE>
  <HEADER>
    <TALLYREQUEST>Export Data</TALLYREQUEST>
  </HEADER>
  <BODY>
    <EXPORTDATA>
      <REQUESTDESC>
        <REPORTNAME>Stock Summary</REPORTNAME>
      </REQUESTDESC>
    </EXPORTDATA>
  </BODY>
</ENVELOPE>"""


def _tally_date(d: date) -> str:
    return d.strftime("%Y%m%d")


def _gen_id() -> str:
    return str(uuid.uuid4())


async def sync_stock_from_tally(db: AsyncSession) -> dict:
    """Pull stock items from Tally and upsert into products collection."""
    started = datetime.now()
    log = TallySyncLog(
        id=_gen_id(),
        sync_type="stock", 
        status=SyncStatus.FAILED, 
        started_at=started, 
        triggered_by="scheduler",
        records_synced=0,
        records_failed=0
    )
    db.add(log)
    await db.commit()
    await db.refresh(log)

    synced = 0
    failed = 0
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(settings.TALLY_HOST, content=STOCK_XML,
                                         headers={"Content-Type": "application/xml"})
        root = ET.fromstring(response.text)
        for item in root.iter("STOCKITEM"):
            name_el = item.find("NAME")
            closing_el = item.find("CLOSINGBALANCE")
            if name_el is None:
                continue
            name = name_el.text.strip() if name_el.text else ""
            closing = float(closing_el.text.strip()) if closing_el is not None and closing_el.text else 0.0
            try:
                stmt = select(Product).where(Product.name == name)
                result = await db.execute(stmt)
                prod = result.scalars().first()
                
                if prod:
                    prod.current_stock = closing
                else:
                    prod = Product(
                        id=_gen_id(),
                        name=name, 
                        current_stock=closing, 
                        schedule=DrugSchedule.NONE,
                        unit="NOS",
                        reorder_level=10,
                        is_active=True,
                        is_otc=True,
                        requires_prescription=False
                    )
                    db.add(prod)
                await db.commit()
                synced += 1
            except Exception as e:
                logger.warning(f"Stock sync error for {name}: {e}")
                failed += 1
                await db.rollback()

        log.status = SyncStatus.SUCCESS if failed == 0 else SyncStatus.PARTIAL
        log.records_synced = synced
        log.records_failed = failed
        log.completed_at = datetime.now()
        await db.commit()
        return {"synced": synced, "failed": failed}
    except Exception as e:
        log.status = SyncStatus.FAILED
        log.error_detail = str(e)
        log.completed_at = datetime.now()
        await db.commit()
        logger.error(f"Tally stock sync failed: {e}")
        return {"synced": 0, "failed": 0, "error": str(e)}


async def sync_sales_from_tally(db: AsyncSession, from_date: date = None, to_date: date = None) -> dict:
    """Pull sales vouchers from Tally and upsert into sales collection."""
    if not from_date:
        from_date = date.today()
    if not to_date:
        to_date = date.today()

    started = datetime.now()
    log = TallySyncLog(
        id=_gen_id(),
        sync_type="sales", 
        status=SyncStatus.FAILED, 
        started_at=started, 
        triggered_by="scheduler",
        records_synced=0,
        records_failed=0
    )
    db.add(log)
    await db.commit()
    await db.refresh(log)

    synced = 0
    failed = 0
    try:
        xml_body = SALES_XML.format(from_date=_tally_date(from_date), to_date=_tally_date(to_date))
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.post(settings.TALLY_HOST, content=xml_body,
                                         headers={"Content-Type": "application/xml"})
        root = ET.fromstring(response.text)
        for voucher in root.iter("VOUCHER"):
            guid_el = voucher.find("GUID")
            voucher_no_el = voucher.find("VOUCHERNUMBER")
            date_el = voucher.find("DATE")
            if guid_el is None or date_el is None:
                continue
            guid = guid_el.text.strip() if guid_el.text else ""
            
            stmt = select(Sale).where(Sale.tally_guid == guid)
            result = await db.execute(stmt)
            if result.scalars().first():
                continue

            voucher_date_str = date_el.text.strip() if date_el.text else ""
            try:
                voucher_date = datetime.strptime(voucher_date_str, "%Y%m%d").date()
            except ValueError:
                continue

            for entry in voucher.iter("ALLINVENTORYENTRIES.LIST"):
                item_el = entry.find("STOCKITEMNAME")
                qty_el = entry.find("ACTUALQTY")
                rate_el = entry.find("RATE")
                amt_el = entry.find("AMOUNT")
                if item_el is None:
                    continue
                item_name = item_el.text.strip() if item_el.text else ""
                
                stmt_p = select(Product).where(Product.name == item_name)
                result_p = await db.execute(stmt_p)
                prod = result_p.scalars().first()
                
                if not prod:
                    prod = Product(
                        id=_gen_id(),
                        name=item_name, 
                        schedule=DrugSchedule.NONE,
                        unit="NOS",
                        reorder_level=10,
                        current_stock=0.0,
                        is_active=True,
                        is_otc=True,
                        requires_prescription=False
                    )
                    db.add(prod)
                    await db.commit()
                    await db.refresh(prod)
                    
                try:
                    qty = float(qty_el.text.split()[0]) if qty_el is not None and qty_el.text else 0.0
                    rate = float(rate_el.text.split()[0]) if rate_el is not None and rate_el.text else 0.0
                    amount = float(amt_el.text) if amt_el is not None and amt_el.text else 0.0
                except (ValueError, IndexError):
                    qty = rate = amount = 0.0

                sale = Sale(
                    id=_gen_id(),
                    tally_guid=guid,
                    voucher_no=voucher_no_el.text.strip() if voucher_no_el is not None and voucher_no_el.text else "",
                    product_id=prod.id,
                    quantity=qty,
                    rate=rate,
                    amount=amount,
                    sale_date=voucher_date,
                    synced_from_tally=True,
                    requires_prescription=prod.requires_prescription,
                    prescription_present=False,
                    discount_pct=0.0
                )
                db.add(sale)
                await db.commit()
                synced += 1

        log.status = SyncStatus.SUCCESS if failed == 0 else SyncStatus.PARTIAL
        log.records_synced = synced
        log.records_failed = failed
        log.completed_at = datetime.now()
        await db.commit()
        return {"synced": synced, "failed": failed}
    except Exception as e:
        log.status = SyncStatus.FAILED
        log.error_detail = str(e)
        log.completed_at = datetime.now()
        await db.commit()
        logger.error(f"Tally sales sync failed: {e}")
        return {"synced": 0, "failed": 0, "error": str(e)}
