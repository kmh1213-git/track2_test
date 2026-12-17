# 원인 분석 1 — 상품 목록이 점점 느려진다

코드는 고치지 않았다. 근거는 `docs/request-1.md` · `docs/rules-1.md` · `notes/problems.md` · `harness/CONTRACT-1.md` 「재현」 표와 직접 읽은 코드다.

## 1. 요청을 따라간 길

`/products/` → `bakery/urls.py:5` → `catalog/urls.py:9` → `catalog/views.py:27` `product_list` → `templates/catalog/product_list.html` → `catalog/models.py` 의 `Product` 속성들.

| 단계 | 코드 | 하는 일 | 쿼리 |
|---|---|---|---|
| 뷰 | `views.py:29` | 판매 중 상품을 종류 순서 · 이름순으로 가져온다. `select_related`/`prefetch_related` 없음 | 1 |
| 뷰 | `views.py:33` | `?category=`가 있을 때만 종류 1개 조회 | 0 또는 1 |
| 뷰 | `views.py:37` · `views.py:11` | 종류 필터용 종류 · 판매 중 상품 수 (annotate 1번) | 1 |
| 세션 · 컨텍스트 | `context_processors.py:6` | 세션은 서명한 쿠키(`settings.py` `SESSION_ENGINE`)라 DB를 안 본다 | 0 |
| 템플릿 | `product_list.html:20` `product.category.name` | 상품마다 종류를 따로 조회(지연 로딩) | **상품당 1** |
| 템플릿 | `product_list.html:23` → `models.py:54` `ingredient_names` | `self.ingredients.order_by("name")` — 새 쿼리 | **상품당 1** |
| 템플릿 | `product_list.html:24` → `models.py:62` `stock_total` | `self.stocks.filter(...).aggregate(...)` — 새 쿼리 | **상품당 1** |
| 템플릿 | `product_list.html:27` → `models.py:68` `rating_summary` | `self.reviews.filter(...).aggregate(...)` — **한 줄에서 두 번 호출**(`== '리뷰 없음'` 비교와 값 출력) | **상품당 2** |

`{{ products|length }}`(`product_list.html:5`)와 `{% for %}`는 같은 쿼리셋 결과를 재사용하므로 추가 쿼리가 없다.

## 2. 왜 느린가 — 계산한 쿼리 수와 잰 숫자

상품마다 5개(종류 1 + 재료 1 + 재고 1 + 별점 2) + 고정분(상품 목록 1 + 종류 필터 1 + 선택 종류 0~1).

| 화면 | 코드로 계산한 쿼리 수 | 잰 쿼리 수 | 맞나 |
|---|---|---|---|
| `?category=cake` | 20 × 5 + (1 + 1 + 1) = 103 | 103 | 맞다 |
| `?category=bread` | 120 × 5 + 3 = 603 | 603 | 맞다 |
| 전체 | 600 × 5 + (1 + 1) = 3,002 | 3,002 | 맞다 |

세 화면 모두 정확히 일치하므로 원인으로 본다. **원인: 상품마다 조회하는 코드(N+1) — 템플릿이 상품 한 줄을 그릴 때마다 모델 속성 4개가 각자 DB를 다시 부른다.** 시간도 쿼리에 비례한다(1,860.6ms ÷ 3,002 ≈ 0.62ms/쿼리, 케이크 64.8ms ÷ 103 ≈ 0.63ms/쿼리).

> 모델 속성은 `self.ingredients.order_by(...)` · `self.stocks.filter(...)` · `self.reviews.filter(...)`처럼 호출할 때마다 새 쿼리를 만드는 꼴이라, 뷰에서 `prefetch_related`만 붙여도 줄지 않는다(미리 가져온 결과를 건너뛴다). — 코드로 읽은 사실이고 직접 실행해 보지는 않았다(추측 아님, 단 실행 확인은 4단계).

## 3. 고치는 방법 두 가지

둘 다 화면 값 · 형식(R1~R7)과 제약 1 · 2(한 화면에 모두 · 결과 저장 금지)를 그대로 지킨다. 쿼리는 요청마다 새로 읽는 것뿐이라 R7도 지킨다.

| | 방법 A: 뷰에서 한꺼번에 읽어 행을 만든다 | 방법 B: 모델 속성이 미리 읽은 결과를 쓰게 한다 |
|---|---|---|
| 내용 | `product_list`가 상품(`select_related("category")`)과 재료 · 영업 매장 재고합 · 숨김 제외 별점합/개수를 각각 한 번에 읽고, 템플릿이 쓰는 이름(`slug` · `name` · `category.name` · `price` · `ingredient_names` · `stock_total` · `rating_summary`)을 가진 행 객체로 묶어 넘긴다 | 뷰는 `select_related` + `Prefetch`(재료 이름순 · 재고+매장 · 숨김 아닌 리뷰)를 붙이고, `models.py`의 세 속성이 `.filter()` 대신 `.all()`을 순회해 파이썬에서 계산한다 |
| 바꾸는 파일 | `catalog/views.py` **1개** | `catalog/views.py` · `catalog/models.py` **2개** |
| 템플릿 | 그대로 | 그대로 |
| 고친 뒤 쿼리 수(예상) | 약 6~7개, 상품 수와 무관 | 약 6~7개, 상품 수와 무관 |
| 함께 영향받는 화면 | 없음(상품 목록만) | 상품 상세의 별점(`product_detail.html:21`이 `rating_summary`를 쓴다) |
| 단점 | R3 · R4 · R5(반올림 포함) 계산을 뷰에도 한 번 더 적게 된다(상세 화면은 모델 속성을 계속 쓴다). 규칙이 두 곳에 있게 된다 | 속성이 미리 읽은 결과를 쓰는 경우와 아닌 경우 두 갈래가 생긴다 |

**추천: 방법 A.** 바꾸는 파일이 1개이고 화면은 목록 하나만 영향을 받는다. 규칙 중복(R5 반올림을 `ROUND_HALF_UP`으로 한 번 더 쓴다)은 테스트가 값으로 지킨다. 방법 B가 더 정석에 가깝다고 보면 B를 고를 수 있다 — 그러면 수정 파일이 2개가 되고 상세 화면의 별점도 테스트로 지켜야 한다(사람이 정한다).

방법 A 구현 때 조심할 것(코드 근거):
- 재고 · 리뷰를 한 쿼리에서 둘 다 조인해 `Sum`하면 행이 곱해져 값이 틀린다(재고 N행 × 리뷰 M행). 별도 쿼리로 읽는다.
- 상품 id 600개를 `IN (...)`에 넣지 말고, 목록과 같은 조건(`product__is_active=True` · 선택 종류)으로 거른다.
- R5는 숨김 리뷰를 뺀 합 ÷ 개수를 `ROUND_HALF_UP`으로 소수 첫째 자리까지(Python `round` 금지 — `rules-1.md` 「용어」), 보이는 리뷰가 없으면 「리뷰 없음」.
- R3은 재료 이름 가나다순 3개 + 「외 N개」, R4는 `store__is_open=True`만 합산하고 합이 0이면 템플릿이 「품절」을 보인다.
- 정렬(`views.py:29` 종류 `display_order`, 이름)과 `?category=` 처리는 그대로 둔다.

## 3-1. 왜 이 파일인가 — 쓰는 곳을 검색한 결과 (Grep, `.venv` 제외, tests · harness 포함)

| 검색어 | 찾은 곳 | 뜻 |
|---|---|---|
| `product_list`(뷰 함수) | `catalog/urls.py:9` 한 곳이 연결. `views.py:27`이 정의. 템플릿의 `{% url 'catalog:product_list' %}`(`base.html:54` · `home.html:11,13` · `order_complete.html:20` · `product_detail.html:5` · `product_list.html:7,9`)는 주소 링크일 뿐 뷰 코드를 부르지 않는다 | 뷰를 바꿔도 영향받는 화면은 `/products/` 하나 |
| `catalog/product_list.html` | `views.py:40` 한 곳 | 이 템플릿은 목록 뷰 전용 |
| `category_nav` | `views.py:22`(홈) · `views.py:37`(목록) | 홈과 나눠 쓰는 함수라 바꾸지 않는다 |
| `ingredient_names` | `product_list.html:23` 한 곳(정의 `models.py:52`) | 쓰는 곳이 목록뿐 |
| `stock_total` | `product_list.html:24` 한 곳(정의 `models.py:60`) | 쓰는 곳이 목록뿐 |
| `rating_summary` | `product_list.html:27`(2번) · **`product_detail.html:21`**(정의 `models.py:66`) | 모델을 바꾸면 상세 화면의 별점까지 영향 |
| `.ingredients` · `.stocks` · `.reviews` | `models.py:54,62,68`(목록용 속성) · `shop_views.py:24-26`(상세용 자체 쿼리) · 테스트 도구 `factories.py:48` · seed | 상세는 모델 속성이 아니라 자기 쿼리를 쓴다. 속성 3개 중 별점만 상세가 공유 |
| `product.category` | `product_list.html:20` · `product_detail.html:5,8` · `reservations/new.html:15` | 종류 지연 로딩은 목록에서만 문제. 다른 화면은 쿼리 수 문제가 아니라 이번에 안 건드린다 |
| 문제 1 허용 후보(`harness/problems/p1_product_list.py:18`) | `catalog/views.py` · `catalog/models.py` · `templates/catalog/product_list.html` | 고칠 수 있는 파일이 이 셋이라는 근거 — 이 중 어느 것이 최소인지 위 검색으로 가린다 |

### 파일별 판단

| 파일 | 바꾸면 | 판단 |
|---|---|---|
| `catalog/views.py` | 상품 쿼리를 만드는 유일한 곳(`views.py:29`). `/products/`만 영향 | **수정** — 쿼리를 모으는 자리이면서 영향이 목록에 그친다 |
| `catalog/models.py` | 속성 3개 중 `rating_summary`는 상세도 쓴다 | 방법 B에서만 수정. 방법 A에서는 안 건드린다 |
| `templates/catalog/product_list.html` | 속성 이름만 읽는다. 템플릿에서는 쿼리를 묶을 수 없다 | 안 건드린다 |
| `catalog/shop_views.py` | 상세 · 장바구니 · 주문. 목록 코드와 공유하는 것이 없다 | 안 건드린다 |

## 4. 영향 범위

바꿀 코드: `catalog/views.py`의 `product_list`(방법 A). `category_nav`는 홈(`views.py:22`)도 쓰므로 건드리지 않는다.

| 기능 | 근거 | 지킬 기능 체크리스트에 있나 |
|---|---|---|
| 판매 중인 상품만 보인다 (R1) | `views.py:29` | 예시 한 줄뿐, 없음 |
| 종류 순 · 이름 가나다순 (R2) | `views.py:29` | 없음 |
| 주요 재료 3개 + 「외 N개」 (R3) | `product_list.html:23`, 값은 뷰가 계산하게 됨 | 없음 |
| 영업 매장 재고합 · 「품절」 (R4) | `product_list.html:24-26` | 예시(품절)만 있음 |
| 별점 평균 · 리뷰 수 · 「리뷰 없음」 (R5) | `product_list.html:27` | 없음 |
| 상품명 → 상세 링크 (R6) | `product_list.html:19` (`product.slug`) | 없음 |
| 재고 · 리뷰 변경이 다음 요청에 바로 보인다 (R7) | 뷰가 요청마다 읽는다 | 없음 |
| 종류 필터로 목록을 좁힌다 · 목록 위 「N개」 | `views.py:31-34`, `product_list.html:5` | 없음 (새 기능) |
| 회원 등급별 회원가 칸 | `product_list.html:22` (`product.price` 사용) | 없음 (새 기능, 문제 2와 맞닿음) |
| 종류 필터의 종류별 판매 중 상품 수 | `product_list.html:9`, `views.py:9` (바꾸지 않음) | 없음 (새 기능) |

함께 영향받는 화면: 방법 A는 없음. 방법 B를 고르면 상품 상세(`/products/<slug>/`)의 별점이 더해진다.

## 5. 건드리지 않을 파일

`catalog/models.py`(방법 B를 고르지 않는 한) · `templates/catalog/product_list.html` · `catalog/shop_views.py` · `catalog/seeding.py` · `bakery/diagnostics.py` · `docs/` · `harness/`의 `.py` · 제공 테스트 도구.
