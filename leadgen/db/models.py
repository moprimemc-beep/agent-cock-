from __future__ import annotations

import datetime as dt

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Lead(Base):
    """Ein recherchiertes Handwerksunternehmen inkl. Bewertung als Lead."""

    __tablename__ = "leads"
    __table_args__ = (
        UniqueConstraint("source", "source_id", name="uq_lead_source"),
        UniqueConstraint("dedup_key", name="uq_lead_dedup_key"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    company_name: Mapped[str] = mapped_column(String(255))
    branche_key: Mapped[str] = mapped_column(String(64))
    branche_label: Mapped[str] = mapped_column(String(128))
    city: Mapped[str] = mapped_column(String(128))
    bundesland: Mapped[str] = mapped_column(String(128))
    address: Mapped[str | None] = mapped_column(String(255), nullable=True)

    website: Mapped[str | None] = mapped_column(String(512), nullable=True)
    contact_phone: Mapped[str | None] = mapped_column(String(64), nullable=True)
    contact_email: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Herkunft der Daten (fuer Duplikaterkennung ueber mehrere Quellen hinweg)
    source: Mapped[str] = mapped_column(String(64))
    source_id: Mapped[str] = mapped_column(String(128))
    dedup_key: Mapped[str] = mapped_column(String(512))

    has_website: Mapped[bool] = mapped_column(Boolean, default=False)
    website_analysis_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    lead_score: Mapped[int] = mapped_column(Integer, default=0)
    score_reasons_json: Mapped[str] = mapped_column(Text, default="[]")

    status: Mapped[str] = mapped_column(String(32), default="neu")
    contacted: Mapped[bool] = mapped_column(Boolean, default=False)
    opted_out: Mapped[bool] = mapped_column(Boolean, default=False)

    research_date: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime, default=dt.datetime.utcnow, onupdate=dt.datetime.utcnow
    )

    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    drafts: Mapped[list["EmailDraft"]] = relationship(back_populates="lead")


class EmailDraft(Base):
    """Personalisierter E-Mail-Entwurf zu einem Lead.

    Wird ausschliesslich erzeugt und gespeichert - der Versand ist in dieser
    Phase deaktiviert (siehe leadgen/outreach/send.py).
    """

    __tablename__ = "email_drafts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    lead_id: Mapped[int] = mapped_column(ForeignKey("leads.id"))
    subject: Mapped[str] = mapped_column(String(255))
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=dt.datetime.utcnow)

    approved_for_sending: Mapped[bool] = mapped_column(Boolean, default=False)
    sent: Mapped[bool] = mapped_column(Boolean, default=False)
    sent_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)

    lead: Mapped["Lead"] = relationship(back_populates="drafts")
