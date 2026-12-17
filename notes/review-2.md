# 코드 리뷰 2 — 골드 회원 금액 수정

review-diff(포크 서브에이전트)가 `git diff baseline-2`와 검사 출력으로 한 리뷰다. 파일은 고치지 않았고, 이 메모는 메인 대화가 저장했다.

**결론:** 필수 수정은 없다. 범위를 지켰고, 지킬 기능 4개와 재현 3개가 모두 통과하며, 완료 조건 2개가 충족됐다.

## 확인 결과

| 확인 | 결과 | 근거 |
|---|---|---|
| 앱 코드가 승인한 「수정 파일」 안에만 있나 | 통과 | `git status`에 `catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html` 3개만 수정. `[범위] 통과 — baseline-2 뒤 수정 파일 3개 중 3개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로` |
| 원인과 무관한 줄이 섞였나 | 없음 | 3개 파일의 diff 전부가 계산 통합과 배너 할인율 읽기에 쓰인다. `settings.py`는 건드리지 않았다(제약 3) |
| 테스트 데이터에 맞춘 분기나 상수가 있나 | 없음 | 4,350 같은 특정 값이나 등급별 상수 분기가 없다. 계산은 `member_price` 하나다 |
| 지킬 기능 | 통과 | `[회귀 테스트] 4개 중 4개 통과` |
| 영향 범위의 기능 | 통과 | `[영향 범위] 바꿀 코드 5곳 → 영향을 받는 기능 7개 · 그중 테스트가 없는 기능 0개` |
| 제약 1 · 2 (할인율 한 곳, 화면 코드에 숫자 없음) | 통과 | G2 `설정 참조 1곳 · 하드코딩 0곳` |
| 제약 3 (설정값 그대로) | 통과 | `settings.py`가 diff에 없다 |
| 제약 4 (금액 형식 · 화면 구성) | 통과 | 템플릿은 `header_extra.html` 한 줄만 바꿨고 「골드 회원 N% 할인」 형식은 그대로다 |
| 완료 조건 1: 모든 화면의 금액이 P1~P4대로 같다 | 충족 | C1 장바구니 단가 3,910원 · 상세 회원가 3,910원, 합계 7,820원 |
| 완료 조건 2: 설정 한 곳만 바꾸면 다섯 화면이 따라간다 | 충족 | G1 `설정 반영 화면 5/5`, 15%로 바꿀 곳 4곳 → 1곳 |
| 그 밖의 테스트 | 통과 | `test_2_ids.py — 6개 중 6개 통과` |

## 지적

| 구분 | 파일:줄 | 내용 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | 없음 | 없음 |
| 참고 | `catalog/shop_views.py:7` | 뷰가 `templatetags.member`의 `member_price`를 import한다. 방법 B 그대로이고 동작에는 문제가 없다. 템플릿 태그 모듈에 계산 로직이 있어 나중에 계산을 따로 빼면 이 import가 바뀐다 | 지금은 조치 없음 |
| 참고 | `templates/partials/header_extra.html:11` | `{% load member %}`가 `{% if %}` 안에 있어 골드일 때만 로드된다. 지금은 이 조각에서 `member` 라이브러리를 쓰는 곳이 이 한 줄뿐이라 정상이다 | 이 조각에 `member` 태그를 더 쓰게 되면 `{% load %}`를 `{% if %}` 밖으로 옮긴다 |
| 참고 | `catalog/templatetags/member.py:13-16, 25` | `discount_rate` · `member_rate`가 새로 생겼다. `[영향 범위]` 표의 파일 안에 있고 G1 · P4가 실행한다 | 조치 없음 |

## 직접 확인하지 못한 것 (추측)

- 픽업 예약 화면(문제 3)의 골드 배너는 문제 2에 테스트가 없다. `header_extra.html`이 상속으로 들어가므로 같은 문구가 나올 것으로 추측한다.
- 검사 출력의 한글 일부가 깨져 보였다. 판정은 요약 줄만 근거로 했다.
- after 측정은 커밋하지 않은 상태(`baseline-2-dirty`)에서 했다. 도구는 비교가 유효하다고 알렸다.

---

# 두 번째 리뷰 — code-review 절차 (범위: baseline-2 → fixed-2)

서브에이전트가 `.claude/skills/code-review/SKILL.md`의 두 축(표준 · 명세)을 스킬을 다시 부르지 않고 직접 적용한 리뷰다. 이슈 트래커 · 코딩 표준 문서 · 용어집 · 설계 결정 기록은 없어 건너뛰었고, 명세는 `docs/request-2.md` · `docs/rules-2.md` · `harness/CONTRACT-2.md`, 규칙은 `CLAUDE.md`로 봤다. 에이전트는 파일을 쓰지 못해 이 절은 메인 대화가 보고를 옮겨 적었다.

**결론:** 필수 수정 없음. 변경은 명세(P1~P4 · 제약 1~4)와 `CLAUDE.md` 규칙에 맞고 수정 파일 3개 안에 머문다. 참고 2건.

| 축 | 확인한 것 | 결과 | 근거 |
|---|---|---|---|
| Spec | P2: 상세 · 장바구니 · 주문이 목록과 같은 `member_price` 하나를 쓴다(이전에는 상세 버림 · 장바구니 반올림 · 주문 `int(*0.9)`로 제각각) | 충족 | `shop_views.py:7,17,64,86` · `member.py:19-22` |
| Spec | P1: 일반 등급은 정가. 장바구니 · 주문은 `tier == "gold"`일 때만 함수를 부르고 `basic`은 `product.price`를 그대로 쓴다 | 충족 | `shop_views.py:61-66,83-88` · `product_detail.html:9` · `product_list.html:22` |
| Spec | P3: 단가 계산이 한 함수라 장바구니와 주문 값이 같다 | 충족(코드 읽기) | `shop_views.py:64-66,86-88` |
| Spec | P4와 제약 1 · 2: 배너가 `member_rate` 태그로 설정에서 읽는다. 뷰 · 템플릿에 `0.9` · `10%`가 없고 설정을 읽는 곳은 `discount_rate` 한 곳이다 | 충족 | `member.py:13-26` · `header_extra.html:11` |
| Spec | 제약 3 · 4: `settings.py` 그대로, `\|won` 형식과 템플릿 구성 그대로, 배너 문구는 설정 10일 때 이전과 같다 | 충족 | grep · diff |
| Spec | 요청에 없는 동작 변경 | 없음 | diff 전체 |
| Standards | 바뀐 파일 3개가 CONTRACT-2 「수정 파일」과 같다. 테스트 · 하네스 · docs 변경 0건 | 준수 | `git diff --stat baseline-2 fixed-2` |
| Standards | 원인에 직접 관련된 코드만, 테스트 값에 맞춘 분기나 상수 없음 | 준수 | diff |
| Standards | 쓰지 않게 된 import(`Decimal` · `ROUND_HALF_UP` · `settings`)를 지웠다 | 준수 | `shop_views.py:1-7` |
| 실행 | `manage.py test catalog.tests.test_2_features catalog.tests.test_2_problem` | 7개 통과 | 에이전트가 직접 실행 |

| 구분 | 파일:줄 | 내용 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | | |
| 참고 | `catalog/shop_views.py:7` | 뷰가 템플릿 태그 모듈에서 `member_price`를 `discounted_price`라는 별명으로 가져온다. 계산 로직이 `templatetags`에 있어 뷰가 그 모듈에 의존한다. 상세 컨텍스트 키 `"member_price"`는 필터 이름과 같지만 별명 덕에 충돌하지 않는다. 수정 파일을 3개로 제한한 승인 범위 안의 선택이다 | 범위를 넓힐 수 있게 되면 계산 함수를 별도 모듈로 옮긴다. 지금은 조치 없음 |
| 참고 | `catalog/shop_views.py:63,85` | 장바구니 · 주문에 `if tier == "gold"` 분기가 남아 있다. `member_price`는 `basic`에서도 10원 미만을 버리므로 분기를 없애면 P1이 깨질 수 있다. 지금 분기는 그 경로를 막아 올바르다. 상세는 `tier != "basic"`, 장바구니 · 주문은 `== "gold"`로 조건이 달라 등급이 늘면 어긋날 수 있다 | 조치 없음. 등급을 늘릴 때 세 곳의 조건을 함께 맞춘다 |

직접 확인하지 못한 것(추측)
- `tier`가 `basic` · `gold` 밖이거나 설정에 키가 없으면 `KeyError`가 난다. 변경 전 상세 뷰도 같아 새로 생긴 위험이 아니고, 세션 값은 `set_tier`가 걸러 준다. 실행은 하지 않았다.
- `{% load member %}`를 `{% if %}` 안에 둔 것은 파싱 시점에 로드되어 동작한다(테스트 통과로 간접 확인). 스타일상 파일 맨 위가 일반적이나 규칙 위반은 아니다.
- 15%일 때의 개별 값(3,697.5 → 3,690원)은 따로 계산해 확인하지 않았다. `test_2_problem`이 다루고 통과했다.
- `check.py`의 `[범위]`와 `check.py all`은 돌리지 않았다.
