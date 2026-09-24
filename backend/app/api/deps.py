from typing import TYPE_CHECKING

from bson import ObjectId
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt

if TYPE_CHECKING:
    from app.services.persistence_service import PersistenceService

from app.core.config import settings
from app.db.mongodb import get_database
from app.models.user import UserInDB
from app.services.rag_service import RAGService

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_STR}/auth/login"
)


async def get_current_user(token: str = Depends(oauth2_scheme)) -> UserInDB:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    db = get_database()
    user_dict = await db.users.find_one({"_id": ObjectId(user_id)})
    if user_dict is None:
        raise credentials_exception

    user_dict["_id"] = str(user_dict["_id"])
    return UserInDB(**user_dict)


_rag_service_instance = RAGService()


def get_rag_service() -> RAGService:
    return _rag_service_instance


def get_persistence_service() -> "PersistenceService":
    from app.services.persistence_service import PersistenceService

    return PersistenceService(get_database())
