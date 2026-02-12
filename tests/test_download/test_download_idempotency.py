
import pytest
import asyncio
from unittest.mock import AsyncMock, Mock
from download import fetch_and_save

@pytest.mark.asyncio
async def test_skips_existing_files(monkeypatch):
    """
    Verifies that if the file already exists, the download is skipped.
    """
    # 1. Mock os.path.exists to always return True (simulating file exists)
    monkeypatch.setattr("os.path.exists", lambda path: True)

    # 2. Mock aiohttp session
    mock_session = AsyncMock()
    
    # 3. Executes
    semaphore = asyncio.Semaphore(1)
    url = "http://example.com/already-downloaded"
    
    await fetch_and_save(mock_session, url, semaphore)
    
    # 4. Assert that session.get was NEVER called
    assert mock_session.get.call_count == 0, "Should skip download if file exists"
