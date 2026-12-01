"""Same-product rule for names without a model number (shop.page_is_named_product), used for the non-tech
categories of the open web search (Khuy 01/12). Page titles are the real ones read on 01/12."""
import pytest

from momo_agent import shop

KHUY = "Nước tẩy trang bí đao Cocoon tẩy sạch makeup & giảm dầu 500ml"  # Khuy's real message, 01/12


@pytest.mark.parametrize("anchor, name, ok", [
    ("nuoc tay trang bi dao cocoon 500ml", "Nước tẩy trang bí đao Cocoon 500ml", True),
    (KHUY, "Nước Tẩy Trang Bí Đao Cocoon Làm Sạch & Giảm Dầu 500ml", True),              # hasaki.vn title, 01/12
    (KHUY, "Nước tẩy trang Bí đao Cocoon làm sạch sâu và giảm mụn (Chai 500ml)", True),  # pharmacity.vn title, 01/12
    (KHUY, "Nước tẩy trang Hoa Hồng Cocoon 500ml", False),
    (KHUY, "Nước tẩy trang bí đao Cocoon 140ml", False),
    # a listing selling several sizes shows the smallest one's price (dataset Shopee row, 116.000đ, 29/11)
    (KHUY, "Nước Tẩy Trang Cocoon Winter Melon Bí Đao Làm Sạch Da Và Giảm Dầu 140ml - 500ml", False),
    (KHUY, "Combo Nước tẩy trang bí đao cocoon 500ml + Son dưỡng môi dầu dừa", False),
    (KHUY, "Son Romand Juicy Lasting Tint", False),
    (KHUY, "", False),
    # skin1004vietnam.vn product slugs seen in the open search of 01/12: same brand and size, another product line
    ("kem chống nắng skin1004 madagascar centella air fit suncream 50ml",
     "SKIN1004 Madagascar Centella Air-Fit Suncream 50ml", True),
    ("kem chống nắng skin1004 madagascar centella air fit suncream 50ml",
     "SKIN1004 Madagascar Centella Tone Brightening Tone-Up Sunscreen 50ml", False),
    ("tã quần bobby size L 68 miếng", "Bỉm tã quần Bobby size L 68 miếng (9-13kg)", True),
    # final review 01/12: other product types of the same line and bundles must fail, the short right title must pass
    (KHUY, "Sữa rửa mặt bí đao Cocoon giảm dầu 500ml", False),
    (KHUY, "Gel rửa mặt bí đao Cocoon 500ml", False),
    (KHUY, "Nước bí đao cân bằng da Cocoon 500ml", False),
    (KHUY, "Bộ đôi Nước tẩy trang bí đao Cocoon 500ml", False),
    (KHUY, "Nước tẩy trang bí đao Cocoon 500ml x2", False),
    (KHUY, "Nước tẩy trang Cocoon 500ml", False),                      # no product line on the page
    (KHUY, "Nước tẩy trang Bí Đao Cocoon 500ml", True),
    (KHUY, "Nước tẩy trang bí đao Cocoon 500ml tặng bông tẩy trang", True),  # a free gift is still this product
])
def test_page_is_named_product(anchor, name, ok):
    assert shop.page_is_named_product(shop.product_words(anchor), name) is ok
