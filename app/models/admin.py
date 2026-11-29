"""SQLAlchemy ORM models for rooms, invoices and payments."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Room(Base):
    """A room used for group classes or personal training."""

    __tablename__ = "rooms"

    room_id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )
    name: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False
    )
    capacity: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "capacity > 0",
            name="ck_rooms_capacity",
        ),
        CheckConstraint(
            "length(trim(name)) > 0",
            name="ck_rooms_name",
        ),
    )


class Invoice(Base):
    """An invoice issued to a fitness club member."""

    __tablename__ = "invoices"

    invoice_id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )
    member_id: Mapped[int] = mapped_column(
        ForeignKey("members.member_id", ondelete="RESTRICT"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="unpaid",
        server_default="unpaid",
    )

    items: Mapped[list["InvoiceItem"]] = relationship(
        back_populates="invoice",
        cascade="all, delete-orphan",
    )

    payments: Mapped[list["Payment"]] = relationship(
        back_populates="invoice",
        passive_deletes="all",
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('unpaid', 'partial', 'paid')",
            name="ck_invoices_status",
        ),
    )

    @property
    def total_amount(self) -> Decimal:
        """Calculate the total from invoice line items."""
        return sum(
            (item.quantity * item.unit_price for item in self.items),
            Decimal("0.00"),
        )

    @property
    def amount_paid(self) -> Decimal:
        """Calculate the total successful payments."""
        return sum(
            (
                payment.amount
                for payment in self.payments
                if payment.status == "completed"
            ),
            Decimal("0.00"),
        )

    @property
    def balance_due(self) -> Decimal:
        """Calculate the outstanding invoice balance."""
        return self.total_amount - self.amount_paid


class InvoiceItem(Base):
    """An individual charge associated with an invoice."""

    __tablename__ = "invoice_items"

    item_id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )
    invoice_id: Mapped[int] = mapped_column(
        ForeignKey("invoices.invoice_id", ondelete="CASCADE"),
        nullable=False,
    )
    description: Mapped[str] = mapped_column(
        String(255), nullable=False
    )
    quantity: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1
    )
    unit_price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False
    )

    invoice: Mapped["Invoice"] = relationship(
        back_populates="items"
    )

    __table_args__ = (
        CheckConstraint(
            "quantity > 0",
            name="ck_invoice_items_quantity",
        ),
        CheckConstraint(
            "unit_price > 0",
            name="ck_invoice_items_price",
        ),
        CheckConstraint(
            "length(trim(description)) > 0",
            name="ck_invoice_items_description",
        ),
    )

    @property
    def subtotal(self) -> Decimal:
        """Calculate the line item subtotal."""
        return self.quantity * self.unit_price


class Payment(Base):
    """A simulated payment made toward an invoice."""

    __tablename__ = "payments"

    payment_id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )
    invoice_id: Mapped[int] = mapped_column(
        ForeignKey("invoices.invoice_id", ondelete="RESTRICT"),
        nullable=False,
    )
    amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), nullable=False
    )
    payment_method: Mapped[str] = mapped_column(
        String(20), nullable=False
    )
    payment_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="completed",
        server_default="completed",
    )

    invoice: Mapped["Invoice"] = relationship(
        back_populates="payments"
    )

    __table_args__ = (
        CheckConstraint(
            "amount > 0",
            name="ck_payments_amount",
        ),
        CheckConstraint(
            "payment_method IN ('cash', 'credit', 'debit')",
            name="ck_payments_method",
        ),
        CheckConstraint(
            "status IN ('completed', 'failed')",
            name="ck_payments_status",
        ),
    )