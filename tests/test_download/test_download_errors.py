
import pytest
import asyncio
import logging
from unittest.mock import AsyncMock, Mock, MagicMock
from download import fetch_and_save

@pytest.mark.asyncio
async def test_handles_http_errors(monkeypatch, caplog):
    """
    Verifies that HTTP errors are logged as warnings and do not crash the script.
    """
    # 1. Reset logging capture
    caplog.clear()
    caplog.set_level(logging.WARNING)

    # 2. Mock os.path.exists
    monkeypatch.setattr("os.path.exists", lambda path: False)

    # 3. Mock aiohttp session for 404
    mock_response_404 = AsyncMock()
    mock_response_404.status = 404
    
    mock_ctx_404 = MagicMock()
    mock_ctx_404.__aenter__.return_value = mock_response_404
    mock_ctx_404.__aexit__.return_value = None
    
    mock_session = MagicMock() # MagicMock for synchronous .get()
    mock_session.get.return_value = mock_ctx_404
    
    # 4. Execute 404 test
    semaphore = asyncio.Semaphore(1)
    url = "http://example.com/not-found"
    
    await fetch_and_save(mock_session, url, semaphore)
    
    # 5. Assert 404 logged
    assert "FAILED (404)" in caplog.text

    # 6. Test 500 Error
    caplog.clear()
    mock_response_500 = AsyncMock()
    mock_response_500.status = 500
    
    mock_ctx_500 = MagicMock()
    mock_ctx_500.__aenter__.return_value = mock_response_500
    mock_ctx_500.__aexit__.return_value = None
    
    # Update session to return 500 context manager
    mock_session.get.return_value = mock_ctx_500

    url2 = "http://example.com/server-error"
    await fetch_and_save(mock_session, url2, semaphore)

    assert "FAILED (500)" in caplog.text
