# 코드 리뷰 3 — 픽업 예약 수정 (비교 기준 fixed-2)

review-diff(포크 서브에이전트)가 `git diff fixed-2`와 테스트로 한 리뷰다. 파일은 고치지 않았고, 이 메모는 메인 대화가 저장했다. `fixed-2`는 문제 2를 고친 커밋(`b4eb665`)이라 문제 3의 변경만 보인다. 테스트는 `baseline-3`에 커밋한 그대로다.

**결론:** 필수 수정은 없다. 수정은 승인한 범위 안에 있고, 기능이 유지되며, 완료 조건을 채웠다.

## 검사 출력 (메인 대화가 `check.py 3 --label after --base fixed-2`로 돌린 것)

- `[회귀 테스트] 7개 중 7개 통과`
- `[재현 테스트] 2개 중 2개 통과`
- `[그 밖의 테스트] test_3_ids.py — 6개 중 6개 통과`
- `[범위] 통과 — fixed-2 뒤 수정 파일 1개 중 1개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로`
- `check.py all`: 문제 1 · 2 · 3 모두 회귀 · 재현 전부 통과

리뷰 에이전트는 `--base`가 `--label after`와 함께만 쓰여서 `[범위]` 줄을 얻지 못했고, 같은 내용을 diff와 `git status`로 직접 확인했다. 위 `[범위]` 줄이 그 공식 출력이다.

## 확인 결과

| 확인 | 결과 | 근거 |
|---|---|---|
| 앱 코드 변경 범위 | 통과 | `git diff fixed-2`의 앱 코드 변경은 `reservations/views.py` 한 파일뿐이다 |
| 테스트 · 도구 · seed · diagnostics | 그대로 | 변경 목록에 없다 |
| 작업 트리 | 깨끗함 | HEAD `ee18217`, `fixed-2`와 `baseline-3`은 `b4eb665` |
| 원인과 무관한 줄 | 없음 | `views.py:51`의 요일 비교와 `views.py:65-71`의 하루 합계 둘뿐이다. 분석의 원인 ① ②에 해당한다 |
| 테스트 데이터에 맞춘 분기 · 상수 | 없음 | diff에 없다 |
| 휴무 요일 | 맞음 | `pickup_date.weekday()`(0=월)를 `closed_weekday`(0=월, `models.py:14`)와 비교한다 |
| 하루 범위 | 맞음 | `make_aware(날짜 00:00)` 이상 ~ 다음 날 00:00 미만. `TIME_ZONE="Asia/Seoul"`, `USE_TZ=True`(`settings.py:59,61`)라 서울 자정이다. UTC로 가르면 생기는 08:00~09:00 예약의 전날 묶임이 없다 |
| 하루 범위 경계 | 이상 없음 | 시작은 `gte`, 끝은 `lt`라 하루 끝이 빠지지 않고 다음 날 자정은 포함되지 않는다. `timezone`은 `views.py:8`에서 import됨 |
| 기능 유지 | 통과 | `manage.py test reservations` 15개 통과, `catalog` 43개 통과. OK · RP2~RP6 · PRIO · C1 · C2 포함 |
| 제약 1~3 | 지켜짐 | 안내 문구와 `if/elif` 순서가 그대로이고 저장 블록은 diff에 없다 |
| 완료 조건 | 충족 | `measure-after.json`(커밋 `ee18217`, dirty 아님)에서 5경우 모두 규칙과 같다 |

## 지적

| 구분 | 파일:줄 | 내용 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | | |
| 참고 | `notes/FEATURE_MAP.md` | `fixed-2` 대비 4줄이 바뀌었다. 문제 2 항목(F-PRICING-002 · 004)의 코드 칸으로, 문제 3과는 무관하다. 앱 코드가 아니라 범위 위반은 아니지만 문제 3 커밋에 섞여 있다 | 의도한 변경이다(참여자가 선택). 그대로 둔다 |
| 참고 | `views.py:65-71` | `pickup_date`를 `timezone.now()`의 현지 날짜와 비교하는 기존 흐름 위에 있다. 이번 수정이 새 경계를 만들지는 않는다 | 조치 필요 없음 |

## 직접 확인하지 못한 것 (추측)

- 일요일 자정 직전이나 월요일 00:00 같은 하루 끝 경계를 직접 실행한 테스트는 보지 못했다. 코드의 `gte` / `lt` 구조로만 판단했다.
- 리뷰 에이전트는 before와의 `[비교]` 줄을 보지 못했다. 그 줄은 위 검사 출력에 있다(규칙과 같은 경우 2 → 5).

---

# 두 번째 리뷰 — code-review 절차 (범위: fixed-2 → 지금 커밋)

서브에이전트가 `.claude/skills/code-review/SKILL.md`의 두 축(표준 · 명세)을 스킬을 다시 부르지 않고 직접 적용한 리뷰다. 이슈 트래커 · 코딩 표준 문서 · 용어집 · 설계 결정 기록은 없어 건너뛰었고, 명세는 `docs/request-3.md` · `docs/rules-3.md` · `harness/CONTRACT-3.md`, 규칙은 `CLAUDE.md`로 봤다. 에이전트는 파일을 쓰지 못해 이 절은 메인 대화가 보고를 옮겨 적었다.

**결론:** 필수 수정 없음. `fixed-2`와 HEAD 사이의 앱 코드 변경은 `reservations/views.py` 한 파일(+7/−2)이고, 두 결함(휴무 요일 체계 · 하루 합계)을 원인에 맞게 일반적으로 고쳤다. 참고 2건.

| 축 | 확인한 것 | 결과 | 근거 |
|---|---|---|---|
| Spec | RP1: `strftime("%w")`(0=일)를 `weekday()`(0=월)로 바꿨다. `closed_weekday`와 `WEEKDAYS` 인덱스가 모두 월부터라 안내 문구의 요일도 맞다 | 충족 | `views.py:51-52` · `rules-3.md:15` |
| Spec | 우선순위 수량 → 날짜 범위 → 휴무 → 영업시간 → 2시간 → 한도 순서가 그대로다 | 충족 | `views.py:47-75` |
| Spec | RP6: `pickup_at` 정확 일치를 `[자정, 다음 날 자정)` 범위로 바꿔 시각이 달라도 더한다. 매장 · 상품 필터가 유지되고 이번 수량은 `already + quantity`로 한 번만 더한다 | 충족 | `views.py:65-74` · `rules-3.md:20,48` |
| Spec | 경계: 같은 날 00:00은 `gte`로 포함, 다음 날 00:00은 `lt`로 제외. `Asia/Seoul` · `USE_TZ=True` · 서머타임 없음이라 `make_aware`가 모호하거나 없는 시각을 만들지 않는다 | 충족 | `views.py:66-67` · `settings.py:59-61` |
| Spec | 안내 문구의 남은 수량 `max(daily_limit - already, 0)`로 음수를 막는다(기존 줄, 이번 변경 아님) | 충족 | `views.py:75` |
| Spec | 제약 2 · 3: 한도 조회, 저장 · 알림 코드, 안내 문구와 숫자가 바뀌지 않았다 | 충족 | `views.py:63-64,83-89` |
| Spec | 요청에 없는 일 | 하지 않음 | diff 전체 |
| Standards | 원인에 직접 관련된 코드만, 테스트 값에 맞춘 분기나 상수 없음, 입력에 일반적이다 | 충족 | `views.py:51,65-69` |
| Standards | 수정 파일 목록(`reservations/views.py`) 안에서만 바뀌었다. 테스트 · 검증 도구 · seed · `diagnostics.py`는 그대로다 | 충족 | `git diff --stat` · `CONTRACT-3.md:39` |
| Standards | 쓰지 않게 된 import · 죽은 코드 없음(`Sum` · `Reservation` · `timezone` · `datetime` 모두 쓰임) | 충족 | `views.py:3-13` |
| 실행 | `manage.py test reservations.tests.test_3_features` | 7개 통과 | 에이전트가 직접 실행 |

| 구분 | 파일:줄 | 내용 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | | |
| 참고 | `reservations/status.py:25-26` | 예약 현황 표도 `timezone.localtime(pickup_at).date()`로 서울 날짜별로 묶는다. 접수 판단의 서울 자정 범위와 같은 기준이라 어긋나지 않는다(읽기만 함) | 조치 없음 |
| 참고 | `reservations/views.py:66-67` | 하루 범위를 만드는 `make_aware` 두 줄이 같은 모양이다. 서머타임이 있는 지역으로 시간대를 바꾸면 모호한 시각 예외 가능성이 생긴다. 지금은 해당 없음 | 조치 없음 |

직접 확인하지 못한 것(추측)
- `check.py` · `measure.py` · `mutate.py`는 돌리지 않았고 `[범위]` 결과는 직접 보지 못했다(위 첫 리뷰의 검사 출력에 있다).
- 서머타임이 있는 시간대에서의 동작은 추측이다. 이 앱은 `Asia/Seoul`이라 적용되지 않는다.
- `notes/FEATURE_MAP.md`의 변경 내용과 `CONTRACT-3.md` 「영향 범위」 표는 정독하지 않았다. 매핑 변경은 범위 위반이 아니라고 판단했다(추측).
