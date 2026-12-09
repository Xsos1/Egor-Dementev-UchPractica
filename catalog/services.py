from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from .models import OrderItem

TRAINING_DATE = date(2027, 6, 1)
PREV_MONTH_START = date(2027, 5, 1)
PREV_MONTH_END = date(2027, 5, 31)
DISCOUNT = Decimal("0.25")

def is_in_previous_month_orders(product_id: int) -> bool:
    """Проверяет, был ли товар в заказах за май 2027."""
    return OrderItem.objects.filter(
        product_variant__product_id=product_id,
        order__order_date__range=(PREV_MONTH_START.isoformat(), PREV_MONTH_END.isoformat()),
    ).exists()

def calc_price(product) -> Decimal:
    """Считает цену со скидкой 25% или без нее."""
    base = Decimal(str(product.base_price))
    if is_in_previous_month_orders(product.id):
        return base.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return (base * (1 - DISCOUNT)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def stock_label(total_stock: int) -> str:
    """Возвращает текстовое описание остатка."""
    if total_stock > 5:
        return "много"
    if total_stock >= 0:
        return "мало"
    return "нет"

def needs_highlight(total_stock: int) -> bool:
    """Нужно ли подсвечивать карточку (остаток от 0 до 3)."""
    return 0 <= total_stock <= 3

# --- Добавь в конец catalog/services.py ---

def get_current_user(request):
    """Возвращает объект User из БД по ID, сохраненному в сессии."""
    from .models import User
    user_id = request.session.get('user_id')
    if user_id:
        try:
            return User.objects.select_related('role').get(id=user_id)
        except User.DoesNotExist:
            return None
    return None

def get_cart(request):
    """Возвращает текущую корзину из сессии."""
    return request.session.get('cart', {})

def save_cart(request, cart):
    """Сохраняет корзину в сессию."""
    request.session['cart'] = cart
    request.session.modified = True

def clear_cart(request):
    """Очищает корзину."""
    if 'cart' in request.session:
        del request.session['cart']
        request.session.modified = True

def check_role(user, allowed_roles):
    if not user:
        return False
    return user.role.name in allowed_roles