import logging
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from pydantic import BaseModel
from config import SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES, ADMIN_USERNAME, ADMIN_PASSWORD

router = APIRouter(prefix="/api/auth", tags=["认证"])
logger = logging.getLogger(__name__)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

# 登录失败次数跟踪（简易防暴力破解）
_login_attempts: dict[str, list[float]] = defaultdict(list)
MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_SECONDS = 300  # 5分钟锁定


class Token(BaseModel):
    access_token: str
    token_type: str


class UserInfo(BaseModel):
    username: str
    role: str


def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(token: str = Depends(oauth2_scheme)) -> UserInfo:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无效的认证凭据",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    return UserInfo(username=username, role="admin")


@router.post("/login", response_model=Token)
async def login(request: Request, form_data: OAuth2PasswordRequestForm = Depends()):
    client_ip = request.client.host if request.client else "unknown"
    now = datetime.now(timezone.utc).timestamp()

    # 清理过期的尝试记录
    _login_attempts[client_ip] = [t for t in _login_attempts[client_ip] if now - t < LOCKOUT_SECONDS]

    # 检查是否被锁定
    if len(_login_attempts[client_ip]) >= MAX_LOGIN_ATTEMPTS:
        logger.warning("IP %s 因多次登录失败被临时锁定", client_ip)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"登录尝试过多，请 {LOCKOUT_SECONDS // 60} 分钟后再试",
        )

    if form_data.username != ADMIN_USERNAME or form_data.password != ADMIN_PASSWORD:
        _login_attempts[client_ip].append(now)
        logger.warning("登录失败: 用户名=%s, IP=%s, 剩余尝试=%d",
                        form_data.username, client_ip,
                        MAX_LOGIN_ATTEMPTS - len(_login_attempts[client_ip]))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
        )

    # 登录成功，清除失败记录
    _login_attempts.pop(client_ip, None)
    logger.info("登录成功: 用户名=%s, IP=%s", form_data.username, client_ip)
    access_token = create_access_token(data={"sub": form_data.username})
    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/me", response_model=UserInfo)
async def get_me(current_user: UserInfo = Depends(get_current_user)):
    return current_user
