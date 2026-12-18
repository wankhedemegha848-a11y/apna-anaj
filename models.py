import datetime as dt

from sqlalchemy import Date, Float, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


class Crop(Base):
    __tablename__ = "crops"

    slug: Mapped[str] = mapped_column(String(40), primary_key=True)
    name_en: Mapped[str] = mapped_column(String(80))
    name_hi: Mapped[str] = mapped_column(String(80))
    unit: Mapped[str] = mapped_column(String(20), default="quintal")


class Price(Base):
    __tablename__ = "prices"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    crop_slug: Mapped[str] = mapped_column(ForeignKey("crops.slug"))
    date: Mapped[dt.date] = mapped_column(Date)
    modal_price: Mapped[float] = mapped_column(Float)  # Rs per quintal

    __table_args__ = (Index("ix_prices_crop_date", "crop_slug", "date", unique=True),)
