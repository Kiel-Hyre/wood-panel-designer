import sys

from sqlalchemy import inspect, select, text

from .config import get_config
from .db import Base, get_engine, open_session
from .models import CanvasSize, HolePosition, User
from .services import get_storage


def _light_migrations():
    """Hand-rolled additive migrations for fields added after first deploy.

    Adds columns IF the table exists but the column doesn't. SQLAlchemy's
    create_all() won't add columns to existing tables, so we patch here.
    """
    engine = get_engine()
    insp = inspect(engine)
    if "jobs" in insp.get_table_names():
        cols = {c["name"] for c in insp.get_columns("jobs")}
        if "submitted_at" not in cols:
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE jobs ADD COLUMN submitted_at TIMESTAMP"))
            print("init-db: added jobs.submitted_at")


def init_db():
    # Importing models registers them on Base.metadata.
    from . import models  # noqa: F401
    Base.metadata.create_all(bind=get_engine())
    _light_migrations()
    try:
        get_storage().ensure_ready()
    except Exception as e:
        print(f"warning: storage init failed: {e}", file=sys.stderr)
    print("init-db: done")


def seed():
    cfg = get_config()
    with open_session() as db:
        # operator
        op_email = cfg.seed_operator_email
        op = db.scalar(select(User).filter_by(email=op_email))
        if not op:
            op = User(email=op_email, role="operator")
            op.set_password(cfg.seed_operator_password)
            db.add(op)
            print(f"seed: created operator {op_email}")
        # catalog
        if db.scalar(select(CanvasSize).limit(1)) is None:
            seeds = [
                ("Small Square 300x300", 300, 300, 20, 4500, [("top-centre", 150, 50)]),
                ("Medium Square 400x400", 400, 400, 20, 6500, [("top-centre", 200, 50)]),
                ("Portrait 300x400", 300, 400, 20, 5500, [("top-centre", 150, 50)]),
                ("Landscape 400x300", 400, 300, 20, 5500, [("top-centre", 200, 50)]),
                ("Large 600x400", 600, 400, 22, 9500,
                 [("top-left D-ring", 100, 60), ("top-right D-ring", 500, 60)]),
                ("Large 800x600", 800, 600, 22, 14500,
                 [("top-left D-ring", 150, 80), ("top-right D-ring", 650, 80)]),
            ]
            for name, w, h, t, price, holes in seeds:
                cs = CanvasSize(name=name, width_mm=w, height_mm=h, thickness_mm=t,
                                price_cents=price, active=True)
                db.add(cs)
                db.flush()
                for label, x, y in holes:
                    db.add(HolePosition(canvas_size_id=cs.id, label=label, x_mm=x, y_mm=y))
            print("seed: catalog seeded")
        db.commit()
        print("seed: done")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "help"
    if cmd == "init-db":
        init_db()
    elif cmd == "seed":
        seed()
    else:
        print("usage: python -m app.cli [init-db|seed]")
