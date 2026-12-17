"""문제 1 상품 목록 — 지킬 기능 회귀 테스트 (고치기 전후 모두 통과해야 한다).

맞다고 볼 값은 업무 규칙(docs/rules-1.md · docs/rules-2.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않았다.
테스트 이름의 번호(r1 · r4 …)는 harness/CONTRACT-1.md 「지킬 기능」 표의 번호다.
"""

import re

from django.conf import settings
from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows
from catalog.tests.pricing_flow import set_tier


def _html(response):
    return response.content.decode("utf-8")


class ProductListFeatures(TestCase):
    def rows(self, url="/products/"):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200, f"{url} 응답 {response.status_code}")
        return read_rows(response.content)

    # 기능: 판매 중인 상품만 목록에 보인다 (R1) · F-CATALOG-001 · T-CATALOG-001-FUNC-001
    # 경우: 판매 중 3(녹차 롤 · 호두 롤 · 우유 식빵) + 판매 중지 1(단종 롤) → 3줄(단종 롤 없음) · 케이크만 보면 녹차 롤, 호두 롤
    def test_r1_only_active_products_are_listed(self):
        cake = make_category("케이크", "cake", 1)
        bread = make_category("식빵", "bread", 2)
        make_product("녹차 롤", cake)
        make_product("호두 롤", cake)
        make_product("우유 식빵", bread)
        make_product("단종 롤", cake, is_active=False)  # 판매 중지 1개
        everything = names(self.rows())
        self.assertEqual(len(everything), 3, f"판매 중 3개 + 판매 중지 1개 → {len(everything)}줄이 보임(3줄이어야 함): {everything}")
        self.assertNotIn("단종 롤", everything)
        in_cake = names(self.rows("/products/?category=cake"))
        self.assertEqual(sorted(in_cake), ["녹차 롤", "호두 롤"], f"케이크 종류에 판매 중지 상품이 보이면 안 된다: {in_cake}")

    # 기능: 판매 중인 상품만 목록에 보인다 (R1) · F-CATALOG-001 · T-CATALOG-001-FUNC-002
    # 경우: 판매 중지 상품만 있는 종류 → 0줄
    def test_r1_category_with_only_inactive_products_is_empty(self):
        cake = make_category("케이크", "cake", 1)
        make_category("식빵", "bread", 2)
        make_product("단종 롤", cake, is_active=False)
        self.assertEqual(self.rows("/products/?category=cake"), [], "판매 중지 상품만 있는 종류는 0줄이어야 한다")

    # 기능: 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 (R2) · F-CATALOG-002 · T-CATALOG-002-FUNC-001
    # 경우: 케이크(순서 1) 호두 롤 · 녹차 롤 + 식빵(순서 2) 우유 식빵 → 녹차 롤, 호두 롤, 우유 식빵
    def test_r2_category_order_then_name_order(self):
        bread = make_category("식빵", "bread", 2)  # 이름은 케이크보다 앞(ㅅ < ㅋ)이지만 표시 순서는 뒤
        cake = make_category("케이크", "cake", 1)
        make_product("우유 식빵", bread)  # 만든 순서도 일부러 뒤섞는다
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)
        self.assertEqual(
            names(self.rows()), ["녹차 롤", "호두 롤", "우유 식빵"],
            "케이크(1)의 녹차 롤 → 호두 롤, 그다음 식빵(2)의 우유 식빵 순서여야 한다",
        )

    # 기능: 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 (R3) · F-CATALOG-003 · T-CATALOG-003-FUNC-001
    # 경우: 재료 0 · 2 · 3 · 4 · 5개(넣는 순서는 가나다순이 아님) → 「」 / 「밀가루, 호두」 / 「밀가루, 버터, 호두」 / 「밀가루, 버터, 설탕 외 1개」 / 「달걀, 밀가루, 버터 외 2개」
    def test_r3_ingredients_sorted_limited_to_three(self):
        cake = make_category("케이크", "cake", 1)
        # 재료는 일부러 가나다순이 아닌 순서로 넣는다(넣은 순서로 읽으면 틀린다)
        cases = {
            "재료 없음": ([], ""),
            "재료 2개": (["호두", "밀가루"], "밀가루, 호두"),
            "재료 3개": (["호두", "버터", "밀가루"], "밀가루, 버터, 호두"),  # 딱 3개: 「외」가 붙으면 안 된다
            "재료 4개": (["호두", "버터", "밀가루", "설탕"], "밀가루, 버터, 설탕 외 1개"),  # 한 칸 넘음
            "재료 5개": (["호두", "버터", "밀가루", "설탕", "달걀"], "달걀, 밀가루, 버터 외 2개"),
        }
        for name, (ingredients, _) in cases.items():
            make_product(name, cake, ingredients=ingredients)
        rows = by_name(self.rows())
        for name, (_, expected) in cases.items():
            self.assertEqual(rows[name]["ingredients"], f"{expected}", f"{name} → 「{rows[name]['ingredients']}」(정답 「{expected}」)")

    # 기능: 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 (R4) · F-CATALOG-004 · T-CATALOG-004-FUNC-001
    # 경우: 영업 3 · 4 + 휴업 10 → 「7개」 / 영업 0 + 휴업 5 → 「품절」 / 영업 1 + 휴업 9 → 「1개」 / 영업 0 → 「품절」 / 재고 행 없음 → 「품절」
    def test_r4_stock_sums_open_stores_only(self):
        cake = make_category("케이크", "cake", 1)
        main, gangnam, suwon = make_store("본점"), make_store("강남점"), make_store("수원점", is_open=False)
        # 리뷰도 함께 둔다(재고와 리뷰를 한꺼번에 세면 합계가 리뷰 수만큼 부풀려진다)
        make_product("합산 롤", cake, stocks=[(main, 3), (gangnam, 4), (suwon, 10)], reviews=[4, 5, 3])
        make_product("휴업만 롤", cake, stocks=[(main, 0), (suwon, 5)])
        make_product("한 개 롤", cake, stocks=[(main, 1), (suwon, 9)])
        make_product("영업 0 롤", cake, stocks=[(main, 0)])
        make_product("재고 없는 롤", cake)
        rows = by_name(self.rows())
        expected = {
            "합산 롤": "7개",  # 3 + 4 (휴업 10 제외)
            "휴업만 롤": "품절",  # 영업 0 + 휴업 5
            "한 개 롤": "1개",  # 결과가 바뀌는 값(영업 1개)
            "영업 0 롤": "품절",  # 한 칸 아래(영업 0개)
            "재고 없는 롤": "품절",
        }
        for name, stock in expected.items():
            self.assertEqual(rows[name]["stock"], stock, f"{name} → 「{rows[name]['stock']}」(정답 「{stock}」)")

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 (R5) · F-CATALOG-005 · T-CATALOG-005-FUNC-001
    # 경우: 숨김 1점 + 4 · 4 · 5 · 4 → 「4.3 (4)」 / 4×19 + 5×6 → 「4.2 (25)」 / 4 · 4 · 5 → 「4.3 (3)」 / 4 · 4 · 4 · 4 · 5 → 「4.2 (5)」 / 4 · 5 → 「4.5 (2)」 / 리뷰 없음 → 「리뷰 없음」 / 숨김만 → 「리뷰 없음」
    def test_r5_rating_average_excludes_hidden_and_rounds_half_up(self):
        cake = make_category("케이크", "cake", 1)
        cases = {
            "숨김 빼고 4.25": ([4, 4, 5, 4, (1, True)], "4.3 (4)"),  # 17 ÷ 4 = 4.25 → 4.3 (숨김 1점은 평균에도 개수에도 넣지 않는다)
            "4.24": ([4] * 19 + [5] * 6, "4.2 (25)"),  # 106 ÷ 25 = 4.24 → 4.2 (4.25와 한 칸 차이)
            "4.33": ([4, 4, 5], "4.3 (3)"),  # 13 ÷ 3 = 4.333 → 4.3 (올림이 아니라 반올림)
            "정확히 4.2": ([4, 4, 4, 4, 5], "4.2 (5)"),  # 21 ÷ 5
            "4.5": ([4, 5], "4.5 (2)"),
            "리뷰 없음": ([], "리뷰 없음"),
            "숨김만": ([(2, True), (3, True)], "리뷰 없음"),  # 보이는 리뷰가 없다
        }
        for name, (reviews, _) in cases.items():
            make_product(name, cake, reviews=reviews)
        rows = by_name(self.rows())
        for name, (_, expected) in cases.items():
            self.assertEqual(rows[name]["rating"], expected, f"{name} → 「{rows[name]['rating']}」(정답 「{expected}」)")

    # 기능: 상품명을 누르면 그 상품의 상세 화면으로 간다 (R6) · F-CATALOG-006 · T-CATALOG-006-FUNC-001
    # 경우: 호두 롤(slug cake-001) · 녹차 롤(slug cake-002) → 주소 /products/cake-001/ · /products/cake-002/, 상세 화면이 열린다
    def test_r6_name_links_to_detail(self):
        cake = make_category("케이크", "cake", 1)
        make_product("호두 롤", cake, slug="cake-001")
        make_product("녹차 롤", cake, slug="cake-002")
        rows = by_name(self.rows())
        self.assertEqual(rows["호두 롤"]["href"], "/products/cake-001/")
        self.assertEqual(rows["녹차 롤"]["href"], "/products/cake-002/")
        detail = self.client.get(rows["호두 롤"]["href"])
        self.assertEqual(detail.status_code, 200)
        self.assertIn("호두 롤", _html(detail), "링크를 따라간 상세 화면에 그 상품이 보여야 한다")

    # 기능: 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 (R7) · F-CATALOG-007 · T-CATALOG-007-FUNC-001
    # 경우: 본점 3 + 강남점 4, 리뷰 4점 1개 → 처음 「7개」 · 「4.0 (1)」, 본점 8로 바꾸고 리뷰 5점 추가 뒤 → 「12개」 · 「4.5 (2)」
    def test_r7_changes_show_on_next_request(self):
        cake = make_category("케이크", "cake", 1)
        main, gangnam = make_store("본점"), make_store("강남점")
        product = make_product("호두 롤", cake, stocks=[(main, 3), (gangnam, 4)], reviews=[4])
        for url in ("/products/", "/products/?category=cake"):
            first = by_name(self.rows(url))["호두 롤"]
            self.assertEqual((first["stock"], first["rating"]), ("7개", "4.0 (1)"), f"{url} 처음 값")
        Stock.objects.filter(store=main, product=product).update(quantity=8)  # 본점 재고 3 → 8
        Review.objects.create(product=product, rating=5)
        for url in ("/products/", "/products/?category=cake"):
            again = by_name(self.rows(url))["호두 롤"]
            self.assertEqual(again["stock"], "12개", f"{url}: 본점 3 → 8로 바꾼 뒤 → 「{again['stock']}」(정답 「12개」 = 8 + 4)")
            self.assertEqual(again["rating"], "4.5 (2)", f"{url}: 리뷰 5점을 더한 뒤 → 「{again['rating']}」(정답 「4.5 (2)」)")

    # 기능: 종류 필터로 목록을 좁히고, 목록 위에 상품 수와 종류별 상품 수를 보인다 (R8) · F-CATALOG-008 · T-CATALOG-008-FUNC-001
    # 경우: 케이크 판매 중 2 + 판매 중지 1, 식빵 1 → 케이크 선택 2줄 · 「2개」 / 전체 「3개」 · 「케이크 (2)」 · 「식빵 (1)」 / 없는 종류 → 404
    def test_r8_category_filter_and_counts(self):
        cake = make_category("케이크", "cake", 1)
        bread = make_category("식빵", "bread", 2)
        make_product("녹차 롤", cake)
        make_product("호두 롤", cake)
        make_product("단종 롤", cake, is_active=False)
        make_product("우유 식빵", bread)
        in_cake = self.client.get("/products/?category=cake")
        self.assertEqual(sorted(names(read_rows(in_cake.content))), ["녹차 롤", "호두 롤"])
        self.assertEqual(re.search(r'id="row-count">\s*(\d+)개', _html(in_cake)).group(1), "2", "케이크 목록 위 상품 수는 2개")
        everything = _html(self.client.get("/products/"))
        self.assertEqual(re.search(r'id="row-count">\s*(\d+)개', everything).group(1), "3", "전체 목록 위 상품 수는 3개")
        self.assertIn("케이크 (2)", everything, "종류 필터의 케이크 개수는 판매 중 2개")
        self.assertIn("식빵 (1)", everything, "종류 필터의 식빵 개수는 1개")
        self.assertEqual(self.client.get("/products/?category=nothing").status_code, 404)

    # 기능: 골드 회원에게는 목록에 회원가(정가에서 할인율만큼 깎고 10원 미만 버림)가 보이고, 일반 회원에게는 정가만 보인다 (R9) · F-PRICING-009 · T-PRICING-009-FUNC-001
    # 경우: 정가 4,350 · 5,000 · 2,990, 골드(할인율 10%) → 「3,910원」 · 「4,500원」 · 「2,690원」 / 일반 → 회원가 칸 없음, 정가만
    def test_r9_member_price_column(self):
        cake = make_category("케이크", "cake", 1)
        for name, price in (("호두 롤", 4350), ("오천 롤", 5000), ("녹차 롤", 2990)):
            make_product(name, cake, price=price)
        rate = settings.MEMBER_DISCOUNT_RATES["gold"]  # 할인율은 운영 설정 한 곳에서 읽는다(업무 규칙 2 제약 1)

        def member_price(price):  # rules-2 P2: 정가 × (100 − 할인율) ÷ 100, 10원 미만 버림
            discounted = price * (100 - rate) // 100
            return f"{discounted - discounted % 10:,}원"

        set_tier(self.client, "gold")
        gold = by_name(self.rows())
        for name, price in (("호두 롤", 4350), ("오천 롤", 5000), ("녹차 롤", 2990)):
            self.assertEqual(gold[name]["price"], f"{price:,}원", f"{name} 정가")
            self.assertEqual(gold[name]["member_price"], member_price(price), f"{name} 골드 회원가 → 「{gold[name].get('member_price')}」")
        set_tier(self.client, "basic")
        basic = by_name(self.rows())
        for name, price in (("호두 롤", 4350), ("오천 롤", 5000), ("녹차 롤", 2990)):
            self.assertNotIn("member_price", basic[name], f"{name}: 일반 회원 목록에 회원가 칸이 보이면 안 된다")
            self.assertEqual(basic[name]["price"], f"{price:,}원")
