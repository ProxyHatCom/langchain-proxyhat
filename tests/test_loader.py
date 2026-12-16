from langchain_core.documents import Document

from langchain_proxyhat import ProxyHatLoader


def make_loader(**kwargs):
    kwargs.setdefault("username", "ph-1")
    kwargs.setdefault("password", "pw")
    return ProxyHatLoader(**kwargs)


class TestProxyUrl:
    def test_geo_reflected_in_proxy(self, fake_client):
        loader = make_loader(urls="https://example.com", country="us")
        docs = loader.load()
        assert len(docs) == 1
        proxy = fake_client.proxies()[0]
        assert proxy == "http://ph-1-country-us:pw@gate.proxyhat.com:8080"

    def test_rotating_builds_fresh_client_per_url_without_sid(self, fake_client):
        loader = make_loader(urls=["https://a.com", "https://b.com"], country="de")
        loader.load()
        proxies = fake_client.proxies()
        assert len(proxies) == 2  # a fresh connection per page
        assert all("ph-1-country-de" in p for p in proxies)
        assert all("-sid-" not in p for p in proxies)

    def test_sticky_pins_one_ip_across_pages(self, fake_client):
        loader = make_loader(urls=["https://a.com", "https://b.com"], sticky="30m")
        loader.load()
        proxies = fake_client.proxies()
        assert len(proxies) == 1  # a single shared client
        assert "-sid-" in proxies[0]
        assert "-ttl-30m" in proxies[0]

    def test_socks5_protocol(self, fake_client):
        loader = make_loader(urls="https://example.com", protocol="socks5")
        loader.load()
        assert fake_client.proxies()[0].startswith("socks5h://")
        assert ":1080" in fake_client.proxies()[0]


class TestDocuments:
    def test_document_content_and_metadata(self, fake_client):
        loader = make_loader(urls="https://example.com/page")
        docs = loader.load()
        doc = docs[0]
        assert isinstance(doc, Document)
        assert doc.page_content == "<html>ok</html>"
        assert doc.metadata["source"] == "https://example.com/page"
        assert doc.metadata["status_code"] == 200
        assert doc.metadata["content_type"] == "text/html"

    def test_lazy_load_yields_documents(self, fake_client):
        loader = make_loader(urls=["https://a.com", "https://b.com"])
        results = list(loader.lazy_load())
        assert [d.metadata["source"] for d in results] == ["https://a.com", "https://b.com"]


class TestApiKeyResolution:
    def test_loader_resolves_sub_user(self, fake_client, monkeypatch):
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
        loader = ProxyHatLoader("https://example.com", api_key="ph_key", country="us")
        loader.load()
        assert "good-country-us" in fake_client.proxies()[0]
