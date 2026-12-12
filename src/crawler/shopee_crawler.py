import time
import random
import requests
from typing import List, Dict, Any, Optional
from datetime import datetime
from src.crawler.base_crawler import BaseCrawler
from src.utils.logger import get_logger

logger = get_logger("shopee_crawler")

class ShopeeCrawler(BaseCrawler):
    """
    Crawler thu thập review từ Shopee thông qua Endpoint API v2 get_ratings.
    Tuân thủ BR04, BR05, BR06, BR08, BR10, BR11.
    Bổ sung trích xuất: Danh mục (Category), Tên người đánh giá (Reviewer), Số lượt thích (Like count).
    """

    BASE_URL = "https://shopee.vn/api/v2/item/get_ratings"

    def __init__(self, headers: Optional[Dict[str, str]] = None):
        super().__init__(platform_name="shopee")
        self.session = requests.Session()
        self.headers = headers or {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
            "Referer": "https://shopee.vn/",
            "Accept": "application/json",
            "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
            "X-Requested-With": "XMLHttpRequest"
        }
        self.session.headers.update(self.headers)

    def fetch_product_reviews(
        self,
        shop_id: str,
        product_id: str,
        product_name: str = "Sản phẩm Shopee",
        max_reviews: int = 100,
        category: str = "Thiết bị điện tử",
        filter_type: int = 1  # 1: chỉ lấy các review có văn bản (filter with comments)
    ) -> List[Dict[str, Any]]:
        """
        Cào review cho 1 sản phẩm của 1 Shop trên Shopee.
        Nếu max_reviews <= 0: cào toàn bộ review hiện có trên sàn.
        """
        self.reset()
        self.last_error = None
        logger.info(f"Bắt đầu cào Shopee: Shop ID {shop_id}, Item ID {product_id}, Tên: [{product_name}], Danh mục: [{category}]")
        self.product_info = {
            "platform": self.platform_name,
            "shop_id": str(shop_id),
            "product_id": str(product_id),
            "product_name": str(product_name),
            "category": str(category),
        }
        
        offset = 0
        limit = 20
        collected_for_item = 0
        seen_review_ids = set()

        while max_reviews <= 0 or collected_for_item < max_reviews:
            params = {
                "itemid": product_id,
                "shopid": shop_id,
                "offset": offset,
                "limit": limit,
                "filter": filter_type,
                "type": 0,
                "flag": 1
            }

            try:
                resp = self.session.get(self.BASE_URL, params=params, timeout=12)
                if resp.status_code != 200:
                    self.last_error = f"Shopee từ chối hoặc chưa trả được dữ liệu (HTTP {resp.status_code}). Hãy thử lại sau."
                    logger.warning(f"Shopee API trả về status code {resp.status_code}. Có thể bị rate-limit hoặc chặn WAF.")
                    break

                json_resp = resp.json()
                if not isinstance(json_resp, dict):
                    self.last_error = "Shopee trả về dữ liệu không hợp lệ: phản hồi không phải object JSON."
                    break
                error_code = json_resp.get("error")
                if error_code not in (None, 0, "0", "") or json_resp.get("error_msg"):
                    self.last_error = f"Shopee trả về lỗi ứng dụng (mã {error_code}). Hãy thử lại sau."
                    break
                data = json_resp.get("data")
                if not isinstance(data, dict) or not isinstance(data.get("ratings"), list):
                    self.last_error = "Shopee trả về dữ liệu không hợp lệ: thiếu danh sách data.ratings."
                    break
                ratings = data["ratings"]
                if any(not isinstance(rating, dict) for rating in ratings):
                    self.last_error = "Shopee trả về dữ liệu không hợp lệ trong danh sách đánh giá."
                    break

                if not ratings:
                    logger.info("Không còn review nào tiếp theo.")
                    break

                new_page_ids = 0
                for r in ratings:
                    raw_review_id = r.get("cmtid")
                    if (raw_review_id is None or isinstance(raw_review_id, (dict, list, bool))
                            or not str(raw_review_id).strip()):
                        logger.warning("Bỏ qua review Shopee thiếu cmtid hợp lệ.")
                        continue
                    review_id = str(raw_review_id).strip()
                    if review_id in seen_review_ids:
                        continue
                    seen_review_ids.add(review_id)
                    new_page_ids += 1
                    rating_star = r.get("rating_star")
                    comment = r.get("comment", "")
                    
                    # Trích xuất số lượt thích và tên người đánh giá Shopee
                    like_count = r.get("like_count", 0)
                    reviewer_name = r.get("author_username") or f"Khách hàng Shopee {r.get('userid', '')}".strip()

                    ctime = r.get("ctime")
                    if isinstance(ctime, (int, float)):
                        created_at = datetime.fromtimestamp(ctime).strftime("%Y-%m-%d %H:%M:%S")
                    else:
                        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                    added = self.validate_and_add_review(
                        review_id=review_id,
                        shop_id=shop_id,
                        product_id=product_id,
                        product_name=product_name,
                        category=category,
                        rating=rating_star,
                        comment_text=comment,
                        created_at=created_at,
                        reviewer_name=reviewer_name,
                        like_count=like_count,
                        raw_payload=r
                    )
                    if added:
                        collected_for_item += 1
                        if max_reviews > 0 and collected_for_item >= max_reviews:
                            break

                if max_reviews > 0 and collected_for_item >= max_reviews:
                    break
                if not new_page_ids:
                    self.last_error = "Shopee không trả thêm mã đánh giá mới; trang bị lặp hoặc thiếu cmtid hợp lệ. Chưa hoàn tất thu thập."
                    break
                offset += limit
                time.sleep(random.uniform(1.0, 2.0))

            except Exception as e:
                self.last_error = "Chưa đọc được phản hồi từ Shopee. Kiểm tra kết nối hoặc thử lại sau."
                logger.error(f"Lỗi khi cào Shopee offset {offset}: {e}")
                break

        if self.last_error:
            logger.warning(f"Chưa hoàn tất cào Shopee cho sản phẩm {product_id}; đã nhận {collected_for_item} review. {self.last_error}")
        else:
            logger.info(f"Hoàn thành cào {collected_for_item} review từ Shopee cho sản phẩm {product_id}.")
        return self.reviews
