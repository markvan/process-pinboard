
import pytest
import asyncio
from unittest.mock import AsyncMock, Mock, MagicMock
from download import fetch_and_save

@pytest.mark.asyncio
async def test_saves_content_on_success(monkeypatch):
    """
    Verifies that content is written to a file when the download succeeds.
    """
    # 1. Mock os.path.exists (File does not exist)
    monkeypatch.setattr("os.path.exists", lambda path: False)
    
    # 2. Mock aiohttp session
    # session.get() -> returns a context manager (NOT a coroutine)
    # The context manager's __aenter__ returns the response
    
    mock_response = AsyncMock()
    mock_response.status = 200
    mock_response.read.return_value = b"<html>Success</html>"
    
    mock_context_manager_get = MagicMock()
    mock_context_manager_get.__aenter__.return_value = mock_response
    mock_context_manager_get.__aexit__.return_value = None
    
    mock_session = MagicMock() # MUST be MagicMock, not AsyncMock, because .get() is synchronous
    mock_session.get.return_value = mock_context_manager_get

    # 3. Mock aiofiles.open
    # aiofiles.open() -> returns a context manager (NOT a coroutine)
    
    mock_file_handle = AsyncMock()
    
    mock_context_manager_open = MagicMock()
    mock_context_manager_open.__aenter__.return_value = mock_file_handle
    mock_context_manager_open.__aexit__.return_value = None
    
    mock_aiofiles_open = MagicMock(return_value=mock_context_manager_open)
    monkeypatch.setattr("aiofiles.open", mock_aiofiles_open)

    # 4. Execute
    semaphore = asyncio.Semaphore(1)
    url = "http://example.com/success"
    
    await fetch_and_save(mock_session, url, semaphore)
    
    # 5. Assert:
    #    - open called with correct path
    mock_aiofiles_open.assert_called_once()
    args, _ = mock_aiofiles_open.call_args
    assert "example.com" in args[0]
    
    #    - write called with correct content
    mock_file_handle.write.assert_called_once_with(b"<html>Success</html>")
