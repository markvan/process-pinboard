# ./download.py

import asyncio
import aiohttp
import aiofiles
import hashlib
import os
import tldextract
import logging
import time
from urllib.parse import urlparse
from collections import defaultdict

# --- CONFIGURATION ---
# --- CONFIGURATION ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# Assumes structure: src/download.py -> data is sibling of src
INPUT_FILE = os.path.join(BASE_DIR, "..", "data", "bookmarks.txt")
OUTPUT_DIR = os.path.expanduser("~/Documents/rag_data/sources")
CONCURRENT_REQUESTS = 5
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
DOMAIN_DELAY = 20  # Seconds between requests to the same domain

# Global dictionary to track last access time per domain
last_access_time = defaultdict(float)
domain_locks = defaultdict(asyncio.Lock)

def get_domain(url):
    """Extracts the domain from a URL."""
    ext = tldextract.extract(url)
    if ext.suffix:
        return f"{ext.domain}.{ext.suffix}"
    return ext.domain

def get_file_path(url):
    """Generates a safe file path using MD5 hash and domain grouping."""
    domain = get_domain(url)

    # 2. Hash the full URL
    url_hash = hashlib.md5(url.encode('utf-8')).hexdigest()

    # 3. Create folder structure: raw_data/theguardian.com/
    domain_dir = os.path.join(OUTPUT_DIR, domain)
    os.makedirs(domain_dir, exist_ok=True)

    return os.path.join(domain_dir, f"{url_hash}.html")


async def fetch_and_save(session, url, semaphore):
    domain = get_domain(url)
    
    async with semaphore:
        # Per-domain rate limiting
        async with domain_locks[domain]:
            now = time.time()
            elapsed = now - last_access_time[domain]
            if elapsed < DOMAIN_DELAY:
                wait_time = DOMAIN_DELAY - elapsed
                logging.info(f"RATE LIMIT: Waiting {wait_time:.2f}s for {domain}")
                await asyncio.sleep(wait_time)
            
            # Update last access time BEFORE the request starts to space out start times
            last_access_time[domain] = time.time()

        file_path = get_file_path(url)

        # SKIP if we already have it (Idempotency)
        if os.path.exists(file_path):
            logging.info(f"SKIPPING (Exists): {url}")
            return

        try:
            async with session.get(url, timeout=15) as response:
                if response.status == 200:
                    content = await response.read()
                    async with aiofiles.open(file_path, 'wb') as f:
                        await f.write(content)
                    logging.info(f"SAVED: {url} -> {file_path}")
                else:
                    logging.warning(f"FAILED ({response.status}): {url}")
        except Exception as e:
            logging.error(f"ERROR: {url} - {str(e)}")


async def main():
    # 1. Parse the Bookmarks File
    urls = []
    if not os.path.exists(INPUT_FILE):
        print(f"Error: {INPUT_FILE} not found.")
        return

    with open(INPUT_FILE, 'r', encoding='utf-8') as f:
        for line in f:
            parts = line.strip().split(" ")
            if parts and parts[0].startswith("http"):
                urls.append(parts[0])  # Take the URL, ignore the tags for now

    print(f"Loaded {len(urls)} URLs to process.")

    # 2. Start the Async Downloader
    semaphore = asyncio.Semaphore(CONCURRENT_REQUESTS)

    timeout = aiohttp.ClientTimeout(total=30)
    connector = aiohttp.TCPConnector(limit=None)  # We limit via semaphore

    headers = {'User-Agent': USER_AGENT}

    async with aiohttp.ClientSession(connector=connector, timeout=timeout, headers=headers) as session:
        tasks = [fetch_and_save(session, url, semaphore) for url in urls]
        await asyncio.gather(*tasks)


if __name__ == "__main__":
    # Setup Logger
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")

    # Create Log Directory
    # Log dir sibling to sources
    rag_root = os.path.dirname(OUTPUT_DIR)
    LOG_DIR = os.path.join(rag_root, "logs", "download")
    os.makedirs(LOG_DIR, exist_ok=True)

    # 1. Console Output (All INFO+)
    console = logging.StreamHandler()
    console.setFormatter(formatter)
    logger.addHandler(console)

    # 2. Info Log File (Only INFO messages)
    info_file = logging.FileHandler(os.path.join(LOG_DIR, "log_info.txt"))
    info_file.setFormatter(formatter)
    # Filter to only allow INFO level (exclude WARNING/ERROR)
    info_file.addFilter(lambda record: record.levelno == logging.INFO)
    logger.addHandler(info_file)

    # 3. Warning/Error Log File (WARNING+)
    warn_file = logging.FileHandler(os.path.join(LOG_DIR, "log_warn.txt"))
    warn_file.setLevel(logging.WARNING)
    warn_file.setFormatter(formatter)
    logger.addHandler(warn_file)

    asyncio.run(main())