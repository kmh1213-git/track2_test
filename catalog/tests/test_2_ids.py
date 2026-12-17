"""문제 2 ID 검사 — 기능 ID · 테스트 ID · 매핑(notes/FEATURE_MAP.md) · 테스트 주석이 어긋나지 않는지 본다. 공통 로직은 catalog/tests/ids.py.

문제 2의 테스트 파일(test_2_features.py · test_2_problem.py)이 아직 없으면 검사할 테스트가 없어 통과한다.
테스트 칸이 빈 매핑 행(아직 테스트를 만들기 전인 기능)도 건너뛴다.
"""

from django.test import SimpleTestCase

from catalog.tests import ids

CONTRACT = """\
## 지킬 기능 (회귀 테스트)

| 번호 | 지킬 기능 | 테스트 데이터 | 값 |
|---|---|---|---|
| P4 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | | |
"""

TESTS = """\
class Sample:
    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-001 · T-PRICING-001-FUNC-001
    # 경우: 할인율 10% → 「골드 회원 10% 할인」
    def test_p4_banner_shows_applied_rate(self):
        pass
"""

MAPPING = """\
## 문제 2 — 견본

| 기능 ID | 기능 | 코드 | 테스트(ID → 이름 (경우 → 정답)) | 검증 기준 번호 |
|---|---|---|---|---|
| F-PRICING-001 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | header_extra.html | T-PRICING-001-FUNC-001 → test_p4_banner_shows_applied_rate (할인율 10% → 「골드 회원 10% 할인」) | P4 |
"""


def run(tests=TESTS, mapping=MAPPING):
    return ids.check({"sample_tests.py": tests}, mapping, CONTRACT, 2)


class Problem2Ids(SimpleTestCase):
    def test_ids_problem2_real_files_are_consistent(self):
        self.assertEqual(ids.check_problem(2), [], "문제 2 테스트 주석 · 매핑 · 검증 기준이 어긋나 있다")

    def test_ids_problem2_good_sample_passes(self):
        self.assertEqual(run(), [])

    def test_ids_problem2_empty_test_cell_is_skipped(self):
        mapping = MAPPING + "| F-PRICING-002 | 아직 테스트가 없는 기능 | views.py | | P2 |\n"
        self.assertEqual(run(mapping=mapping), [])

    def test_ids_problem2_catches_missing_mapping_row(self):
        errors = run(mapping="## 문제 2 — 견본\n")
        self.assertTrue(any("매핑에 없다" in e for e in errors), errors)

    def test_ids_problem2_catches_duplicate_test_id(self):
        errors = run(tests=TESTS + TESTS.replace("test_p4_banner_shows_applied_rate", "test_p4_other"))
        self.assertTrue(any("중복" in e for e in errors), errors)

    def test_ids_problem2_catches_bad_id_format(self):
        errors = run(tests=TESTS.replace("T-PRICING-001-FUNC-001", "T-PRICING-1-FUNC-1"))
        self.assertTrue(any("형식이 아니다" in e for e in errors), errors)
