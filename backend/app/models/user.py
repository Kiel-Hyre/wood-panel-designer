import hashlib
import secrets
from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String

from ..db import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_salt = Column(String(64), nullable=False)
    password_hash = Column(String(128), nullable=False)
    role = Column(String(16), nullable=False, default="customer")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    @staticmethod
    def _hash(password: str, salt: str) -> str:
        return hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt.encode("utf-8"),
            n=16384,
            r=8,
            p=1,
            dklen=64,
        ).hex()

    def set_password(self, password: str) -> None:
        self.password_salt = secrets.token_hex(16)
        self.password_hash = self._hash(password, self.password_salt)

    def check_password(self, password: str) -> bool:
        if not self.password_salt or not self.password_hash:
            return False
        return secrets.compare_digest(self.password_hash, self._hash(password, self.password_salt))

    def to_dict(self):
        return {"id": self.id, "email": self.email, "role": self.role}
