import unittest

from src.crawler.product_links import parse_product_link, product_source_url


class ProductLinkTests(unittest.TestCase):
    def test_tiki_product_and_tracking_are_canonicalized(self):
        link = parse_product_link(" https://tiki.vn/san-pham-p185076264.html?spid=1&utm_source=test#reviews ")
        self.assertEqual((link.platform, link.product_id, link.shop_id), ("tiki", "185076264", "auto"))
        self.assertEqual(link.canonical_url, "https://tiki.vn/product-p185076264.html")

    def test_shopee_slug_and_product_routes_have_same_identity(self):
        one = parse_product_link("https://shopee.vn/san-pham-i.123456.987654?extra=1")
        two = parse_product_link("https://www.shopee.vn/product/123456/987654/")
        self.assertEqual(one, two)
        self.assertEqual(one.shop_id, "123456")

    def test_mobile_tiki_and_uppercase_host(self):
        self.assertEqual(parse_product_link("http://M.TIKI.VN/sac-p123.html").product_id, "123")

    def test_short_links_explain_how_to_get_full_link(self):
        for url in ("https://s.shopee.vn/abc", "https://shope.ee/abc", "https://tiki.app.link/abc"):
            with self.subTest(url=url), self.assertRaisesRegex(ValueError, "rút gọn"):
                parse_product_link(url)

    def test_unsupported_host_is_never_accepted_by_substring(self):
        for url in ("https://tiki.vn.attacker.test/x-p123.html", "https://evil.test/?next=https://tiki.vn/x-p123.html",
                    "https://127.0.0.1/x-p123.html", "https://tiki.vn@127.0.0.1/x-p123.html"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                parse_product_link(url)

    def test_rejects_unexpected_scheme_credentials_port_controls_and_missing_product(self):
        for url in ("file:///x-p123.html", "javascript:alert(1)", "https://u:p@tiki.vn/x-p123.html",
                    "https://tiki.vn:8888/x-p123.html", "https://tiki.vn/\nx-p123.html",
                    "https://tiki.vn/", "https://shopee.vn/shop/123", "https://tiki.vn/x-p0.html",
                    "https://shopee.vn/a-i.1.0", "https://tiki.vn\\@evil.test/x-p123.html"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                parse_product_link(url)

    def test_source_links_require_known_platform_and_numeric_identifiers(self):
        self.assertEqual(product_source_url("tiki", "123"), "https://tiki.vn/product-p123.html")
        self.assertEqual(product_source_url("shopee", "234", "123"), "https://shopee.vn/product/123/234")
        for args in (("shopee", "234"), ("evil", "123"), ("tiki", "1?next=evil"), ("tiki", None)):
            self.assertIsNone(product_source_url(*args))


if __name__ == "__main__":
    unittest.main()
