"""본사 화면: 홈과 상품 목록. 상품 상세·회원 등급·장바구니·주문 화면은 shop_views.py에 있다."""

from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal
from types import SimpleNamespace

from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404, render

from .models import Category, Product, Review, Stock, Store

INGREDIENT_LIMIT = 3  # 주요 재료로 보이는 최대 개수(R3)


def category_nav():
    """종류 필터에 보여 줄 종류와 판매 중인 상품 수(쿼리 1번)."""
    return Category.objects.annotate(active_count=Count("products", filter=Q(products__is_active=True))).order_by(
        "display_order"
    )


def home(request):
    context = {
        "product_count": Product.objects.filter(is_active=True).count(),
        "store_count": Store.objects.count(),
        "open_store_count": Store.objects.filter(is_open=True).count(),
        "review_count": Review.objects.count(),
        "categories": category_nav(),
    }
    return render(request, "catalog/home.html", context)


def _ingredient_text(names):
    """재료 이름(가나다순)을 최대 3개, 나머지는 '외 N개'로 줄인다. (R3)"""
    if len(names) <= INGREDIENT_LIMIT:
        return ", ".join(names)
    return f"{', '.join(names[:INGREDIENT_LIMIT])} 외 {len(names) - INGREDIENT_LIMIT}개"


def _rating_text(total, count):
    """숨김 리뷰를 뺀 별점 합계와 개수로 '평균 (개수)'를 만든다. 소수 둘째 자리에서 반올림. (R5)"""
    if not count:
        return "리뷰 없음"
    average = (Decimal(total) / Decimal(count)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return f"{average} ({count})"


def _list_rows(products, selected):
    """목록에 보일 상품의 재료 · 재고 · 별점을 상품마다가 아니라 한꺼번에 읽어 표의 행으로 만든다.

    목록과 같은 조건(판매 중 · 선택한 종류)으로 재료 · 재고 · 리뷰를 한 번씩만 읽는다.
    """
    scope = {"product__is_active": True}
    if selected:
        scope["product__category"] = selected

    ingredients = defaultdict(list)
    through = Product.ingredients.through.objects.filter(**scope).order_by("ingredient__name")
    for product_id, name in through.values_list("product_id", "ingredient__name"):
        ingredients[product_id].append(name)

    stocks = {
        row["product_id"]: row["total"]
        for row in Stock.objects.filter(store__is_open=True, **scope)  # 영업 중인 매장만 (R4)
        .values("product_id")
        .annotate(total=Sum("quantity"))
    }
    ratings = {
        row["product_id"]: (row["total"], row["count"])
        for row in Review.objects.filter(is_hidden=False, **scope)  # 숨김 리뷰 제외 (R5)
        .values("product_id")
        .annotate(total=Sum("rating"), count=Count("id"))
    }

    return [
        SimpleNamespace(
            slug=product.slug,
            name=product.name,
            price=product.price,
            category=product.category,
            ingredient_names=_ingredient_text(ingredients[product.pk]),
            stock_total=stocks.get(product.pk, 0),
            rating_summary=_rating_text(*ratings.get(product.pk, (0, 0))),
        )
        for product in products
    ]


def product_list(request):
    """본사 상품 목록. ?category=<slug>로 종류를 고른다. 판매 중지 상품은 보여 주지 않는다(R1)."""
    products = (
        Product.objects.filter(is_active=True)
        .select_related("category")
        .order_by("category__display_order", "name")
    )
    selected = None
    slug = request.GET.get("category")
    if slug:
        selected = get_object_or_404(Category, slug=slug)
        products = products.filter(category=selected)
    context = {
        "products": _list_rows(products, selected),
        "categories": category_nav(),
        "selected": selected,
    }
    return render(request, "catalog/product_list.html", context)
