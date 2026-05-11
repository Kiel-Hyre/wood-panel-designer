from functools import wraps
from flask import abort, jsonify
from flask_jwt_extended import get_jwt_identity, verify_jwt_in_request
from ..models import User, Job


def current_user() -> User:
    verify_jwt_in_request()
    uid = get_jwt_identity()
    user = User.query.get(int(uid)) if uid is not None else None
    if user is None:
        abort(403)
    return user


def operator_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        u = current_user()
        if u.role != "operator":
            abort(403)
        return fn(*args, **kwargs)
    return wrapper


def get_owned_job(job_id: int, user: User) -> Job:
    job = Job.query.get(job_id)
    if job is None:
        abort(404)
    if user.role != "operator" and job.customer_id != user.id:
        abort(403)
    return job


def err(msg: str, status: int = 400):
    return jsonify({"error": msg}), status
