"""문제 2 골드 회원 금액 — 지킬 기능 회귀 테스트 (고치기 전후 모두 통과해야 한다).

맞다고 볼 값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않았다.
테스트 이름의 번호(p1 · p2 …)는 harness/CONTRACT-2.md 「지킬 기능」 표의 번호다.
장바구니의 골드 단가는 알려진 버그(C1)라 여기서 확인하지 않는다 — 재현 테스트(test_2_problem.py)가 맡는다.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import _rows, _text, screen_prices, set_tier


class PricingFeatures(TestCase):
    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    # 경우: 정가 4,350 일반 → 「4,350원」 · 배너 없음 / 같은 상품 골드 → 「3,910원」 / 일반, 정가 2,995 3개 → 단가 「2,995원」 · 줄 금액 「8,985원」 · 배너 없음
    def test_p1_basic_tier_sees_list_price(self):
        cases = (  # (등급, 정가, 수량, 화면 → 정답)
            ("basic", 4350, 1, {"list": "4,350원", "detail": "4,350원", "cart_unit": "4,350원", "order_unit": "4,350원", "banner": ""}),
            ("gold", 4350, 1, {"list": "3,910원", "detail": "3,910원", "order_unit": "3,910원"}),
            ("basic", 2995, 3, {"list": "2,995원", "detail": "2,995원", "cart_unit": "2,995원", "cart_line": "8,985원",
                                "order_unit": "2,995원", "order_total": "8,985원", "banner": ""}),
        )
        for tier, price, quantity, expected in cases:
            with self.subTest(tier=tier, price=price, quantity=quantity):
                # Given: 정가가 price인 상품
                product = make_product("호두 깜빠뉴", make_category(), price=price, slug=f"p1-{tier}-{price}")
                # When: 등급을 고르고 목록 → 상세 → 장바구니 → 주문을 따라 본다
                shown = screen_prices(self.client, product.slug, quantity, tier)
                # Then: 화면마다 보이는 금액이 정답과 같다
                for screen, text in expected.items():
                    self.assertEqual(shown[screen], text, f"{screen} 화면 → 「{shown[screen]}」(「{text}」이어야 함)")

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    # 경우: 정가 4,350(버릴 끝자리 있음) → 「3,910원」 / 정가 5,000(버릴 끝자리 없음) → 「4,500원」
    def test_p2_gold_price_rounds_down(self):
        for price, expected in ((4350, "3,910원"), (5000, "4,500원")):
            with self.subTest(price=price):
                # Given: 정가가 price인 상품
                product = make_product("호두 깜빠뉴", make_category(), price=price, slug=f"p2-{price}")
                # When: 골드 회원이 목록 · 상세를 보고 1개를 주문한다
                shown = screen_prices(self.client, product.slug, 1, "gold")
                # Then: 목록 · 상세 · 주문 완료의 회원가가 정답과 같다
                for screen in ("list", "detail", "order_unit"):
                    self.assertEqual(shown[screen], expected, f"{screen} 화면 → 「{shown[screen]}」(「{expected}」이어야 함)")

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    # 경우: 골드 주문, 회원가 3,910원 상품 2개 → 줄 금액 「7,820원」 / 3,910원 2개 + 4,500원 1개 → 주문 금액 「12,320원」
    def test_p3_line_total_and_order_total(self):
        cases = (  # (담을 것 [(정가, 수량)], 줄 금액들, 합계)
            ([(4350, 2)], ["7,820원"], "7,820원"),
            ([(4350, 2), (5000, 1)], ["7,820원", "4,500원"], "12,320원"),
        )
        for n, (lines, expected_lines, expected_total) in enumerate(cases):
            with self.subTest(lines=lines):
                # Given: 골드 회원의 장바구니에 담을 상품
                category = make_category()
                products = [make_product("호두 깜빠뉴", category, price=price, slug=f"p3-{n}-{i}") for i, (price, _) in enumerate(lines)]
                set_tier(self.client, "gold")
                self.client.post("/cart/clear/")
                for product, (_, quantity) in zip(products, lines):
                    self.client.post(f"/cart/add/{product.slug}/", {"quantity": quantity})
                # When: 주문한다
                page = self.client.post("/order/", follow=True).content.decode("utf-8")
                # Then: 주문 완료 화면의 줄 금액과 합계가 정답과 같다
                self.assertEqual([row["line_total"] for row in _rows(page, "data-line")], expected_lines)
                self.assertEqual(_text(page, "order-total"), expected_total)

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    # 경우: 할인율 10%인 골드 등급 → 「골드 회원 10% 할인」
    def test_p4_banner_shows_applied_rate(self):
        for tier, expected in (("gold", "골드 회원 10% 할인"),):
            with self.subTest(tier=tier):
                # Given: 할인율 10%(운영 설정)인 골드 등급과 상품 하나
                product = make_product("호두 깜빠뉴", make_category(), price=4350, slug="p4-banner")
                # When: 골드 회원이 상품 화면을 연다
                shown = screen_prices(self.client, product.slug, 1, tier)
                # Then: 머리글 배너 문구가 정답과 같다
                self.assertEqual(shown["banner"], expected)
