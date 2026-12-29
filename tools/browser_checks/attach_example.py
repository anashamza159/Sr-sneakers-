"""Attach to the running active profile and open one page.

    python browser_manager.py launch
    python attach_example.py https://example.com
"""
import sys

from browser_manager import BrowserError, attach

url = sys.argv[1] if len(sys.argv) > 1 else "https://example.com"

try:
    driver = attach()  # or attach("desktop-fr")
except BrowserError as error:
    sys.exit(f"error: {error}")

try:
    driver.get(url)
    status = driver.execute_script(
        "return performance.getEntriesByType('navigation')[0]?.responseStatus"
    )
    if status in (403, 429):
        sys.exit(f"HTTP {status}: the site refused this request. Stopping the run.")
    print(status, driver.title)
finally:
    driver.quit()  # disconnects only; Chrome keeps running
