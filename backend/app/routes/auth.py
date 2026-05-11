from email_validator import validate_email, EmailNotValidError
from flask import Blueprint, jsonify, request
from flask_jwt_extended import create_access_token
from ..extensions import db
from ..models import User
from ._helpers import current_user, err

bp = Blueprint("auth", __name__)


@bp.post("/signup")
def signup():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    if not email or not password:
        return err("email and password are required")
    try:
        validate_email(email, check_deliverability=False)
    except EmailNotValidError as e:
        return err(str(e))
    if len(password) < 8:
        return err("password must be at least 8 characters")
    if User.query.filter_by(email=email).first():
        return err("email already registered", 409)
    user = User(email=email, role="customer")
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    token = create_access_token(identity=str(user.id))
    return jsonify({"token": token, "user": user.to_dict()})


@bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return err("invalid credentials", 401)
    token = create_access_token(identity=str(user.id))
    return jsonify({"token": token, "user": user.to_dict()})


@bp.get("/me")
def me():
    user = current_user()
    return jsonify({"user": user.to_dict()})
