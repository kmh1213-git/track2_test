"""문제 1 상품 목록 — 문제 재현 테스트 (고치기 전에는 실패가 정상, 고친 뒤 통과해야 한다)."""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_category, make_products, make_store

QUERY_LIMIT = 8  # CONTRACT-1 G1: 목록을 한 번 여는 쿼리 수 상한


class ProductListQueries(TestCase):
    def query_count(self):
        with CaptureQueriesContext(connection) as captured:
            response = self.client.get("/products/")
        self.assertEqual(response.status_code, 200)
        return len(captured.captured_queries), response.content.count(b"data-product=")

    # 기능: 목록을 여는 쿼리 수가 상품 수와 무관하다 (G1) · F-CATALOG-010 · T-CATALOG-010-REG-001
    # 경우: 상품 5개 → 25개로 늘림 → 쿼리 수 증가 0 · 8개 이하
    def test_g1_query_count_does_not_grow_with_products(self):
        category = make_category("대량", "bulk", display_order=1)
        stores = [make_store(), make_store(), make_store(is_open=False)]
        make_products(5, category, stores)
        few, few_rows = self.query_count()
        make_products(20, category, stores)
        many, many_rows = self.query_count()
        self.assertEqual((few_rows, many_rows), (5, 25), "화면에 보이는 상품 수가 5개 · 25개여야 비교할 수 있다")
        growth = many - few
        self.assertEqual(
            growth, 0,
            f"상품 {few_rows}개 → 쿼리 {few}개, 상품 {many_rows}개 → 쿼리 {many}개({growth}개 증가)",
        )
        self.assertLessEqual(many, QUERY_LIMIT, f"상품 {many_rows}개 → 쿼리 {many}개(상한 {QUERY_LIMIT}개)")
