"""Minimal LangChain document loader over ProxyHat residential proxies.

    PROXYHAT_API_KEY=ph_xxx python examples/loader.py

Every page is fetched from a US residential IP. Pass ``sticky="30m"`` to pin one
IP across the whole load instead of rotating per page.
"""

import os

from langchain_proxyhat import ProxyHatLoader

docs = ProxyHatLoader(
    ["https://httpbin.org/ip", "https://example.com"],
    api_key=os.environ["PROXYHAT_API_KEY"],
    country="us",
).load()

for doc in docs:
    print(f"{doc.metadata['source']} -> {doc.metadata['status_code']} ({len(doc.page_content)} bytes)")
