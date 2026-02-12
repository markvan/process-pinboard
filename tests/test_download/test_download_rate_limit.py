
import pytest
import asyncio
import time
from unittest.mock import AsyncMock, Mock, MagicMock
from download import fetch_and_save, DOMAIN_DELAY, last_access_time, domain_locks

@pytest.mark.asyncio
async def test_rate_limiting_delays_requests(monkeypatch):
    """
    Verifies that requests to the same domain are rate-limited.
    """
    # 1. Reset global state
    last_access_time.clear()
    domain_locks.clear()

    # 2. Mock time.time
    current_time = 1000.0
    mock_time = Mock()
    mock_time.side_effect = lambda: current_time
    monkeypatch.setattr(time, "time", mock_time)

    # 3. Mock asyncio.sleep
    mock_sleep = AsyncMock()
    monkeypatch.setattr(asyncio, "sleep", mock_sleep)

    # 4. Mock session
    mock_response = AsyncMock()
    mock_response.status = 200
    mock_response.read.return_value = b"content"
    
    mock_ctx = MagicMock()
    mock_ctx.__aenter__.return_value = mock_response
    mock_ctx.__aexit__.return_value = None
    
    mock_session = MagicMock()
    mock_session.get.return_value = mock_ctx

    # 5. Helper to increment time when sleep is called
    async def side_effect_sleep(delay):
        nonlocal current_time
        current_time += delay
    mock_sleep.side_effect = side_effect_sleep
    
    # 6. Mock os.path.exists
    monkeypatch.setattr("os.path.exists", lambda path: False)
    
    # 7. Mock aiofiles.open
    mock_file = AsyncMock()
    
    mock_open_ctx = MagicMock()
    mock_open_ctx.__aenter__.return_value = mock_file
    mock_open_ctx.__aexit__.return_value = None
    
    mock_aiofiles_open = MagicMock(return_value=mock_open_ctx)
    monkeypatch.setattr("aiofiles.open", mock_aiofiles_open)

    # --- EXECUTE ---
    semaphore = asyncio.Semaphore(1)
    url = "http://rate-limit-test.com/page1"
    
    # First request
    await fetch_and_save(mock_session, url, semaphore)
    
    # Assertions for first request
    assert mock_sleep.call_count == 0, "First request should not sleep"
    first_request_time = last_access_time["rate-limit-test.com"]
    assert first_request_time == 1000.0

    # Second request (immediately after)
    url2 = "http://rate-limit-test.com/page2"
    await fetch_and_save(mock_session, url2, semaphore)
    
    # Assertions for second request
    assert mock_sleep.call_count == 1, "Second request should sleep"
    mock_sleep.assert_called_with(DOMAIN_DELAY) 
    
    # The last access time should now be updated to (1000 + 20)
    assert last_access_time["rate-limit-test.com"] == 1000.0 + DOMAIN_DELAY
