"""catalog/tests/ids.py 자체 테스트 — 어긋남을 잡는 경우와 통과하는 경우.

작은 견본 글(검증 기준 · 테스트 파일 · 매핑)로 검사 함수를 돌린다. 마지막 테스트는 저장소의 실제 문제 1 파일을 검사한다.
"""

from django.test import SimpleTestCase

from catalog.tests import ids

CONTRACT = """\
## 지킬 기능 (회귀 테스트)

| 번호 | 지킬 기능 | 테스트 데이터 | 값 |
|---|---|---|---|
| R1 | 판매 중인 상품만 보인다 | | |
| R2 | 재고는 영업 매장만 더한다 | | |

## 재현 테스트 (재현)

| 번호 | 문제 | 테스트 데이터 | 통과 조건 |
|---|---|---|---|
| G1 | 쿼리 수가 같다 | | |
"""

TESTS = """\
class Sample:
    # 기능: 판매 중인 상품만 보인다 (R1) · F-CATALOG-001 · T-CATALOG-001-FUNC-001
    # 경우: 판매 중 2 + 중지 1 → 2줄
    def test_r1_active_only(self):
        pass

    # 기능: 재고는 영업 매장만 더한다 (R2) · F-CATALOG-002 · T-CATALOG-002-FUNC-001
    # 경우: 영업 3 + 휴업 10 → 「3개」
    def test_r2_open_only(self):
        pass

    # 기능: 쿼리 수가 같다 (G1) · F-CATALOG-003 · T-CATALOG-003-REG-001
    # 경우: 5개 → 25개 → 증가 0
    def test_g1_same(self):
        pass

    # 기능: 화면이 열린다 (공통) · F-COMMON-001 · T-COMMON-001-FUNC-001
    # 경우: 홈 → 응답 200
    def test_pages_open(self):
        pass
"""

MAPPING = """\
## 문제 1 — 견본

| 기능 ID | 기능 | 코드 | 테스트(ID → 이름 (경우 → 정답)) | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 보인다 | views.py:a | T-CATALOG-001-FUNC-001 → test_r1_active_only (판매 중 2 + 중지 1 → 2줄) | R1 |
| F-CATALOG-002 | 재고는 영업 매장만 더한다 | views.py:b | T-CATALOG-002-FUNC-001 → test_r2_open_only (영업 3 + 휴업 10 → 「3개」) | R2 |
| F-CATALOG-003 | 쿼리 수가 같다 | views.py:a | T-CATALOG-003-REG-001 → test_g1_same (5개 → 25개 → 증가 0) | G1 |
| F-COMMON-001 | 화면이 열린다 | urls.py | T-COMMON-001-FUNC-001 → test_pages_open (홈 → 응답 200) | 공통 |
"""


def run(tests=TESTS, mapping=MAPPING, contract=CONTRACT):
    return ids.check({"sample_tests.py": tests}, mapping, contract, 1)


class IdsSelfCheck(SimpleTestCase):
    def assertCaught(self, errors, expected):
        self.assertTrue(any(expected in e for e in errors), f"「{expected}」를 잡아야 하는데 오류 목록에 없다: {errors}")

    # ---- 통과하는 경우 ----

    def test_ids_good_sample_passes(self):
        self.assertEqual(run(), [])

    def test_ids_mapping_row_without_tests_is_skipped(self):
        mapping = MAPPING + "| F-CATALOG-004 | 아직 테스트가 없는 기능 | views.py:c | | R9 |\n"
        self.assertEqual(run(mapping=mapping), [])

    def test_ids_real_problem1_files_are_consistent(self):
        self.assertEqual(ids.check_problem(1), [], "저장소의 문제 1 테스트 주석 · 매핑 · 검증 기준이 어긋나 있다")

    # ---- 테스트 주석이 틀린 경우 ----

    def test_ids_catches_missing_case_line(self):
        self.assertCaught(run(tests=TESTS.replace("    # 경우: 판매 중 2 + 중지 1 → 2줄\n", "")), "경우 줄 없음")

    def test_ids_catches_case_without_arrow(self):
        self.assertCaught(run(tests=TESTS.replace("판매 중 2 + 중지 1 → 2줄", "판매 중 2 + 중지 1 2줄")), "' → '가 없다")

    def test_ids_catches_missing_feature_line_ids(self):
        bad = TESTS.replace(" · F-CATALOG-001 · T-CATALOG-001-FUNC-001", "")
        self.assertCaught(run(tests=bad), "주석이 없거나 형식이 틀렸다")

    def test_ids_catches_function_name_number_mismatch(self):
        self.assertCaught(run(tests=TESTS.replace("def test_r1_active_only", "def test_r2_active_only")), "함수 이름의 번호")

    def test_ids_catches_feature_and_test_id_mismatch(self):
        self.assertCaught(run(tests=TESTS.replace("T-CATALOG-001-FUNC-001", "T-CATALOG-009-FUNC-001")), "영역 · 번호가 다르다")

    def test_ids_catches_feature_name_differs_from_contract(self):
        self.assertCaught(run(tests=TESTS.replace("# 기능: 판매 중인 상품만 보인다", "# 기능: 판매 상품만 보인다")), "검증 기준 표의 문구")

    def test_ids_catches_number_out_of_table_order(self):
        bad = TESTS.replace("F-CATALOG-002", "F-CATALOG-005").replace("T-CATALOG-002-FUNC-001", "T-CATALOG-005-FUNC-001")
        self.assertCaught(run(tests=bad), "표 순서와 다르다")

    def test_ids_catches_wrong_test_type(self):
        self.assertCaught(run(tests=TESTS.replace("T-CATALOG-003-REG-001", "T-CATALOG-003-FUNC-001")), "종류가 REG")

    def test_ids_catches_duplicate_test_id(self):
        bad = TESTS.replace("F-CATALOG-002 · T-CATALOG-002-FUNC-001", "F-CATALOG-001 · T-CATALOG-001-FUNC-001")
        self.assertCaught(run(tests=bad), "중복")

    # ---- 매핑이 틀린 경우 ----

    def test_ids_catches_test_missing_from_mapping(self):
        lines = [line for line in MAPPING.splitlines(keepends=True) if "test_r2_open_only" not in line]
        self.assertCaught(run(mapping="".join(lines)), "매핑에 없다")

    def test_ids_catches_mapping_test_id_not_in_tests(self):
        self.assertCaught(run(mapping=MAPPING.replace("T-CATALOG-002-FUNC-001", "T-CATALOG-002-FUNC-009")), "테스트 주석에 없다")

    def test_ids_catches_mapping_function_name_mismatch(self):
        self.assertCaught(run(mapping=MAPPING.replace("test_r2_open_only", "test_r2_other_name")), "함수 이름이 테스트와 다르다")

    def test_ids_catches_mapping_case_mismatch(self):
        self.assertCaught(run(mapping=MAPPING.replace("영업 3 + 휴업 10 → 「3개」", "영업 3 + 휴업 10 → 「13개」")), "경우 · 정답이 테스트 주석과 다르다")

    def test_ids_catches_mapping_label_mismatch(self):
        bad = MAPPING.replace("(영업 3 + 휴업 10 → 「3개」) | R2 |", "(영업 3 + 휴업 10 → 「3개」) | R1 |")
        self.assertCaught(run(mapping=bad), "검증 기준 번호가 다르다")

    def test_ids_catches_mapping_feature_id_mismatch(self):
        self.assertCaught(run(mapping=MAPPING.replace("| F-CATALOG-002 |", "| F-CATALOG-004 |")), "기능 ID가 다르다")
