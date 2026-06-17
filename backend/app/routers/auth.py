from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

import json

from ..auth import create_token, require_user
from ..database import db_session, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    email: str
    password: str = Field(min_length=6)
    nickname: str = ""
    favorite_genres: list[str] = Field(default_factory=list)


class LoginRequest(BaseModel):
    username: str
    password: str


@router.post("/register")
def register(body: RegisterRequest):
    with db_session() as conn:
        if conn.execute("SELECT id FROM users WHERE username = ?", (body.username,)).fetchone():
            raise HTTPException(400, "用户名已存在")
        if conn.execute("SELECT id FROM users WHERE email = ?", (body.email,)).fetchone():
            raise HTTPException(400, "邮箱已注册")
        genres = body.favorite_genres[:5]
        conn.execute(
            "INSERT INTO users (username, email, password_hash, nickname, favorite_genres) VALUES (?, ?, ?, ?, ?)",
            (
                body.username,
                body.email,
                hash_password(body.password),
                body.nickname or body.username,
                json.dumps(genres, ensure_ascii=False),
            ),
        )
    return {"message": "注册成功"}


@router.post("/login")
def login(body: LoginRequest):
    with db_session() as conn:
        row = conn.execute("SELECT * FROM users WHERE username = ?", (body.username,)).fetchone()
        if not row or not verify_password(body.password, row["password_hash"]):
            raise HTTPException(401, "用户名或密码错误")
        token = create_token({"sub": str(row["id"])})
        return {
            "access_token": token,
            "token_type": "bearer",
            "user": {
                "id": row["id"],
                "username": row["username"],
                "nickname": row["nickname"],
                "is_admin": bool(row["is_admin"]),
            },
        }


@router.get("/me")
def me(user=Depends(require_user)):
    return {
        "id": user["id"],
        "username": user["username"],
        "nickname": user["nickname"],
        "email": user["email"],
        "is_admin": bool(user["is_admin"]),
        "favorite_genres": user.get("favorite_genres", "[]"),
    }
