# 원인 분석 2 — 골드 회원 금액이 화면마다 다르다

문제 2 담당 서브에이전트(analyze-cause 절차)가 코드를 읽고 쓴 분석이다. 코드는 고치지 않았다. 메인 대화가 핵심 줄(`catalog/shop_views.py:17-19 · 68-70 · 91-92` · `templates/partials/header_extra.html:11`)을 직접 열어 확인했다. 근거는 `docs/request-2.md` · `docs/rules-2.md` · `notes/problems.md` 「요청 2」 · `harness/CONTRACT-2.md` 「재현」과 직접 읽은 코드다.

**결론:** 골드 회원가 계산이 `catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html`에 따로 흩어져 있다. 장바구니만 0.9를 곱한 뒤 끝자리를 10원 단위로 **반올림**해 3,920원이 나온다(규칙 P2는 버림). 설정 `MEMBER_DISCOUNT_RATES`를 읽는 곳은 2곳뿐이다.

## 1. 따라간 길

| 화면 | 주소 → 뷰 → 템플릿 | 값을 만드는 곳 | 설정을 읽나 |
|---|---|---|---|
| 목록 | `/products/` → `views.product_list` → `product_list.html:22` | `templatetags/member.py:16-18` (`member_price` 필터) | 읽음 (`member.py:16`) |
| 상세 | `urls.py:10` → `shop_views.product_detail` → `product_detail.html:9` | `shop_views.py:17-19` | 읽음 (`shop_views.py:17`) |
| 장바구니 | `urls.py:12` → `shop_views.cart_view` → `cart.html:13` | `shop_views.py:68-70` | 안 읽음, `0.9`를 적음 |
| 주문 | `urls.py:15` → `shop_views.order_create` → `order_complete.html:12` | `shop_views.py:91-92` | 안 읽음, `0.9`를 적음 |
| 배너 | `base.html:57` → `header_extra.html:11` | 글자 「골드 회원 10% 할인」 | 안 읽음, 문구를 적음 |

등급은 `context_processors.py:7`이 세션에서 읽어 모든 화면에 `member_tier`로 준다. 세션은 signed_cookies(`settings.py:31`)라 DB를 쓰지 않는다.

## 2. 계산과 잰 값 (호두 깜빠뉴 정가 4,350원, 골드)

| 화면 | 코드 계산 | 계산값 | 잰 값 (`harness/results/2/measure-repro.json`) |
|---|---|---|---|
| 상세 | `4350 × (100−10) // 100 = 3915`, `3915 − 3915 % 10` | 3,910원 | 3,910원 (일치) |
| 목록 | 상세와 같은 식 (`member.py:17-18`) | 3,910원 | 3,910원 (일치) |
| 장바구니 | `Decimal(4350 × 0.9).quantize(Decimal("1E1"), ROUND_HALF_UP)` — 3915.0을 10원 단위로 반올림하면 391.5E1이 392E1이 된다 | **3,920원** (2개 줄 금액 7,840원) | 3,920원 / 7,840원 (일치) |
| 주문 | `int(4350 × 0.9) // 10 * 10 = 3915 // 10 * 10` | 3,910원 (2개 7,820원) | 3,910원 / 7,820원 (일치) |
| 배너 | 글자 그대로 | 「골드 회원 10% 할인」 | 같음 (일치) |

원인은 장바구니가 일의 자리를 반올림(HALF_UP, 3,915 → 3,920)한다는 점이다. 규칙은 버림(3,915 → 3,910)이다. 이 두 금액 3,910원과 3,920원은 위 계산식으로 다시 나온다.

15%로 바꾼 측정값(`measure-repro.json` raw.screens_15)은 목록 · 상세 3,690원, 장바구니 3,920원, 주문 3,910원, 배너 10%다. 목록 · 상세만 설정을 따라가므로 설정 반영은 2/5다. 주문은 `0.9`가 고정이라 15%를 따라가지 않는다.

> 추측: `4350 * 0.9`의 부동소수점 값을 직접 실행해 확인하지 않았다. 잰 값 3,920원이 3915 이상이라는 것과 일치한다.

## 3. 15%로 바꾸는 데 고칠 곳 — 4곳

| # | 파일:줄 | 이유 |
|---|---|---|
| 1 | `bakery/settings.py:69` | 설정 1곳(`gold: 10` → 15). 운영팀이 하는 일이고 개발에서는 바꾸지 않는다(제약 3) |
| 2 | `catalog/shop_views.py:70` | 장바구니가 `0.9`를 직접 적고 반올림한다. 설정을 따르지 않는다 |
| 3 | `catalog/shop_views.py:92` | 주문이 `0.9`를 직접 적는다. 설정을 따르지 않는다 |
| 4 | `templates/partials/header_extra.html:11` | 배너 문구가 「10%」 글자다 |

설정 1곳에 설정을 따르지 않는 3곳을 더한 4곳이다. 재현 기록(`CONTRACT-2.md` 재현 아래 줄의 「설정 반영 2/5」)과 `measure-repro.json`의 「15%로 바꿀 곳 4」(설정 참조 2 · 하드코딩 3), 직접 센 숫자가 같다. 설정을 읽는 곳 2개(`shop_views.py:17` · `member.py:16`)는 이미 설정을 따라가므로 고칠 곳이 아니다.

## 4. 고치는 방법 두 가지

| | 방법 A | 방법 B (추천) |
|---|---|---|
| 내용 | 새 파일 `catalog/pricing.py`에 회원가 함수와 할인율 읽기를 모은다. `member.py` · `shop_views.py`가 그것을 가져다 쓰고 배너도 태그로 읽는다 | 목록이 이미 쓰는 `member_price` 함수(`member.py:14`)를 `shop_views.py`가 가져다 쓴다. 상세 · 장바구니 · 주문의 자체 계산을 지운다. 같은 `member.py`에 할인율을 읽는 템플릿 태그를 더해 배너에 쓴다 |
| 바꾸는 파일 | `catalog/pricing.py`(새) · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html` = 4개 | `catalog/shop_views.py` · `catalog/templatetags/member.py` · `templates/partials/header_extra.html` = 3개 |
| 영향받는 화면 | 목록 · 상세 · 장바구니 · 주문 · 모든 화면 머리글 | 같다 |
| 단점 | 파일이 하나 더 생긴다 | 뷰가 템플릿 태그 모듈을 가져다 쓰는 모양이 조금 어색하다 |
| 제약 | 제약 1 · 2 · 3 · 4 모두 지킴 | 제약 1 · 2 · 3 · 4 모두 지킴 |

**추천: 방법 B.** 바꾸는 파일이 적고, 모든 화면이 실행하는 `context_processors.py`를 바꾸지 않아도 된다. 화면에 보이는 금액 형식은 그대로 두고 설정값은 바꾸지 않는다. 계산이 한 함수로 모여 설정 참조가 한 줄기로 줄고 화면 코드의 `0.9` · 「10%」가 없어진다. 방법 A가 구조상 더 깔끔하지만, 두 방법의 파일 수 차이와 영향이 작은 쪽을 우선했다.

## 5. 쓰는 곳 검색 결과

| 검색어 | 찾은 곳 | 판단 |
|---|---|---|
| `member_price`(필터 · 함수) | `catalog/templatetags/member.py:14` · `templates/catalog/product_list.html:2,22` · `catalog/tests/test_1_features.py:172` | 목록 전용. 바꾸지 않고 `shop_views.py`가 가져다 쓴다 |
| `shop_views` | `catalog/urls.py:3,10-16` · `harness/core/harness_check.py:42` | 다른 앱 폴더는 쓰지 않는다 |
| `MEMBER_DISCOUNT_RATES` | `bakery/settings.py:69` · `shop_views.py:17` · `member.py:16` · `catalog/tests/test_1_features.py:176` · `harness/problems/p2_member_price.py` | 설정 참조 2곳(앱 코드) |
| `header_extra` | `templates/base.html:57` | 모든 화면에 끼워 넣는다. `templates/reservations/new.html` · `done.html`도 `base`를 상속한다 |
| `context_processors.member` | `bakery/settings.py:43` | 모든 화면의 공용 코드. 바꾸지 않는다 |
| `0.9` · `10%` | `shop_views.py:69-70,92` · `header_extra.html:11` | 하드코딩 3곳 |

## 6. 영향 범위

| 바꿀 코드 | 영향을 받는 기능 | 근거 |
|---|---|---|
| `shop_views.py:cart_view` | 장바구니의 골드 단가 · 줄 금액 · 합계 (P2 · P3 · C1) | `urls.py:12` · `cart.html:13` |
| `shop_views.py:order_create` | 주문 완료의 골드 단가 · 합계 (P2 · P3) | `urls.py:15` · `order_complete.html:12` |
| `shop_views.py:product_detail` | 상세의 골드 회원가 (P2) | `urls.py:10` · `product_detail.html:9` |
| `templatetags/member.py:member_price` | 목록의 골드 회원가 칸 (P2) · 일반 등급 정가 (P1) | `product_list.html:2,22` · `test_1_features.py:172` |
| `header_extra.html` 배너 줄 | 모든 화면 머리글 배너 (P4), 픽업 예약 화면에도 보임 | `base.html:57` |

`notes/keep-2.md`에는 P1 예시만 있다. P2 · P3 · P4와 위 기능은 3단계에서 체크리스트에 더해야 한다. ★ 후보는 P2 · P3 · P4(바꿀 코드가 계산하는 값)다. 목록의 회원가 칸(문제 1의 `F-PRICING-009`)은 `member.py`를 바꾸므로 영향을 받는다.

## 7. 건드리지 않을 파일

`bakery/settings.py`(제약 3) · `catalog/context_processors.py`(공용) · `templates/catalog/product_list.html` · `product_detail.html` · `cart.html` · `order_complete.html`(값만 읽는다) · `templates/base.html` · `catalog/models.py` · `catalog/seeding.py` · `bakery/diagnostics.py`

## 8. 추측으로 남긴 것

- `4350 * 0.9`의 부동소수점 값과 `quantize`의 내부 처리는 직접 실행하지 않았다(잰 값과 일치).
- 방법 B의 새 템플릿 태그가 `header_extra.html`에서 문제없이 동작하는지는 코드를 고치지 않아 확인하지 못했다.
