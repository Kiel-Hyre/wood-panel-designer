import sys
from sqlalchemy import text, inspect
from . import create_app
from .extensions import db
from .models import User, CanvasSize, HolePosition
from .services import s3


def _light_migrations():
    """Hand-rolled additive migrations for fields added after first deploy.

    Adds columns IF the table exists but the column doesn't. SQLAlchemy's
    create_all() won't add columns to existing tables, so we patch here.
    """
    insp = inspect(db.engine)
    if "jobs" in insp.get_table_names():
        cols = {c["name"] for c in insp.get_columns("jobs")}
        if "submitted_at" not in cols:
            with db.engine.begin() as conn:
                conn.execute(text("ALTER TABLE jobs ADD COLUMN submitted_at TIMESTAMP"))
            print("init-db: added jobs.submitted_at")


def init_db():
    app = create_app()
    with app.app_context():
        db.create_all()
        _light_migrations()
        # Ensure bucket exists
        try:
            s3.ensure_bucket()
        except Exception as e:
            print(f"warning: could not ensure bucket: {e}", file=sys.stderr)
        print("init-db: done")


def seed():
    app = create_app()
    cfg = app.config["APP_CONFIG"]
    with app.app_context():
        # operator
        op_email = cfg.seed_operator_email
        op = User.query.filter_by(email=op_email).first()
        if not op:
            op = User(email=op_email, role="operator")
            op.set_password(cfg.seed_operator_password)
            db.session.add(op)
            print(f"seed: created operator {op_email}")
        # catalog
        if CanvasSize.query.count() == 0:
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
                db.session.add(cs)
                db.session.flush()
                for label, x, y in holes:
                    db.session.add(HolePosition(canvas_size_id=cs.id, label=label, x_mm=x, y_mm=y))
            print("seed: catalog seeded")
        db.session.commit()
        print("seed: done")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "help"
    if cmd == "init-db":
        init_db()
    elif cmd == "seed":
        seed()
    else:
        print("usage: python -m app.cli [init-db|seed]")
