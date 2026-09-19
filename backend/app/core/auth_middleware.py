import re
from typing import Callable

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from jose import JWTError, jwt
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import settings


class AuthenticationMiddleware(BaseHTTPMiddleware):
    def __init__(self, app):
        super().__init__(app)
        # Paths that do not require authentication
        self.public_paths = [
            re.compile(r"^/$"),
            re.compile(r"^/docs$"),
            re.compile(r"^/redoc$"),
            re.compile(r"^/openapi\.json$"),
            re.compile(r"^/api/v1/health"),
            re.compile(r"^/health"),
            re.compile(r"^/api/v1/auth/"),
            re.compile(r"^/api/v1/webhooks/"),
            re.compile(r"^/webhooks/"),
        ]

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        path = request.url.path

        # Check if the path is public
        if any(pattern.match(path) for pattern in self.public_paths):
            return await call_next(request)

        # For protected paths, extract and validate the token
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            return JSONResponse(
                status_code=401,
                content={"detail": "Not authenticated"},
                headers={"WWW-Authenticate": "Bearer"},
            )

        token = auth_header.split(" ")[1]
        try:
            payload = jwt.decode(
                token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
            )
            user_id: str = payload.get("sub")
            if user_id is None:
                return JSONResponse(
                    status_code=401,
                    content={"detail": "Could not validate credentials"},
                    headers={"WWW-Authenticate": "Bearer"},
                )
            
            # Optionally, we can set user_id in request state for downstream use
            request.state.user_id = user_id
            
        except JWTError:
            return JSONResponse(
                status_code=401,
                content={"detail": "Could not validate credentials"},
                headers={"WWW-Authenticate": "Bearer"},
            )

        return await call_next(request)
