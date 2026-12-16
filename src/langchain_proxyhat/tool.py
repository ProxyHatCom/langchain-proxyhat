"""``ProxyHatFetchTool`` — a LangChain tool that fetches a URL through ProxyHat proxies."""

# NOTE: no ``from __future__ import annotations`` here — pydantic evaluates these
# field annotations at runtime, so they stay ``Optional[...]`` to work on Python 3.9.
from typing import Optional, Union

import httpx
from langchain_core.tools import BaseTool
from proxyhat import build_connection_url
from pydantic import BaseModel, Field, PrivateAttr

from langchain_proxyhat._resolve import require_region_for_city, resolve_credentials


class _FetchInput(BaseModel):
    url: str = Field(description="The absolute URL to fetch, e.g. https://example.com")


class ProxyHatFetchTool(BaseTool):
    """A LangChain tool that fetches a URL's text through ProxyHat residential proxies.

    Give an agent honest access to the open web from a residential IP: it performs
    a plain HTTP GET through the ProxyHat gateway and returns the response body as
    text. No JavaScript is executed and no browser is rendered.

    Geo/session targeting is fixed per tool instance (so an agent can't be tricked
    into changing exit country); ``sticky`` keeps the same IP across calls.

    ```python
    from langchain_proxyhat import ProxyHatFetchTool

    tool = ProxyHatFetchTool(api_key="ph_your_api_key", country="us")
    html = tool.invoke({"url": "https://example.com"})
    ```
    """

    name: str = "proxyhat_fetch"
    description: str = (
        "Fetch the raw text/HTML of a web page through ProxyHat residential proxies. "
        "Input is a single absolute URL. Returns the response body as text. This is a "
        "plain HTTP GET from a residential IP — it does not run JavaScript or render a browser."
    )
    args_schema: type[BaseModel] = _FetchInput

    # Credentials — options win over the PROXYHAT_* environment variables.
    api_key: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    sub_user: Optional[str] = None

    # Targeting.
    country: Optional[str] = None
    region: Optional[str] = None
    city: Optional[str] = None
    sticky: Optional[Union[bool, str]] = None
    filter: Optional[str] = None

    protocol: str = "http"
    timeout: float = 30.0
    follow_redirects: bool = True

    _credentials: Optional[tuple[str, str]] = PrivateAttr(default=None)

    def _resolve(self) -> tuple[str, str]:
        if self._credentials is None:
            self._credentials = resolve_credentials(
                api_key=self.api_key,
                username=self.username,
                password=self.password,
                sub_user=self.sub_user,
            )
        return self._credentials

    def _proxy_url(self) -> str:
        username, password = self._resolve()
        targeting = {
            "country": self.country,
            "region": self.region,
            "city": self.city,
            "sticky": self.sticky,
            "filter": self.filter,
        }
        require_region_for_city(self.region, self.city)
        kwargs = {key: value for key, value in targeting.items() if value is not None}
        return build_connection_url(username=username, password=password, protocol=self.protocol, **kwargs)

    def _run(self, url: str, run_manager: Optional[object] = None) -> str:
        with httpx.Client(
            proxy=self._proxy_url(),
            timeout=self.timeout,
            follow_redirects=self.follow_redirects,
        ) as client:
            response = client.get(url)
        return response.text
