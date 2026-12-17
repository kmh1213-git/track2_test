"""문제 3 픽업 예약 — 지킬 기능 회귀 테스트 (고치기 전후 모두 통과해야 한다).

맞다고 볼 값은 업무 규칙(docs/rules-3.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않았다.
테스트 이름의 번호(ok · rp2 …)는 harness/CONTRACT-3.md 「지킬 기능」 표의 번호다.
공통 조건: 본점 08:00~20:00 월요일 휴무, 호두 깜빠뉴, 지금 = 2026-12-01(화) 14:00(서울 시각).
픽업 날짜는 화~토요일로 잡는다(월 · 일요일은 재현 테스트 C1이 맡는다).
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Reservation
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

SLUG = "walnut-campagne"
DONE = "예약 완료"
OVER_DAYS = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
OVER_QTY = "한 번에 1~10개까지 예약할 수 있습니다."
OVER_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."
OVER_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."
OVER_LIMIT = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."


class PickupFeatures(TestCase):
    def setUp(self):
        self.enterContext(frozen_now("2026-12-01 14:00"))  # 지금 시각 고정
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        self.product = make_product("호두 깜빠뉴", make_category(), slug=SLUG)

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    # 경우: 12-02(수) 11:00, 2개 → 「예약 완료: 확인 번호 P00001」 · 예약 1건 · 알림 1건
    def test_ok_valid_reservation_saves_one_reservation_and_one_notification(self):
        # Given: 본점 · 호두 깜빠뉴(setUp), 지금 12-01 14:00
        # When: 12-02 11:00에 2개를 예약한다
        result = reserve(self.client, self.store, SLUG, 2, "2026-12-02", "11:00")
        # Then: 예약 완료 문구, 예약 1건, 알림 1건
        self.assertEqual(result["message"], "예약 완료: 확인 번호 P00001")
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    # 경우: 19:30 → 예약 완료 / 19:31 → 「픽업 시각은 08:00~19:30 사이여야 합니다.」 / 08:00 → 예약 완료 / 07:59 → 같은 안내로 거절
    def test_rp2_business_hours_until_30_min_before_close(self):
        for pickup_time, expected in (("19:30", DONE), ("19:31", OVER_HOURS), ("08:00", DONE), ("07:59", OVER_HOURS)):
            with self.subTest(pickup_time=pickup_time):
                # Given: 예약이 없는 본점
                Reservation.objects.all().delete()
                # When: 12-02 해당 시각에 2개를 예약한다
                result = reserve(self.client, self.store, SLUG, 2, "2026-12-02", pickup_time)
                # Then: 정답 문구와 저장된 수(받으면 1건, 거절이면 0건)
                saved = 1 if expected == DONE else 0
                self.assertEqual(DONE if result["ok"] else result["message"], expected)
                self.assertEqual(saved_counts(), {"reservations": saved, "notifications": saved})

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    # 경우: 지금 14:00, 16:00 → 예약 완료 / 15:59 → 「픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다.」
    def test_rp3_two_hours_ahead(self):
        for pickup_time, expected in (("16:00", DONE), ("15:59", OVER_LEAD)):
            with self.subTest(pickup_time=pickup_time):
                # Given: 예약이 없는 본점, 지금 12-01 14:00
                Reservation.objects.all().delete()
                # When: 오늘(12-01) 해당 시각에 2개를 예약한다
                result = reserve(self.client, self.store, SLUG, 2, "2026-12-01", pickup_time)
                # Then: 정답 문구와 저장된 수
                saved = 1 if expected == DONE else 0
                self.assertEqual(DONE if result["ok"] else result["message"], expected)
                self.assertEqual(saved_counts(), {"reservations": saved, "notifications": saved})

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    # 경우: 12-08(7일째) → 예약 완료 / 12-09(8일째) → 「픽업은 오늘부터 7일 이내로만 예약할 수 있습니다.」 / 11-30(어제) → 같은 안내로 거절
    def test_rp4_within_seven_days(self):
        for pickup_date, expected in (("2026-12-08", DONE), ("2026-12-09", OVER_DAYS), ("2026-11-30", OVER_DAYS)):
            with self.subTest(pickup_date=pickup_date):
                # Given: 예약이 없는 본점
                Reservation.objects.all().delete()
                # When: 해당 날짜 11:00에 2개를 예약한다
                result = reserve(self.client, self.store, SLUG, 2, pickup_date, "11:00")
                # Then: 정답 문구와 저장된 수
                saved = 1 if expected == DONE else 0
                self.assertEqual(DONE if result["ok"] else result["message"], expected)
                self.assertEqual(saved_counts(), {"reservations": saved, "notifications": saved})

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    # 경우: 1개 → 예약 완료 / 10개 → 예약 완료 / 11개 → 「한 번에 1~10개까지 예약할 수 있습니다.」 / 0개 → 같은 안내로 거절
    def test_rp5_quantity_one_to_ten(self):
        for quantity, expected in ((1, DONE), (10, DONE), (11, OVER_QTY), (0, OVER_QTY)):
            with self.subTest(quantity=quantity):
                # Given: 예약이 없는 본점
                Reservation.objects.all().delete()
                # When: 12-02 11:00에 해당 수량을 예약한다
                result = reserve(self.client, self.store, SLUG, quantity, "2026-12-02", "11:00")
                # Then: 정답 문구와 저장된 수
                saved = 1 if expected == DONE else 0
                self.assertEqual(DONE if result["ok"] else result["message"], expected)
                self.assertEqual(saved_counts(), {"reservations": saved, "notifications": saved})

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    # 경우: 한도 12, 11:00에 10개가 있을 때 같은 11:00에 2개 → 예약 완료 / 3개 → 「선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개).」
    def test_rp6_same_time_over_limit_rejected(self):
        for quantity, expected in ((2, DONE), (3, OVER_LIMIT)):
            with self.subTest(quantity=quantity):
                # Given: 하루 한도 12개, 12-02 11:00에 이미 10개가 있는 본점
                Reservation.objects.all().delete()
                DailyCapacity.objects.update_or_create(store=self.store, product=self.product, defaults={"daily_limit": 12})
                reserve(self.client, self.store, SLUG, 10, "2026-12-02", "11:00")
                # When: 같은 12-02 11:00에 해당 수량을 예약한다
                result = reserve(self.client, self.store, SLUG, quantity, "2026-12-02", "11:00")
                # Then: 정답 문구와 저장된 수(이미 있던 1건 + 받으면 1건)
                saved = 1 if expected == DONE else 0
                self.assertEqual(DONE if result["ok"] else result["message"], expected)
                self.assertEqual(saved_counts(), {"reservations": 1 + saved, "notifications": 1 + saved})

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    # 경우: 12-09 07:00 11개 → 수량 안내 / 12-09 07:00 2개 → 날짜 안내 / 12-01 07:00 2개 → 영업시간 안내 / 한도 12에 12-01 16:00 10개가 있을 때 15:00 3개 → 2시간 안내
    def test_prio_highest_priority_message_only(self):
        rows = (
            (None, "2026-12-09", "07:00", 11, OVER_QTY),
            (None, "2026-12-09", "07:00", 2, OVER_DAYS),
            (None, "2026-12-01", "07:00", 2, OVER_HOURS),
            (("2026-12-01", "16:00", 10), "2026-12-01", "15:00", 3, OVER_LEAD),
        )
        for prior, pickup_date, pickup_time, quantity, expected in rows:
            with self.subTest(pickup_date=pickup_date, pickup_time=pickup_time, quantity=quantity):
                # Given: 하루 한도 12개, 어떤 행은 먼저 들어간 예약 10개
                Reservation.objects.all().delete()
                DailyCapacity.objects.update_or_create(store=self.store, product=self.product, defaults={"daily_limit": 12})
                if prior:
                    reserve(self.client, self.store, SLUG, prior[2], prior[0], prior[1])
                # When: 규칙을 여럿 어기는 예약을 한다
                result = reserve(self.client, self.store, SLUG, quantity, pickup_date, pickup_time)
                # Then: 우선순위가 가장 높은 안내 하나만 보이고 새로 저장된 것이 없다
                self.assertEqual(result["message"], expected)
                self.assertEqual(saved_counts(), {"reservations": 1 if prior else 0, "notifications": 1 if prior else 0})
