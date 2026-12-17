"""상품 목록 표의 회원가 칸에 쓰는 템플릿 필터.

    {% load member %}
    {{ product.price|member_price:member_tier|won }}
"""

from django import template
from django.conf import settings

register = template.Library()


def discount_rate(tier):
    """회원 등급의 할인율(%). 할인율은 설정 한 곳에서만 읽는다."""
    return settings.MEMBER_DISCOUNT_RATES[tier]


@register.filter
def member_price(price, tier):
    """정가와 회원 등급으로 화면에 보일 회원가(원)를 계산한다. 목록 · 상세 · 장바구니 · 주문이 함께 쓴다."""
    discounted = price * (100 - discount_rate(tier)) // 100
    return discounted - discounted % 10  # 10원 미만 버림


@register.simple_tag
def member_rate(tier):
    """헤더 배너 같은 곳에 적을 할인율(%)."""
    return discount_rate(tier)
