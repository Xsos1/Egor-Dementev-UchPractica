from django.shortcuts import render

# Create your views here.
from django.shortcuts import render
from .models import Product
from .services import calc_price, stock_label, needs_highlight


def index(request):
    items = []
    # Получаем все товары и сразу подтягиваем связанные данные (категории, производителей)
    products = Product.objects.select_related("category", "manufacturer", "material").all()

    for p in products:
        # Считаем суммарный остаток по всем исполнениям
        total_stock = sum(pv.stock_qty for pv in p.productvariant_set.all())

        items.append({
            "name": p.name,
            "manufacturer": p.manufacturer.name,
            "category": p.category.name,
            "material": p.material.name,
            "image": p.image_path,
            "price": calc_price(p),
            "stock_label": stock_label(total_stock),
            "highlight": needs_highlight(total_stock),
        })

    return render(request, "catalog/index.html", {"items": items})