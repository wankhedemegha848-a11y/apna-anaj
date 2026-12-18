"""Load sample data into the database.

Runs automatically on API start-up when the database is empty.
Manual use:  python -m app.seed --reset
"""
import sys
from datetime import date

from sqlalchemy import delete, func, insert, select
from sqlalchemy.orm import Session

from .db import Base, SessionLocal, engine
from .models import Crop, Price
from .sample_data import CROPS, UNIT, generate_history


def seed_if_empty(session: Session) -> bool:
    """Insert sample crops and 3 years of prices if there are no crops yet."""
    if session.scalar(select(func.count()).select_from(Crop)):
        return False
    today = date.today()
    for c in CROPS:
        session.add(Crop(slug=c["slug"], name_en=c["name_en"], name_hi=c["name_hi"], unit=UNIT))
    session.flush()
    for c in CROPS:
        rows = [
            {"crop_slug": c["slug"], "date": d, "modal_price": p}
            for d, p in generate_history(c, today)
        ]
        session.execute(insert(Price), rows)
    session.commit()
    return True


def reset() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as s:
        s.execute(delete(Price))
        s.execute(delete(Crop))
        s.commit()
        seed_if_empty(s)


if __name__ == "__main__":
    if "--reset" in sys.argv:
        reset()
        print("Database reset and re-seeded with sample data.")
    else:
        Base.metadata.create_all(engine)
        with SessionLocal() as s:
            print("Seeded." if seed_if_empty(s) else "Data already present - nothing to do.")
