from django.shortcuts import render, redirect
from django.views.decorators.http import require_http_methods
from django.db.models import Q
from datetime import date

# Импортируем все модели
from .models import (
    User, Product, ProductVariant, Category,
    Customer, Order, OrderItem
)

# Импортируем бизнес-логику из services.py
from .services import (
    calc_price, stock_label, needs_highlight,
    get_current_user, get_cart, save_cart, clear_cart, check_role
)


# ==========================================
# АВТОРИЗАЦИЯ (Задание 3)
# ==========================================
@require_http_methods(["GET", "POST"])
def login_view(request):
    if request.method == "POST":
        login_input = request.POST.get("login", "").strip()
        # Ищем пользователя по логину
        user = User.objects.filter(login=login_input).first()
        if user:
            request.session['user_id'] = user.id
            return redirect('index')
        else:
            return render(request, "catalog/login.html", {"error": "Пользователь с таким логином не найден"})
    return render(request, "catalog/login.html")


def logout_view(request):
    request.session.flush()  # Полностью очищаем сессию (включая корзину)
    return redirect('login')


# ==========================================
# ГЛАВНАЯ СТРАНИЦА (Задание 2 и 3)
# ==========================================
def index(request):
    user = get_current_user(request)
    if not user:
        return redirect('login')

    # Получаем параметры из GET-запроса
    search_query = request.GET.get('search', '').strip()
    category_id = request.GET.get('category', '')
    sort_order = request.GET.get('sort', '')

    # Базовый QuerySet
    products = Product.objects.select_related("category", "manufacturer", "material").all()

    # Поиск по наименованию и описанию
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) | Q(description__icontains=search_query)
        )

    # Фильтрация по категории
    if category_id and category_id.isdigit():
        products = products.filter(category_id=int(category_id))

    items = []
    for p in products:
        total_stock = sum(pv.stock_qty for pv in p.productvariant_set.all())
        items.append({
            "id": p.id,
            "name": p.name,
            "manufacturer": p.manufacturer.name,
            "category": p.category.name,
            "material": p.material.name,
            "image": p.image_path,
            "price": calc_price(p),
            "stock_label": stock_label(total_stock),
            "highlight": needs_highlight(total_stock),
        })

    # Сортировка (выполняется в Python, так как цена рассчитывается динамически)
    if sort_order == 'price_asc':
        items.sort(key=lambda x: x['price'])
    elif sort_order == 'price_desc':
        items.sort(key=lambda x: x['price'], reverse=True)

    # Получаем все категории для выпадающего списка
    categories = Category.objects.all()

    # Данные корзины
    cart = get_cart(request)
    cart_count = sum(cart.values()) if cart else 0

    context = {
        "items": items,
        "user": user,
        "categories": categories,
        "search_query": search_query,
        "selected_category": category_id,
        "sort_order": sort_order,
        "cart_count": cart_count,
    }
    return render(request, "catalog/index.html", context)


# ==========================================
# ПРОСМОТР ТОВАРА И КОРЗИНА (Задание 3)
# ==========================================
def product_detail(request, product_id):
    user = get_current_user(request)
    if not user:
        return redirect('login')

    try:
        product = Product.objects.select_related("category", "manufacturer", "material").get(id=product_id)
    except Product.DoesNotExist:
        return render(request, "catalog/error.html", {"message": "Товар не найден"})

    variants = ProductVariant.objects.filter(product=product).select_related('variant')

    return render(request, "catalog/product_detail.html", {
        "product": product,
        "variants": variants,
        "price": calc_price(product),
        "user": user,
        "cart_count": sum(get_cart(request).values()),
    })


def add_to_cart(request, product_id):
    if request.method == 'POST':
        variant_id = request.POST.get('variant_id')
        quantity = int(request.POST.get('quantity', 1))

        cart = get_cart(request)
        cart[str(variant_id)] = cart.get(str(variant_id), 0) + quantity
        save_cart(request, cart)

        return redirect('cart_view')
    return redirect('index')


def cart_view(request):
    user = get_current_user(request)
    if not user:
        return redirect('login')

    cart = get_cart(request)
    cart_items = []
    total_price = 0

    # Перебираем товары в корзине, достаем их из базы и считаем цены
    for variant_id_str, qty in cart.items():
        try:
            pv = ProductVariant.objects.select_related('product', 'variant').get(id=int(variant_id_str))
            price = calc_price(pv.product)
            item_total = price * qty
            total_price += item_total

            cart_items.append({
                'variant_id': pv.id,
                'product_name': pv.product.name,
                'variant_name': pv.variant.name,
                'quantity': qty,
                'price': price,
                'total': item_total
            })
        except ProductVariant.DoesNotExist:
            pass

    return render(request, "catalog/cart.html", {
        "cart_items": cart_items,
        "total_price": total_price,
        "user": user,
        "cart_count": sum(cart.values())
    })


def checkout(request):
    if request.method == 'POST':
        user = get_current_user(request)
        if not user:
            return redirect('login')

        cart = get_cart(request)
        if not cart:
            return redirect('index')

        customer, _ = Customer.objects.get_or_create(
            last_name=user.last_name,
            first_name=user.first_name,
            middle_name=user.middle_name
        )

        last_order = Order.objects.order_by('-order_number').first()
        new_number = (last_order.order_number + 1) if last_order else 7001

        order = Order.objects.create(
            order_number=new_number,
            order_date=date.today().isoformat(),
            customer=customer,
            user=user
        )

        for variant_id_str, qty in cart.items():
            pv = ProductVariant.objects.get(id=int(variant_id_str))
            price = calc_price(pv.product)

            OrderItem.objects.create(
                order=order,
                product_variant=pv,
                quantity=qty,
                unit_price=price
            )
            pv.stock_qty -= qty
            pv.save()

        clear_cart(request)
        return render(request, "catalog/success.html", {"order_number": order.order_number, "user": user})

    return redirect('index')


# ==========================================
# ЗАКАЗЫ (Задание 4)
# ==========================================
def orders_list(request):
    user = get_current_user(request)
    if not check_role(user, ['Менеджер', 'Администратор']):
        return render(request, "catalog/error.html", {"message": "Доступ запрещен"})

    orders = Order.objects.select_related('customer').all().order_by('-order_date')
    return render(request, "catalog/orders_list.html", {
        "orders": orders,
        "user": user,
        "cart_count": sum(get_cart(request).values())
    })


def order_detail(request, order_id):
    user = get_current_user(request)
    if not check_role(user, ['Менеджер', 'Администратор']):
        return render(request, "catalog/error.html", {"message": "Доступ запрещен"})

    try:
        order = Order.objects.select_related('customer', 'user').get(id=order_id)
    except Order.DoesNotExist:
        return render(request, "catalog/error.html", {"message": "Заказ не найден"})

    order_items = OrderItem.objects.filter(order=order).select_related(
        'product_variant__product__manufacturer', 'product_variant__variant'
    )

    total_order_price = sum(item.quantity * item.unit_price for item in order_items)

    # Добавляем каждому item общую стоимость для шаблона
    for item in order_items:
        item.total_price = item.quantity * item.unit_price

    return render(request, "catalog/order_detail.html", {
        "order": order,
        "order_items": order_items,
        "total_order_price": total_order_price,
        "user": user,
    })


def delete_order_item(request, order_id, item_id):
    if request.method == 'POST':
        user = get_current_user(request)
        if not check_role(user, ['Администратор']):
            return render(request, "catalog/error.html", {"message": "Только администратор может удалять позиции"})

        item = OrderItem.objects.filter(id=item_id, order_id=order_id).first()
        if item:
            # Возвращаем остаток на склад
            pv = item.product_variant
            pv.stock_qty += item.quantity
            pv.save()
            item.delete()

        return redirect('order_detail', order_id=order_id)
    return redirect('orders_list')