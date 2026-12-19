"""langchain-proxyhat — read the web in LangChain through ProxyHat residential proxies."""

from langchain_proxyhat.loader import ProxyHatLoader
from langchain_proxyhat.tool import ProxyHatFetchTool

__all__ = ["ProxyHatFetchTool", "ProxyHatLoader"]
__version__ = "0.2.1"
