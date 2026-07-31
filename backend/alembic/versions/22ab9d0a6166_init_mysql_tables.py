"""Init MySQL tables

Revision ID: 22ab9d0a6166
Revises: 
Create Date: 2026-08-01 01:01:34.146073

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '22ab9d0a6166'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── 1. Independent tables ─────────────────────────────────────────────
    op.create_table('customers',
        sa.Column('id', sa.String(36), nullable=False),
        sa.Column('tally_party_name', sa.String(255), nullable=True),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('phone', sa.String(50), nullable=True),
        sa.Column('whatsapp_number', sa.String(50), nullable=True),
        sa.Column('email', sa.String(255), nullable=True),
        sa.Column('age', sa.Integer(), nullable=True),
        sa.Column('gender', sa.String(20), nullable=True),
        sa.Column('chronic_conditions', sa.String(500), nullable=True),
        sa.Column('customer_type', sa.Enum('regular', 'chronic', 'one_time', name='customertype'), nullable=False),
        sa.Column('whatsapp_opted_in', sa.Boolean(), nullable=False),
        sa.Column('sms_opted_in', sa.Boolean(), nullable=False),
        sa.Column('last_purchase_date', sa.Date(), nullable=True),
        sa.Column('total_purchases', sa.Integer(), nullable=False),
        sa.Column('predicted_refill_date', sa.Date(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_customers_phone', 'customers', ['phone'], unique=False)
    op.create_index('ix_customers_tally_party_name', 'customers', ['tally_party_name'], unique=False)

    op.create_table('users',
        sa.Column('id', sa.String(36), nullable=False),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('email', sa.String(255), nullable=False),
        sa.Column('hashed_password', sa.String(255), nullable=False),
        sa.Column('role', sa.String(50), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_users_email', 'users', ['email'], unique=True)

    op.create_table('tally_sync_logs',
        sa.Column('id', sa.String(36), nullable=False),
        sa.Column('sync_type', sa.String(50), nullable=False),
        sa.Column('status', sa.Enum('success', 'partial', 'failed', name='syncstatus'), nullable=False),
        sa.Column('records_synced', sa.Integer(), nullable=False),
        sa.Column('records_failed', sa.Integer(), nullable=False),
        sa.Column('error_detail', sa.String(1000), nullable=True),
        sa.Column('started_at', sa.DateTime(), nullable=False),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.Column('triggered_by', sa.String(50), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )

    # ── 2. Products (standalone) ──────────────────────────────────────────
    op.create_table('products',
        sa.Column('id', sa.String(36), nullable=False),
        sa.Column('tally_id', sa.String(255), nullable=True),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('generic_name', sa.String(255), nullable=True),
        sa.Column('salt_composition', sa.String(500), nullable=True),
        sa.Column('manufacturer', sa.String(255), nullable=True),
        sa.Column('category', sa.String(100), nullable=True),
        sa.Column('schedule', sa.Enum('NONE', 'H', 'H1', 'X', 'G', name='drugschedule'), nullable=False),
        sa.Column('is_otc', sa.Boolean(), nullable=False),
        sa.Column('requires_prescription', sa.Boolean(), nullable=False),
        sa.Column('hsn_code', sa.String(50), nullable=True),
        sa.Column('unit', sa.String(50), nullable=False),
        sa.Column('reorder_level', sa.Integer(), nullable=False),
        sa.Column('current_stock', sa.Float(), nullable=False),
        sa.Column('mrp', sa.Float(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('tally_id')
    )
    op.create_index('ix_products_name', 'products', ['name'], unique=False)
    op.create_index('ix_products_tally_id', 'products', ['tally_id'], unique=True)

    # ── 3. Batches → products ─────────────────────────────────────────────
    op.create_table('batches',
        sa.Column('id', sa.String(36), nullable=False),
        sa.Column('product_id', sa.String(36), nullable=False),
        sa.Column('batch_no', sa.String(255), nullable=False),
        sa.Column('supplier', sa.String(255), nullable=True),
        sa.Column('purchase_voucher_no', sa.String(255), nullable=True),
        sa.Column('mfg_date', sa.Date(), nullable=True),
        sa.Column('expiry_date', sa.Date(), nullable=False),
        sa.Column('quantity_received', sa.Float(), nullable=False),
        sa.Column('quantity_remaining', sa.Float(), nullable=False),
        sa.Column('purchase_rate', sa.Float(), nullable=True),
        sa.Column('mrp', sa.Float(), nullable=True),
        sa.Column('is_recalled', sa.Integer(), nullable=False),
        sa.Column('recall_reason', sa.String(500), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['product_id'], ['products.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_batches_batch_no', 'batches', ['batch_no'], unique=False)
    op.create_index('ix_batches_expiry_date', 'batches', ['expiry_date'], unique=False)
    op.create_index('ix_batches_product_id', 'batches', ['product_id'], unique=False)

    # ── 4. Prescriptions → products, users  (sale_id has NO FK to break cycle)
    op.create_table('prescriptions',
        sa.Column('id', sa.String(36), nullable=False),
        sa.Column('sale_voucher_no', sa.String(255), nullable=True),
        sa.Column('sale_id', sa.String(36), nullable=True),
        sa.Column('patient_name', sa.String(255), nullable=False),
        sa.Column('patient_age', sa.Integer(), nullable=True),
        sa.Column('patient_gender', sa.String(20), nullable=True),
        sa.Column('doctor_name', sa.String(255), nullable=False),
        sa.Column('doctor_reg_no', sa.String(100), nullable=True),
        sa.Column('hospital', sa.String(255), nullable=True),
        sa.Column('product_id', sa.String(36), nullable=False),
        sa.Column('quantity', sa.Float(), nullable=False),
        sa.Column('dosage_instructions', sa.String(500), nullable=True),
        sa.Column('prescription_date', sa.Date(), nullable=False),
        sa.Column('dispensed_date', sa.DateTime(), nullable=False),
        sa.Column('verified_by', sa.String(36), nullable=True),
        sa.Column('notes', sa.String(1000), nullable=True),
        sa.Column('flagged', sa.Boolean(), nullable=False),
        sa.Column('flag_reason', sa.String(500), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['product_id'], ['products.id']),
        sa.ForeignKeyConstraint(['verified_by'], ['users.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_prescriptions_sale_voucher_no', 'prescriptions', ['sale_voucher_no'], unique=False)

    # ── 5. Sales → customers, products, batches, prescriptions ───────────
    op.create_table('sales',
        sa.Column('id', sa.String(36), nullable=False),
        sa.Column('voucher_no', sa.String(255), nullable=True),
        sa.Column('customer_id', sa.String(36), nullable=True),
        sa.Column('product_id', sa.String(36), nullable=False),
        sa.Column('batch_id', sa.String(36), nullable=True),
        sa.Column('quantity', sa.Float(), nullable=False),
        sa.Column('rate', sa.Float(), nullable=True),
        sa.Column('discount_pct', sa.Float(), nullable=False),
        sa.Column('amount', sa.Float(), nullable=True),
        sa.Column('sale_date', sa.Date(), nullable=False),
        sa.Column('synced_from_tally', sa.Boolean(), nullable=False),
        sa.Column('tally_guid', sa.String(255), nullable=True),
        sa.Column('prescription_id', sa.String(36), nullable=True),
        sa.Column('requires_prescription', sa.Boolean(), nullable=False),
        sa.Column('prescription_present', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['batch_id'], ['batches.id']),
        sa.ForeignKeyConstraint(['customer_id'], ['customers.id']),
        sa.ForeignKeyConstraint(['prescription_id'], ['prescriptions.id']),
        sa.ForeignKeyConstraint(['product_id'], ['products.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_sales_sale_date', 'sales', ['sale_date'], unique=False)
    op.create_index('ix_sales_tally_guid', 'sales', ['tally_guid'], unique=True)
    op.create_index('ix_sales_voucher_no', 'sales', ['voucher_no'], unique=False)

    # ── 6. Notifications → customers ──────────────────────────────────────
    op.create_table('notifications',
        sa.Column('id', sa.String(36), nullable=False),
        sa.Column('customer_id', sa.String(36), nullable=True),
        sa.Column('notification_type', sa.Enum('refill_reminder', 'expiry_alert', 'restock_alert', 'recall_alert', 'custom', name='notificationtype'), nullable=False),
        sa.Column('channel', sa.Enum('whatsapp', 'sms', 'both', name='notificationchannel'), nullable=False),
        sa.Column('status', sa.Enum('pending', 'sent', 'failed', 'skipped', name='notificationstatus'), nullable=False),
        sa.Column('recipient_phone', sa.String(50), nullable=True),
        sa.Column('message', sa.String(1000), nullable=False),
        sa.Column('twilio_sid', sa.String(100), nullable=True),
        sa.Column('error_detail', sa.String(500), nullable=True),
        sa.Column('scheduled_for', sa.DateTime(), nullable=True),
        sa.Column('sent_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['customer_id'], ['customers.id']),
        sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    op.drop_table('notifications')
    op.drop_index('ix_sales_voucher_no', table_name='sales')
    op.drop_index('ix_sales_tally_guid', table_name='sales')
    op.drop_index('ix_sales_sale_date', table_name='sales')
    op.drop_table('sales')
    op.drop_index('ix_prescriptions_sale_voucher_no', table_name='prescriptions')
    op.drop_table('prescriptions')
    op.drop_index('ix_batches_product_id', table_name='batches')
    op.drop_index('ix_batches_expiry_date', table_name='batches')
    op.drop_index('ix_batches_batch_no', table_name='batches')
    op.drop_table('batches')
    op.drop_index('ix_products_tally_id', table_name='products')
    op.drop_index('ix_products_name', table_name='products')
    op.drop_table('products')
    op.drop_table('tally_sync_logs')
    op.drop_index('ix_users_email', table_name='users')
    op.drop_table('users')
    op.drop_index('ix_customers_tally_party_name', table_name='customers')
    op.drop_index('ix_customers_phone', table_name='customers')
    op.drop_table('customers')
