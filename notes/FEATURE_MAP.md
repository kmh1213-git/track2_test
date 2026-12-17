# 기능 · 코드 · 테스트 매핑

고칠 때 「이 파일을 바꾸면 어느 기능이 영향을 받고, 그 기능은 어느 테스트가 지키나」를 찾는 표다. 한 행 = 기능 하나.

- 열: 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름 (경우 → 정답)) | 검증 기준 번호
- ID 규칙은 CLAUDE.md 「이름 규칙」을 따른다. 테스트 파일에는 같은 ID가 테스트 바로 위 주석 두 줄(`# 기능: …`, `# 경우: …`)로 적혀 있다.
- 「경우 → 정답」은 테스트 본문의 데이터를 그대로 옮긴 것이다(`notes/keep-N.md`의 정답 데이터셋과 같은 말). 여러 경우는 ` / `로 잇는다.
- 코드 칸의 「공용」 = 다른 화면도 실행하는 코드다. 공용 코드를 바꾸면 이 표의 한 줄만이 아니라 영향받는 화면의 테스트를 모두 돌린다.
- 이 표는 두 담당이 직접 쓰지 않는다. 담당의 보고를 받아 메인 대화가 한 번에 적는다(CLAUDE.md 「공통 규칙」).
- `catalog/tests/ids.py`의 검사(`manage.py test catalog.tests.test_1_ids`)가 이 표와 테스트 주석이 어긋나면 잡는다. 표를 고치면 테스트 주석도 함께 고친다(반대도 같다).
- 쓰는 법(선별 규칙): 바뀐 파일을 「코드」 칸에서 찾는다 → 그 행의 테스트만 `manage.py test <라벨>`로 먼저 돌린다. 라벨은 「테스트」 칸의 이름이다(예: `catalog.tests.test_1_features.ProductListFeatures.test_r4_stock_sums_open_stores_only`). 파일이 이 표에 없거나 「공용」이면 전부 돌리고, 끝에는 늘 `check.py all`을 돌린다.
- 문제 2 · 3의 행은 그 문제의 3단계(기능 중심 테스트)를 마친 뒤에 적는다. 아래 두 표는 아직 비어 있다(테스트 칸이 빈 행은 ID 검사가 건너뛴다).

## 문제 1 — 상품 목록

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름 (경우 → 정답)) | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | `catalog/views.py:product_list` | T-CATALOG-001-FUNC-001 → test_r1_only_active_products_are_listed (판매 중 3(녹차 롤 · 호두 롤 · 우유 식빵) + 판매 중지 1(단종 롤) → 3줄(단종 롤 없음) · 케이크만 보면 녹차 롤, 호두 롤)<br>T-CATALOG-001-FUNC-002 → test_r1_category_with_only_inactive_products_is_empty (판매 중지 상품만 있는 종류 → 0줄) | R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | `catalog/views.py:product_list` | T-CATALOG-002-FUNC-001 → test_r2_category_order_then_name_order (케이크(순서 1) 호두 롤 · 녹차 롤 + 식빵(순서 2) 우유 식빵 → 녹차 롤, 호두 롤, 우유 식빵) | R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | `catalog/views.py:_ingredient_text` · `catalog/views.py:_list_rows` | T-CATALOG-003-FUNC-001 → test_r3_ingredients_sorted_limited_to_three (재료 0 · 2 · 3 · 4 · 5개(넣는 순서는 가나다순이 아님) → 「」 / 「밀가루, 호두」 / 「밀가루, 버터, 호두」 / 「밀가루, 버터, 설탕 외 1개」 / 「달걀, 밀가루, 버터 외 2개」) | R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | `catalog/views.py:_list_rows` | T-CATALOG-004-FUNC-001 → test_r4_stock_sums_open_stores_only (영업 3 · 4 + 휴업 10 → 「7개」 / 영업 0 + 휴업 5 → 「품절」 / 영업 1 + 휴업 9 → 「1개」 / 영업 0 → 「품절」 / 재고 행 없음 → 「품절」) | R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | `catalog/views.py:_rating_text` · `catalog/views.py:_list_rows` | T-CATALOG-005-FUNC-001 → test_r5_rating_average_excludes_hidden_and_rounds_half_up (숨김 1점 + 4 · 4 · 5 · 4 → 「4.3 (4)」 / 4×19 + 5×6 → 「4.2 (25)」 / 4 · 4 · 5 → 「4.3 (3)」 / 4 · 4 · 4 · 4 · 5 → 「4.2 (5)」 / 4 · 5 → 「4.5 (2)」 / 리뷰 없음 → 「리뷰 없음」 / 숨김만 → 「리뷰 없음」) | R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | `templates/catalog/product_list.html` · `catalog/urls.py` | T-CATALOG-006-FUNC-001 → test_r6_name_links_to_detail (호두 롤(slug cake-001) · 녹차 롤(slug cake-002) → 주소 /products/cake-001/ · /products/cake-002/, 상세 화면이 열린다) | R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | `catalog/views.py:product_list` | T-CATALOG-007-FUNC-001 → test_r7_changes_show_on_next_request (본점 3 + 강남점 4, 리뷰 4점 1개 → 처음 「7개」 · 「4.0 (1)」, 본점 8로 바꾸고 리뷰 5점 추가 뒤 → 「12개」 · 「4.5 (2)」) | R7 |
| F-CATALOG-008 | 종류 필터로 목록을 좁히고, 목록 위에 상품 수와 종류별 상품 수를 보인다 | `catalog/views.py:product_list` · `catalog/views.py:category_nav`(공용 — 홈도 쓴다) · `templates/catalog/product_list.html` | T-CATALOG-008-FUNC-001 → test_r8_category_filter_and_counts (케이크 판매 중 2 + 판매 중지 1, 식빵 1 → 케이크 선택 2줄 · 「2개」 / 전체 「3개」 · 「케이크 (2)」 · 「식빵 (1)」 / 없는 종류 → 404) | R8 |
| F-PRICING-009 | 골드 회원에게는 목록에 회원가(정가에서 할인율만큼 깎고 10원 미만 버림)가 보이고, 일반 회원에게는 정가만 보인다 | `templates/catalog/product_list.html` · `catalog/templatetags/member.py:member_price` · `catalog/context_processors.py:member`(공용 — 모든 화면) | T-PRICING-009-FUNC-001 → test_r9_member_price_column (정가 4,350 · 5,000 · 2,990, 골드(할인율 10%) → 「3,910원」 · 「4,500원」 · 「2,690원」 / 일반 → 회원가 칸 없음, 정가만) | R9 |
| F-CATALOG-010 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | `catalog/views.py:product_list` | T-CATALOG-010-REG-001 → test_g1_query_count_does_not_grow_with_products (상품 5개 → 25개로 늘림 → 쿼리 수 증가 0 · 8개 이하) | G1 |
| F-COMMON-001 | 홈 · 상품 목록 · 종류별 목록 · 상품 상세 화면이 열린다 | `bakery/urls.py`(공용) · `catalog/urls.py`(공용) | T-COMMON-001-FUNC-001 → test_pages_open (홈 · 상품 목록 · 케이크 목록 · 상품 상세 → 응답 200) | 공통 |

## 문제 2 — 골드 회원 금액 (2단계 원인 분석까지, 테스트 칸은 3단계에 채움)

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름 (경우 → 정답)) | 검증 기준 번호 |
|---|---|---|---|---|
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | `catalog/templatetags/member.py:member_price` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` | T-PRICING-001-FUNC-001 → test_p1_basic_tier_sees_list_price (정가 4,350 일반 → 「4,350원」 · 배너 없음 / 같은 상품 골드 → 「3,910원」 / 일반, 정가 2,995 3개 → 단가 「2,995원」 · 줄 금액 「8,985원」 · 배너 없음) | P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | `catalog/templatetags/member.py:member_price` · `catalog/templatetags/member.py:discount_rate` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` | T-PRICING-002-FUNC-001 → test_p2_gold_price_rounds_down (정가 4,350(버릴 끝자리 있음) → 「3,910원」 / 정가 5,000(버릴 끝자리 없음) → 「4,500원」) | P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` | T-PRICING-003-FUNC-001 → test_p3_line_total_and_order_total (골드 주문, 회원가 3,910원 상품 2개 → 줄 금액 「7,820원」 / 3,910원 2개 + 4,500원 1개 → 주문 금액 「12,320원」) | P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | `templates/partials/header_extra.html` (공용 — base.html 경유 모든 화면 머리글) · `catalog/templatetags/member.py:member_rate` | T-PRICING-004-FUNC-001 → test_p4_banner_shows_applied_rate (할인율 10%인 골드 등급 → 「골드 회원 10% 할인」) | P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:order_create` | T-PRICING-005-REG-001 → test_c1_cart_unit_matches_detail_price (골드, 정가 4,350 호두 깜빠뉴 2개 → 장바구니 단가 「3,910원」(= 상세 회원가) · 장바구니 합계 「7,820원」(= 주문 금액)) | C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | `catalog/shop_views.py` · `catalog/templatetags/member.py:member_price` · `templates/partials/header_extra.html` (공용) · `bakery/settings.py` (공용) | T-PRICING-006-REG-001 → test_g1_screens_follow_rate_setting (할인율 15%(테스트 안에서만) → 목록 · 상세 · 장바구니 · 주문 「3,690원」 / 헤더 배너 「골드 회원 15% 할인」) | G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | `catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html` (공용) · `bakery/settings.py` (공용) | T-PRICING-007-REG-001 → test_g2_rate_read_in_one_place_without_literals (앱 코드의 할인율 설정 참조 → 1곳 / 화면 코드에 적은 할인 숫자 · 문구(0.9 · 10%) → 0곳) | G2 |

## 문제 3 — 픽업 예약 (2단계 원인 분석까지, 테스트 칸은 3단계에 채움)

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름 (경우 → 정답)) | 검증 기준 번호 |
|---|---|---|---|---|
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | `reservations/views.py:reservation_new` (저장 · 알림) | T-PICKUP-001-FUNC-001 → test_ok_valid_reservation_saves_one_reservation_and_one_notification (12-02(수) 11:00, 2개 → 「예약 완료: 확인 번호 P00001」 · 예약 1건 · 알림 1건) | OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | `reservations/views.py:reservation_new` (영업시간 분기) | T-PICKUP-002-FUNC-001 → test_rp2_business_hours_until_30_min_before_close (19:30 → 예약 완료 / 19:31 → 「픽업 시각은 08:00~19:30 사이여야 합니다.」 / 08:00 → 예약 완료 / 07:59 → 같은 안내로 거절) | RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | `reservations/views.py:reservation_new` (2시간 분기) | T-PICKUP-003-FUNC-001 → test_rp3_two_hours_ahead (지금 14:00, 16:00 → 예약 완료 / 15:59 → 「픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다.」) | RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | `reservations/views.py:reservation_new` (날짜 범위 분기) | T-PICKUP-004-FUNC-001 → test_rp4_within_seven_days (12-08(7일째) → 예약 완료 / 12-09(8일째) → 「픽업은 오늘부터 7일 이내로만 예약할 수 있습니다.」 / 11-30(어제) → 같은 안내로 거절) | RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | `reservations/views.py:reservation_new` (수량 분기) | T-PICKUP-005-FUNC-001 → test_rp5_quantity_one_to_ten (1개 → 예약 완료 / 10개 → 예약 완료 / 11개 → 「한 번에 1~10개까지 예약할 수 있습니다.」 / 0개 → 같은 안내로 거절) | RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | `reservations/views.py:reservation_new` (하루 합계 · 한도 분기) | T-PICKUP-006-FUNC-001 → test_rp6_same_time_over_limit_rejected (한도 12, 11:00에 10개가 있을 때 같은 11:00에 2개 → 예약 완료 / 3개 → 「선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개).」) | RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | `reservations/views.py:reservation_new` (if/elif 사슬 전체) | T-PICKUP-007-FUNC-001 → test_prio_highest_priority_message_only (12-09 07:00 11개 → 수량 안내 / 12-09 07:00 2개 → 날짜 안내 / 12-01 07:00 2개 → 영업시간 안내 / 한도 12에 12-01 16:00 10개가 있을 때 15:00 3개 → 2시간 안내) | PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | `reservations/views.py:reservation_new` (휴무 요일 분기) | T-PICKUP-008-REG-001 → test_c1_closed_weekday_rejects_and_other_days_accepted (12-07(월) 11:00 → 「선택한 날(월요일)은 본점 휴무일입니다.」 거절 / 12-06(일) 11:00 → 예약 완료 / 12-08(화) 11:00 → 예약 완료) | C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | `reservations/views.py:reservation_new` (하루 합계 분기) | T-PICKUP-009-REG-001 → test_c2_daily_limit_sums_all_times (한도 12, 12-02 11:00에 10개가 있을 때 12:00에 3개 → 「선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개).」 거절 / 12:00에 2개 → 예약 완료 / 12-03 11:00에 10개가 있을 때 12-02 12:00에 10개 → 예약 완료) | C2 |
