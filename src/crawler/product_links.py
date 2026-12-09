"""Parse supported product links locally; never fetch or follow user supplied URLs."""

from dataclasses import dataclass
import re
from urllib.parse import unquote, urlsplit


@dataclass(frozen=True)
class ProductLink:
    platform: str
    product_id: str
    shop_id: str
    canonical_url: str


def _numeric_id(value: object) -> str | None:
    text = str(value).strip() if value is not None else ""
    return text if re.fullmatch(r"[1-9][0-9]{0,127}", text) else None


def product_source_url(platform: str, product_id: object, shop_id: object = "") -> str | None:
    """Build a source link only from a known platform and numeric identifiers."""
    product = _numeric_id(product_id)
    if not product:
        return None
    if str(platform).casefold() == "tiki":
        return f"https://tiki.vn/product-p{product}.html"
    shop = _numeric_id(shop_id)
    if str(platform).casefold() == "shopee" and shop:
        return f"https://shopee.vn/product/{shop}/{product}"
    return None


def parse_product_link(value: str) -> ProductLink:
    """Accept full Tiki/Shopee links, drop tracking parameters and reject other hosts."""
    text = (value or "").strip()
    if not text:
        raise ValueError("Hãy dán liên kết sản phẩm Tiki hoặc Shopee.")
    if len(text) > 4096 or re.search(r"[\x00-\x20\\]", text):
        raise ValueError("Liên kết chưa hợp lệ. Hãy sao chép lại liên kết đầy đủ từ thanh địa chỉ.")
    try:
        parsed = urlsplit(text)
        port = parsed.port
    except ValueError as exc:
        raise ValueError("Liên kết chưa hợp lệ. Hãy sao chép lại từ thanh địa chỉ.") from exc
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("Liên kết cần bắt đầu bằng https:// hoặc http://.")
    if parsed.username is not None or parsed.password is not None or port not in {None, 80, 443}:
        raise ValueError("Liên kết chứa thông tin địa chỉ không được hỗ trợ. Hãy dùng liên kết sản phẩm gốc.")
    host = parsed.hostname.casefold()
    if host in {"shope.ee", "s.shopee.vn", "s.tiki.vn", "tiki.app.link"}:
        raise ValueError("Đây là liên kết rút gọn. Hãy mở sản phẩm rồi sao chép liên kết đầy đủ từ thanh địa chỉ.")
    path = unquote(parsed.path)
    if host in {"tiki.vn", "www.tiki.vn", "m.tiki.vn"}:
        match = re.fullmatch(r"/[^/]*-p([1-9][0-9]{0,127})\.html/?", path)
        if not match:
            raise ValueError("Chưa nhận ra sản phẩm Tiki. Hãy dán liên kết trang sản phẩm có đuôi .html.")
        product_id = match.group(1)
        return ProductLink("tiki", product_id, "auto", product_source_url("tiki", product_id))
    if host in {"shopee.vn", "www.shopee.vn"}:
        match = re.fullmatch(r"/[^/]*-i\.([1-9][0-9]{0,127})\.([1-9][0-9]{0,127})/?", path)
        if not match:
            match = re.fullmatch(r"/product/([1-9][0-9]{0,127})/([1-9][0-9]{0,127})/?", path)
        if not match:
            raise ValueError("Chưa nhận ra sản phẩm Shopee. Hãy dán liên kết đầy đủ của một sản phẩm, không phải trang cửa hàng.")
        shop_id, product_id = match.groups()
        return ProductLink("shopee", product_id, shop_id, product_source_url("shopee", product_id, shop_id))
    raise ValueError("Hiện chỉ hỗ trợ liên kết sản phẩm trên tiki.vn và shopee.vn.")
