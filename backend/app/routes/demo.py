from flask import Blueprint, jsonify
from ..services.demo import build_demo_job
from ._helpers import current_user, err

bp = Blueprint("demo", __name__)


@bp.post("/seed")
def seed_demo():
    """Create a fully populated demo job for the signed-in customer.

    Generates four placeholder photos (gradient JPEGs), uploads them to
    object storage, and places them on a 2000x1500 mm wall in a gallery
    arrangement. Status starts at ARRANGING so the customer can immediately
    drag panels around or submit for review.
    """
    user = current_user()
    if user.role != "customer":
        return err("only customers can seed a demo job", 403)
    job = build_demo_job(user.id)
    return jsonify({"job": job.to_dict()})
