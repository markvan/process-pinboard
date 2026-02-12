import pytest
import os
import hashlib
from download import get_domain, get_file_path

def test_get_domain():
    """Tests the get_domain helper function for various URL formats."""
    assert get_domain("http://www.theguardian.com/path/to/article") == "theguardian.com"
    assert get_domain("https://sub.domain.co.uk/page") == "domain.co.uk"
    assert get_domain("https://example.com") == "example.com"
    assert get_domain("http://localhost:8000") == "localhost"
    assert get_domain("http://127.0.0.1/test") == "127.0.0.1"

def test_get_file_path(monkeypatch):
    """Tests the get_file_path function, mocking filesystem interactions."""
    # 1. Mock os.makedirs to prevent the test from creating actual directories.
    #    The lambda function does nothing when called.
    monkeypatch.setattr(os, "makedirs", lambda path, exist_ok=True: None)

    # 2. Set a temporary output directory for the duration of this test.
    #    This prevents the test from depending on the real configuration.
    TEST_OUTPUT_DIR = "/tmp/test_rag_data"
    monkeypatch.setattr("download.OUTPUT_DIR", TEST_OUTPUT_DIR)

    # 3. Define test URL and calculate its expected hash.
    url = "https://www.theguardian.com/world/2023/oct/26/what-is-the-un-and-how-does-it-work"
    url_hash = hashlib.md5(url.encode('utf-8')).hexdigest()

    # 4. Construct the full expected path based on the test data.
    expected_path = os.path.join(TEST_OUTPUT_DIR, "theguardian.com", f"{url_hash}.html")

    # 5. Assert that the function returns the correct path.
    assert get_file_path(url) == expected_path
