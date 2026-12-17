"""문제 3 픽업 예약 — 문제 재현 테스트 (고치기 전에는 실패가 정상, 고친 뒤 통과해야 한다).

지금 화면의 결과(월요일 예약 완료 · 한도를 넘긴 예약 완료)를 정답으로 옮겨 적지 않았다. 정답은 docs/rules-3.md(RP1 · RP6)로 계산했다.
테스트 이름의 번호(c1 · c2)는 harness/CONTRACT-3.md 「재현 테스트」 표의 번호다.
공통 조건: 본점 08:00~20:00 월요일 휴무, 호두 깜빠뉴, 지금 = 2026-12-01(화) 14:00(서울 시각).
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

SLUG = "walnut-campagne"
DONE = "예약 완료"
CLOSED_MONDAY = "선택한 날(월요일)은 본점 휴무일입니다."
OVER_LIMIT = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."


class PickupProblem(TestCase):
    def setUp(self):
        self.enterContext(frozen_now("2026-12-01 14:00"))  # 지금 시각 고정
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.product = make_product("호두 깜빠뉴", make_category(), slug=SLUG)

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    # 경우: 12-07(월) 11:00 → 「선택한 날(월요일)은 본점 휴무일입니다.」 거절 / 12-06(일) 11:00 → 예약 완료 / 12-08(화) 11:00 → 예약 완료
    def test_c1_closed_weekday_rejects_and_other_days_accepted(self):
        for pickup_date, expected in (("2026-12-07", CLOSED_MONDAY), ("2026-12-06", DONE), ("2026-12-08", DONE)):
            with self.subTest(pickup_date=pickup_date):
                # Given: 월요일 휴무인 본점, 예약이 없다
                Reservation.objects.all().delete()
                # When: 해당 날짜 11:00에 2개를 예약한다
                result = reserve(self.client, self.store, SLUG, 2, pickup_date, "11:00")
                # Then: 정답 문구와 저장된 수(받으면 1건, 거절이면 0건)
                saved = 1 if expected == DONE else 0
                self.assertEqual(DONE if result["ok"] else result["message"], expected)
                self.assertEqual(saved_counts(), {"reservations": saved, "notifications": saved})

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    # 경우: 한도 12, 12-02 11:00에 10개가 있을 때 12:00에 3개 → 「선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개).」 거절 / 12:00에 2개 → 예약 완료 / 12-03 11:00에 10개가 있을 때 12-02 12:00에 10개 → 예약 완료
    def test_c2_daily_limit_sums_all_times(self):
        rows = (
            ("2026-12-02", 3, OVER_LIMIT),
            ("2026-12-02", 2, DONE),
            ("2026-12-03", 10, DONE),
        )
        for prior_date, quantity, expected in rows:
            with self.subTest(prior_date=prior_date, quantity=quantity):
                # Given: 하루 한도 12개, prior_date 11:00에 이미 10개가 있는 본점
                Reservation.objects.all().delete()
                DailyCapacity.objects.update_or_create(store=self.store, product=self.product, defaults={"daily_limit": 12})
                reserve(self.client, self.store, SLUG, 10, prior_date, "11:00")
                # When: 12-02 12:00에 해당 수량을 예약한다
                result = reserve(self.client, self.store, SLUG, quantity, "2026-12-02", "12:00")
                # Then: 정답 문구와 저장된 수(이미 있던 1건 + 받으면 1건)
                saved = 1 if expected == DONE else 0
                self.assertEqual(DONE if result["ok"] else result["message"], expected)
                self.assertEqual(saved_counts(), {"reservations": 1 + saved, "notifications": 1 + saved})
