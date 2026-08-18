import pytest
from unittest.mock import AsyncMock
from bot import get_or_create_session

@pytest.mark.asyncio
async def test_creates_new_session_when_none_exists():
    fake_service = AsyncMock()
    fake_service.get_session.return_value = None
    fake_service.create_session.return_value = "new_session"

    result = await get_or_create_session(fake_service, "app", "user1", "session1")

    assert result == "new_session"
    fake_service.create_session.assert_called_once()


@pytest.mark.asyncio
async def test_returns_existing_session_when_found():
    fake_service = AsyncMock()
    fake_service.get_session.return_value = "existing_session"

    result = await get_or_create_session(fake_service, "app", "user1", "session1")

    assert result == "existing_session"
    fake_service.create_session.assert_not_called()