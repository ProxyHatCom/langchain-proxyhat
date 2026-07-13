from langchain_core.tools import BaseTool

from langchain_proxyhat import ProxyHatFetchTool


class TestTool:
    def test_is_a_langchain_tool(self):
        tool = ProxyHatFetchTool(username="ph-1", password="pw")
        assert isinstance(tool, BaseTool)
        assert tool.name == "proxyhat_fetch"
        assert tool.args_schema is not None

    def test_returns_text(self, fake_client):
        tool = ProxyHatFetchTool(username="ph-1", password="pw", country="us")
        result = tool.invoke({"url": "https://example.com"})
        assert result == "<html>ok</html>"
        assert fake_client.instances[0].requested == ["https://example.com"]

    def test_geo_reflected_in_proxy(self, fake_client):
        tool = ProxyHatFetchTool(username="ph-1", password="pw", country="gb")
        tool.invoke({"url": "https://example.com"})
        assert "ph-1-country-gb" in fake_client.proxies()[0]

    def test_sticky_reflected_in_proxy(self, fake_client):
        tool = ProxyHatFetchTool(username="ph-1", password="pw", sticky="12h")
        tool.invoke({"url": "https://example.com"})
        proxy = fake_client.proxies()[0]
        assert "-sid-" in proxy
        assert "-ttl-12h" in proxy

    def test_credentials_resolved_once(self, fake_client, monkeypatch):
        calls = {"n": 0}

        def fake_resolve(**kwargs):
            calls["n"] += 1
            return ("ph-1", "pw")

        monkeypatch.setattr("langchain_proxyhat.tool.resolve_credentials", fake_resolve)
        tool = ProxyHatFetchTool(api_key="ph_key")
        tool.invoke({"url": "https://a.com"})
        tool.invoke({"url": "https://b.com"})
        assert calls["n"] == 1  # cached after the first call


class TestApiKeyResolution:
    def test_tool_resolves_sub_user(self, fake_client, monkeypatch):
        from types import SimpleNamespace

        users = [
            SimpleNamespace(
                uuid="g",
                name=None,
                proxy_username="good",
                proxy_password="pw",
                traffic_limit=0,
                used_traffic=1,
                suspended_at=None,
            )
        ]
        monkeypatch.setattr(
            "langchain_proxyhat._resolve.ProxyHat",
            lambda **kw: SimpleNamespace(sub_users=SimpleNamespace(list=lambda: users)),
        )
        tool = ProxyHatFetchTool(api_key="ph_key", country="us")
        tool.invoke({"url": "https://example.com"})
        assert "good-country-us" in fake_client.proxies()[0]
