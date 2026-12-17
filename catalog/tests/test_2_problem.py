"""문제 2 골드 회원 금액 — 문제 재현 테스트 (고치기 전에는 실패가 정상, 고친 뒤 통과해야 한다).

맞다고 볼 값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. G1 · G2는 harness/problems/p2_member_price.py의 잣대를 쓴다.
테스트 이름의 번호(c1 · g1 · g2)는 harness/CONTRACT-2.md 「재현 테스트」 표의 번호다.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import EXPECTED_15, follow_report, source_report


class PricingProblem(TestCase):
    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    # 경우: 골드, 정가 4,350 호두 깜빠뉴 2개 → 장바구니 단가 「3,910원」(= 상세 회원가) · 장바구니 합계 「7,820원」(= 주문 금액)
    def test_c1_cart_unit_matches_detail_price(self):
        for screen, expected in (("cart_unit", "3,910원"), ("cart_total", "7,820원")):
            with self.subTest(screen=screen):
                # Given: 정가 4,350원 호두 깜빠뉴
                product = make_product("호두 깜빠뉴", make_category(), price=4350, slug=f"c1-{screen}")
                # When: 골드 회원이 2개를 장바구니에 담고 주문까지 한다
                shown = screen_prices(self.client, product.slug, 2, "gold")
                # Then: 장바구니 금액이 정답과 같다
                self.assertEqual(shown[screen], expected, f"장바구니 {screen} → 「{shown[screen]}」(「{expected}」이어야 함)")

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    # 경우: 할인율 15%(테스트 안에서만) → 목록 · 상세 · 장바구니 · 주문 「3,690원」 / 헤더 배너 「골드 회원 15% 할인」
    def test_g1_screens_follow_rate_setting(self):
        # Given: 정가 4,350원 호두 깜빠뉴와 테스트 안에서만 15%로 바꾼 할인율 설정
        product = make_product("호두 깜빠뉴", make_category(), price=4350, slug="g1-walnut")
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):
            # When: 골드 회원이 다섯 화면을 따라 본다
            report = follow_report(screen_prices(self.client, product.slug, 2, "gold"))
        # Then: 화면마다 15% 기준의 규칙 값이 보인다
        for screen, (_, expected) in EXPECTED_15.items():
            with self.subTest(screen=screen):
                self.assertEqual(report[screen], (True, expected), f"{screen} 화면 → 「{report[screen][1]}」(「{expected}」이어야 함)")

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    # 경우: 앱 코드의 할인율 설정 참조 → 1곳 / 화면 코드에 적은 할인 숫자 · 문구(0.9 · 10%) → 0곳
    def test_g2_rate_read_in_one_place_without_literals(self):
        # Given: 앱 코드(catalog의 .py · templates의 .html)
        # When: 설정 참조와 하드코딩 위치를 센다
        found = source_report()
        # Then: 설정 참조 1곳, 하드코딩 0곳
        for key, expected in (("setting_reads", 1), ("literals", 0)):
            with self.subTest(key=key):
                self.assertEqual(len(found[key]), expected, f"{key} {len(found[key])}곳(→ {expected}곳이어야 함): {found[key]}")
