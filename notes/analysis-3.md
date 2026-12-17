# 원인 분석 3 — 받으면 안 되는 픽업 예약

문제 3 담당 서브에이전트(analyze-cause 절차)가 코드를 읽고 쓴 분석이다. 코드는 고치지 않았다. 메인 대화가 핵심 줄(`reservations/views.py:51 · 65-68` · `reservations/models.py:14`)을 직접 열어 확인했다. 근거는 `docs/request-3.md` · `docs/rules-3.md` · `notes/problems.md` 「요청 3」 · `harness/CONTRACT-3.md` 「재현」과 직접 읽은 코드다.

**결론:** 서로 다른 원인 둘이다. 둘 다 `reservations/views.py`의 `reservation_new` 안에 있어서 수정 파일은 하나로 끝난다.

## 1. 따라간 길

| 단계 | 코드 | 하는 일 | 값을 만드는 곳 · DB 호출 |
|---|---|---|---|
| URL | `reservations/urls.py:8` | `new/` → `views.reservation_new` | 없음 |
| 뷰: 입력 해석 | `reservations/views.py:30-35` | 매장 · 상품 · 수량 · 날짜 · 시각을 읽는다 | 매장 · 상품 조회 2회 |
| 뷰: 휴무 판정 | `reservations/views.py:51-52` | `int(pickup_date.strftime("%w")) == setting.closed_weekday`면 휴무 거절 | DB 없음. 비교만 한다 |
| 뷰: 한도 판정 | `reservations/views.py:63-70` | 한도(`DailyCapacity` 또는 설정 20)와 `already + quantity`를 비교한다 | 한도 조회 1회, 합계 조회 1회 |
| 모델 | `reservations/models.py:14` | `closed_weekday`는 0=월 … 6=일 | 값은 `seeding.py`와 테스트 도구가 넣는다 |
| 저장 | `reservations/views.py:78-84` | 예약 1건 + 알림 1건 | 거절이면 도달하지 않는다 |
| 현황 표 | `reservations/status.py:15-40` | 저장된 예약을 날짜 · 매장 · 상품별로 더해 보여 줄 뿐이다 | 판단에 쓰이지 않는다 |

## 2. 세 결과를 설명하는 코드와 계산

### 원인 ① 요일 숫자 체계가 어긋난다 (`reservations/views.py:51`)

- `strftime("%w")`는 0=일요일, 1=월요일 … 6=토요일이다.
- `setting.closed_weekday`는 0=월요일 … 6=일요일이다(`models.py:14`, `rules-3.md` RP1).
- 본점의 휴무 값은 0이다.

| 경우 | `%w` | 휴무 값 0과 비교 | 계산한 결과 | 재현 기록 |
|---|---|---|---|---|
| 12-07(월) | 1 | 1 ≠ 0 | 휴무로 보지 않아 예약이 받아진다 | 「예약 완료」, 규칙과 다르다(재현 표 1행) |
| 12-06(일) | 0 | 0 == 0 | 휴무로 보고 거절한다. 문구는 `WEEKDAYS[0]`=「월」이라 「선택한 날(월요일)은 본점 휴무일입니다.」 | 같은 문구로 거절, 규칙과 다르다(재현 표 2행) |

문구가 늘 「월요일」인 것은 `views.py:52`가 `WEEKDAYS[setting.closed_weekday]`를 쓰기 때문이다. 이것은 설정값 기준이라 맞다. 틀린 곳은 51행의 비교다. 하루 어긋난 요일(월→화)이 아니라 「일요일이 휴무로, 월요일이 평일로」 뒤바뀐다.

### 원인 ② 하루 합계가 같은 시각만 센다 (`reservations/views.py:65-68`)

- `Reservation.objects.filter(store=store, product=product, pickup_at=pickup_at)`는 `pickup_at` 정확 일치다.
- 규칙 RP6(`rules-3.md:20`)은 같은 날이면 시각이 달라도 더하라고 한다.

| 경우 | already(코드) | 한도 12와 비교 | 계산한 결과 | 재현 기록 |
|---|---|---|---|---|
| 11:00에 10개 있을 때 12:00에 3개 | 12:00 예약은 0개 → 0 | 0+3 ≤ 12 | 받아진다 | 「예약 완료」, 규칙과 다르다(3행) |
| 11:00에 10개 있을 때 12:00에 2개 | 0 | 0+2 ≤ 12 | 받아진다 | 규칙도 완료(10+2=12), 같다(4행) |
| 12-03 11:00에 10개 있을 때 12-02 12:00에 10개 | 0 | 0+10 ≤ 12 | 받아진다 | 규칙도 완료, 같다(5행) |

요청서의 「11:00 · 12:00에 10개씩 20개」(한도 12인 호두 깜빠뉴)도 이 계산으로 나온다. 12:00의 already가 0이라 한도 12 안에서 받아진다. 한도 값 자체(12 또는 20)는 정상이다(`views.py:63-64`).

## 3. 한 원인인가 둘인가 — 서로 다른 원인이다

| 구분 | 공유 | 따로 |
|---|---|---|
| 요일 판정 | 같은 함수 `reservation_new`, 같은 `if/elif` 사슬(`views.py:47-70`) | 입력은 `closed_weekday`와 `pickup_date`, 틀린 줄은 51 |
| 하루 한도 | 위와 같다 | 입력은 `Reservation.pickup_at`과 한도, 틀린 줄은 65-68 |

- 한쪽만 고쳐도 다른 쪽 증상은 남는다. 두 계산이 서로 독립이다.
- 두 증상이 쓰는 값이 겹치지 않는다. 하나는 `closed_weekday`, 다른 하나는 `Reservation.pickup_at`과 `daily_limit`이다.
- 파일이 겹치는 것은 우연이다. 둘 다 `views.py`의 한 함수 안에 있어서 **수정 파일은 하나**다(방법 B로 가면 둘 이상).

## 4. 고칠 방법 두 가지

제약 1~3(안내 문구 · 우선순위 · 숫자 · 저장은 그대로)을 지킨다.

| | 방법 A (추천) | 방법 B |
|---|---|---|
| 내용 | `views.py`만 고친다. ① 51행 비교를 `pickup_date.weekday()`로 바꾼다 ② 65-68행의 `pickup_at=pickup_at`을 「픽업 날짜 서울 시각 자정 이상 ~ 다음 날 자정 미만」 범위로 바꾼다 | 같은 로직을 `models.py`로 옮긴다(`PickupSetting.is_closed_on(date)`, 날짜별 합계 질의 메서드). 뷰는 그것을 부르기만 한다 |
| 바꾸는 파일 | `reservations/views.py` (1개) | `reservations/views.py` · `reservations/models.py` (2개) |
| 영향받는 화면 | `/reservations/new/`의 접수 판단뿐 | 위와 같다. 모델을 건드려 `status.py`(현황 표) · `seeding.py`와 한 모듈을 나눠 쓴다 |
| 단점 | 판단 로직이 뷰 안에 그대로 남는다 | 파일이 늘고 모델 변경 영향 확인이 더 필요하다. 문제 3 수정치고 크다 |

- 둘 다 화면 값 · 문구를 바꾸지 않는다. 파일이 적은 A를 추천한다.
- 후보에서 뺀 방법: seed 데이터의 `closed_weekday`를 바꾸는 방법(seed를 고칠 수 없다), 안내 문구 · 숫자를 바꾸는 방법(제약 3).
- 주의(추측): 하루 범위를 만들 때 서울 시각 기준으로 자정을 잡아야 한다(`TIME_ZONE="Asia/Seoul"`, `USE_TZ=True`, `bakery/settings.py:59-61`). 저장은 UTC라서 UTC 날짜로 가르면 08:00~09:00 서울 예약이 전날로 묶인다(`status.py` 주석과 같은 이유). 코드를 직접 돌려 확인하지 못했다. 수정 단계에서 테스트로 확인한다.

## 5. 쓰는 곳 검색 결과

| 검색어 | 찾은 곳 | 뜻 |
|---|---|---|
| `reservation_new` | `reservations/urls.py:8`, `reservations/views.py:18` | 호출하는 곳은 URL 한 곳이다 |
| `closed_weekday` | `models.py:14,18`, `views.py:51-52`, `seeding.py:34,43`, `tests/flow.py:5,40,42` | 비교는 views 한 곳에서만 한다. 나머지는 값을 넣거나 보여 준다 |
| `daily_status` | `views.py:13,26,38,74,84`, `status.py:15` | 현황 표는 읽기 전용이고 판단 코드를 공유하지 않는다 |
| `DailyCapacity` | `views.py:12,63`, `status.py:10,21`, `seeding.py`, `models.py:21` | 한도 조회는 뷰와 현황 표가 따로 한다 |
| `RESERVATION_DEFAULT_DAILY_LIMIT` | `settings.py:76`, `views.py:64`, `status.py:34` | 한도 숫자는 건드리지 않는다 |
| `/reservations/new/` | `tests/flow.py:48`, `HELP.md` · `README.md` · docs | 테스트 도구가 같은 주소를 POST한다 |

`reservations/`와 `catalog/` 밖(`templates` · `bakery`)에서 `reservation_new`를 부르는 곳은 없다.

## 6. 영향 범위

| 바꿀 코드 | 영향을 받는 기능 | 근거 | 지킬 기능 |
|---|---|---|---|
| `views.py:reservation_new` 51행 | 휴무 요일은 거절하고 아닌 요일은 받는다 | `views.py:51-52` | C1 (재현) |
| `views.py:reservation_new` 63-70행 | 같은 날 다른 시각 예약을 합쳐 하루 한도를 지킨다 | `views.py:65-70` | RP6, C2 |
| 같은 if/elif 사슬의 나머지 | 수량 · 날짜 범위 · 영업시간 · 2시간 규칙과 우선순위 | `views.py:47-61` | RP5 · RP4 · RP2 · RP3 · PRIO |
| 저장과 알림 | 예약 1건 + 알림 1건, 거절은 0건 | `views.py:72-84` | OK |
| 현황 표(읽기 전용) | 「예약 현황」 합계와 한도 초과 표시 | `status.py:15-40` | 새 기능 |

「새 기능」인 현황 표는 `notes/keep-3.md`에 없다. 테스트로 지켜야 하는 기능 후보다. `keep-3.md`에 있는 것은 RP2 예시 하나뿐이고 나머지는 3단계에서 채운다.

## 7. 건드리지 않을 파일

`reservations/models.py` · `reservations/status.py` · `reservations/urls.py` · `reservations/seeding.py` · `templates/reservations/*.html` · `bakery/settings.py` · `catalog/` 전체 · 제공 테스트 도구

## 8. 추측으로 남긴 것

- 하루 범위의 서울 시각 처리(UTC 저장과의 경계)는 코드를 돌려 확인하지 못했다.
- 재현 표의 「화면 결과」는 이미 채워진 기록에서 읽었고 담당이 다시 재지 않았다(재측정은 직전에 메인 대화가 했고 같았다).
