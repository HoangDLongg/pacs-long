# api/auth.py
from fastapi import APIRouter, Depends, HTTPException, status, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from slowapi import Limiter
from slowapi.util import get_remote_address

from core.auth_utils import AuthUtils
from core.audit_logger import log_action, AuditAction
from database.connection import get_db
from models.user import User
from models.refresh_token import RefreshToken

limiter = Limiter(key_func=get_remote_address)

# ====================== Pydantic Schemas ======================
class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: dict


class RefreshRequest(BaseModel):
    refresh_token: str


# ====================== Router ======================
router = APIRouter(prefix="/api/auth", tags=["Auth"])


@router.post("/login", response_model=TokenResponse)
@limiter.limit("5/minute")  # Chống brute force: tối đa 5 lần đăng nhập/phút/IP
def login(request: Request, body: LoginRequest, db: Session = Depends(get_db)):
    """POST /api/auth/login - Đăng nhập"""
    
    user = db.query(User).filter(
        User.username == body.username,
        User.is_active == True
    ).first()
    
    if not user:
        log_action(request, AuditAction.LOGIN_FAILED, detail=f"username={body.username} (not found)")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sai tài khoản hoặc mật khẩu"
        )

    if not AuthUtils.verify_password(body.password, user.password_hash):
        log_action(request, AuditAction.LOGIN_FAILED, detail=f"username={body.username} (wrong password)", user_id=user.id)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sai tài khoản hoặc mật khẩu"
        )

    # Tạo tokens
    access_token = AuthUtils.create_access_token(user)
    refresh_token = AuthUtils.create_refresh_token(user.id, db)

    # Audit log
    log_action(request, AuditAction.LOGIN, user_id=user.id, username=user.username, role=user.role)

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "username": user.username,
            "full_name": user.full_name,
            "role": user.role,
            "must_change_password": getattr(user, "must_change_password", False),
        }
    }


@router.post("/refresh", response_model=TokenResponse)
@limiter.limit("10/minute")  # Giới hạn refresh token
def refresh_token(request: Request, body: RefreshRequest, db: Session = Depends(get_db)):
    """POST /api/auth/refresh - Làm mới Access Token"""
    
    user = AuthUtils.verify_refresh_token(body.refresh_token, db)

    # Tạo token mới (có rotation refresh token)
    new_access_token = AuthUtils.create_access_token(user)
    new_refresh_token = AuthUtils.create_refresh_token(user.id, db)

    return {
        "access_token": new_access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "username": user.username,
            "full_name": user.full_name,
            "role": user.role
        }
    }


@router.post("/logout")
def logout(body: RefreshRequest, db: Session = Depends(get_db)):
    """POST /api/auth/logout - Đăng xuất và thu hồi refresh token"""
    
    try:
        # Xác thực refresh token trước khi revoke
        user = AuthUtils.verify_refresh_token(body.refresh_token, db)
        
        # Revoke refresh token (đánh dấu revoked = True)
        db.query(RefreshToken).filter(
            RefreshToken.user_id == user.id,
            RefreshToken.revoked == False
        ).update({"revoked": True})
        
        db.commit()
        
        return {"message": "Đăng xuất thành công"}
        
    except HTTPException:
        # Nếu refresh token không hợp lệ vẫn cho logout (an toàn hơn)
        return {"message": "Đăng xuất thành công"}


@router.get("/me")
def get_me(current_user: User = Depends(AuthUtils.get_current_user)):
    """GET /api/auth/me - Lấy thông tin user hiện tại"""
    return {
        "id": current_user.id,
        "username": current_user.username,
        "full_name": current_user.full_name,
        "role": current_user.role,
        "is_active": current_user.is_active
    }


# Task 3.5: Force password change cho patient
class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str


@router.post("/change-password")
def change_password(
    request: Request,
    body: ChangePasswordRequest,
    current_user: User = Depends(AuthUtils.get_current_user),
    db: Session = Depends(get_db),
):
    """POST /api/auth/change-password — Đổi mật khẩu.

    Task 3.5: Patient account auto-created với password = PatientID@ → phải đổi.
    """
    if not AuthUtils.verify_password(body.old_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Mật khẩu cũ không đúng")

    if len(body.new_password) < 8:
        raise HTTPException(status_code=400, detail="Mật khẩu mới phải ≥ 8 ký tự")

    if body.old_password == body.new_password:
        raise HTTPException(status_code=400, detail="Mật khẩu mới phải khác mật khẩu cũ")

    current_user.password_hash = AuthUtils.hash_password(body.new_password)
    db.commit()

    log_action(
        request, AuditAction.PASSWORD_CHANGE,
        user_id=current_user.id, username=current_user.username, role=current_user.role
    )

    return {"message": "Đổi mật khẩu thành công"}