"""Authentication endpoints: register, login (with rate-limit & lockout), refresh, logout."""
from datetime import datetime, timedelta, timezone
import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.config import get_settings
from app.core.constants import DISCLAIMER, RoleName
from app.core.deps import get_client_ip, get_db
from app.core.rate_limit import rate_limiter
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_token,
    mask_email,
    verify_password,
)
from app.db.models import RefreshToken, Role, User
from app.schemas.auth import (
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.schemas.common import MessageResponse

router = APIRouter(prefix="/auth", tags=["Auth"])
logger = logging.getLogger(__name__)


def _to_user_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        role=user.role.name if user.role else RoleName.USER.value,
        is_active=user.is_active,
        email_verified=user.email_verified,
        preferred_language=user.preferred_language,
        created_at=user.created_at,
    )


def _issue_tokens(db: Session, user: User) -> TokenResponse:
    settings = get_settings()
    role_name = user.role.name if user.role else RoleName.USER.value
    access_token = create_access_token(subject=user.id, role=role_name)
    raw_refresh, refresh_hash, expires_at = create_refresh_token(subject=user.id)
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=refresh_hash,
            expires_at=expires_at,
            revoked=False,
        )
    )
    db.commit()
    return TokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=_to_user_response(user),
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    email_norm = payload.email.lower().strip()
    if db.query(User).filter(User.email == email_norm).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user_role = db.query(Role).filter(Role.name == RoleName.USER.value).first()
    if not user_role:
        user_role = Role(name=RoleName.USER.value, description="Standard user")
        db.add(user_role)
        db.flush()

    user = User(
        email=email_norm,
        password_hash=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        role_id=user_role.id,
        is_active=True,
        email_verified=False,  # Scaffolded for future email verification flow
    )
    db.add(user)
    db.flush()

    record_audit_event(
        db,
        actor_user_id=user.id,
        action="USER_REGISTER",
        resource_type="user",
        resource_id=user.id,
        ip_address=get_client_ip(request),
    )
    logger.info("Registered new user account email=%s", mask_email(email_norm))
    return _issue_tokens(db, user)


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    settings = get_settings()
    ip = get_client_ip(request)
    email_norm = payload.email.lower().strip()

    # Rate limit by IP + email hash
    rl_key = f"{ip}:{hash_token(email_norm)[:12]}"
    if not rate_limiter.check_and_record(rl_key):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Please wait a minute and try again.",
        )

    user = db.query(User).filter(User.email == email_norm).first()
    now = datetime.now(timezone.utc)

    if user and user.locked_until:
        locked_until = user.locked_until
        if locked_until.tzinfo is None:
            locked_until = locked_until.replace(tzinfo=timezone.utc)
        if locked_until > now:
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail="Account temporarily locked after repeated failed attempts. Please try again later.",
            )

    if not user or not verify_password(payload.password, user.password_hash):
        if user:
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= settings.LOGIN_MAX_ATTEMPTS:
                user.locked_until = now + timedelta(minutes=settings.LOGIN_LOCKOUT_MINUTES)
                user.failed_login_attempts = 0
                record_audit_event(
                    db,
                    actor_user_id=user.id,
                    action="ACCOUNT_LOCKED",
                    resource_type="user",
                    resource_id=user.id,
                    reason="Repeated failed login attempts",
                    ip_address=ip,
                )
            db.commit()
        logger.warning("Failed login attempt email=%s", mask_email(email_norm))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated. Please contact an administrator.",
        )

    user.failed_login_attempts = 0
    user.locked_until = None
    record_audit_event(
        db,
        actor_user_id=user.id,
        action="USER_LOGIN",
        resource_type="user",
        resource_id=user.id,
        ip_address=ip,
    )
    return _issue_tokens(db, user)


@router.post("/refresh", response_model=TokenResponse)
def refresh_tokens(
    payload: RefreshRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    decoded = decode_token(payload.refresh_token)
    if not decoded or decoded.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token.",
        )
    token_hash = hash_token(payload.refresh_token)
    stored = (
        db.query(RefreshToken)
        .filter(RefreshToken.token_hash == token_hash, RefreshToken.revoked.is_(False))
        .first()
    )
    if not stored:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has been revoked or does not exist.",
        )
    exp = stored.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        stored.revoked = True
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token has expired.",
        )
    user = db.query(User).filter(User.id == stored.user_id, User.is_active.is_(True)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User unavailable.")

    # Rotate refresh token
    stored.revoked = True
    return _issue_tokens(db, user)


@router.post("/logout", response_model=MessageResponse)
def logout(
    payload: LogoutRequest,
    db: Session = Depends(get_db),
) -> MessageResponse:
    if payload.refresh_token:
        t_hash = hash_token(payload.refresh_token)
        stored = db.query(RefreshToken).filter(RefreshToken.token_hash == t_hash).first()
        if stored:
            stored.revoked = True
            db.commit()
    return MessageResponse(message="Logged out successfully.", disclaimer=DISCLAIMER)
