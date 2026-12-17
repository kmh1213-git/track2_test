"""문제 3 ID 검사 — 기능 ID · 테스트 ID · 매핑(notes/FEATURE_MAP.md) · 테스트 주석이 어긋나지 않는지 본다. 공통 로직은 catalog/tests/ids.py.

문제 3의 테스트 파일(test_3_features.py · test_3_problem.py)이 아직 없으면 검사할 테스트가 없어 통과한다.
테스트 칸이 빈 매핑 행(아직 테스트를 만들기 전인 기능)도 건너뛴다.
"""

from django.test import SimpleTestCase

from catalog.tests import ids

CONTRACT = """\
## 지킬 기능 (회귀 테스트)

| 번호 | 지킬 기능 | 테스트 데이터 | 값 |
|---|---|---|---|
| RP6 | 하루 한도를 넘는 예약은 남은 수량을 안내하고 거절한다 | | |

## 재현 테스트 (재현)

| 번호 | 문제 | 테스트 데이터 | 통과 조건 |
|---|---|---|---|
| C1 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | | |
"""

TESTS = """\
class Sample:
    # 기능: 하루 한도를 넘는 예약은 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    # 경우: 한도 12개, 10개가 있을 때 3개 → 「남은 수량 2개」 거절
    def test_rp6_over_limit_rejected(self):
        pass

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-002 · T-PICKUP-002-REG-001
    # 경우: 월요일 → 휴무 안내로 거절 / 일요일 → 예약 완료
    def test_c1_closed_day(self):
        pass
"""

MAPPING = """\
## 문제 3 — 견본

| 기능 ID | 기능 | 코드 | 테스트(ID → 이름 (경우 → 정답)) | 검증 기준 번호 |
|---|---|---|---|---|
| F-PICKUP-001 | 하루 한도를 넘는 예약은 남은 수량을 안내하고 거절한다 | reservations/views.py | T-PICKUP-001-FUNC-001 → test_rp6_over_limit_rejected (한도 12개, 10개가 있을 때 3개 → 「남은 수량 2개」 거절) | RP6 |
| F-PICKUP-002 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | reservations/views.py | T-PICKUP-002-REG-001 → test_c1_closed_day (월요일 → 휴무 안내로 거절 / 일요일 → 예약 완료) | C1 |
"""


def run(tests=TESTS, mapping=MAPPING):
    return ids.check({"sample_tests.py": tests}, mapping, CONTRACT, 3)


class Problem3Ids(SimpleTestCase):
    def test_ids_problem3_real_files_are_consistent(self):
        self.assertEqual(ids.check_problem(3), [], "문제 3 테스트 주석 · 매핑 · 검증 기준이 어긋나 있다")

    def test_ids_problem3_good_sample_passes(self):
        self.assertEqual(run(), [])

    def test_ids_problem3_empty_test_cell_is_skipped(self):
        mapping = MAPPING + "| F-PICKUP-003 | 아직 테스트가 없는 기능 | reservations/views.py | | RP3 |\n"
        self.assertEqual(run(mapping=mapping), [])

    def test_ids_problem3_catches_mapping_that_differs_from_comment(self):
        errors = run(mapping=MAPPING.replace("test_c1_closed_day", "test_c1_other_name"))
        self.assertTrue(any("함수 이름이 테스트와 다르다" in e for e in errors), errors)

    def test_ids_problem3_catches_wrong_type_for_reproduction(self):
        errors = run(tests=TESTS.replace("T-PICKUP-002-REG-001", "T-PICKUP-002-FUNC-001"))
        self.assertTrue(any("종류가 REG" in e for e in errors), errors)

    def test_ids_problem3_catches_missing_case_line(self):
        errors = run(tests=TESTS.replace("    # 경우: 월요일 → 휴무 안내로 거절 / 일요일 → 예약 완료\n", ""))
        self.assertTrue(any("경우 줄 없음" in e for e in errors), errors)
