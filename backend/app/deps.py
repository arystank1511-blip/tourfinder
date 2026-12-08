from collections.abc import Callable
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from .config import Settings
from .db import get_session

Clock = Callable[[], datetime]


def utcnow() -> datetime:
    """Naive UTC, matching how timestamps are stored."""
    return datetime.now(UTC).replace(tzinfo=None)


def get_clock() -> Clock:
    return utcnow


def get_settings_dep(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


SessionDep = Annotated[AsyncSession, Depends(get_session)]
ClockDep = Annotated[Clock, Depends(get_clock)]
SettingsDep = Annotated[Settings, Depends(get_settings_dep)]
