from django.db import models

# Create your models here.
from django.db import models

class Role(models.Model):
    name = models.TextField(unique=True)
    class Meta:
        managed = False
        db_table = 'roles'

class User(models.Model):
    last_name = models.TextField()
    first_name = models.TextField()
    middle_name = models.TextField()
    login = models.TextField(unique=True)
    role = models.ForeignKey(Role, models.DO_NOTHING)
    class Meta:
        managed = False
        db_table = 'users'

class Customer(models.Model):
    last_name = models.TextField()
    first_name = models.TextField()
    middle_name = models.TextField()
    class Meta:
        managed = False
        db_table = 'customers'

class Category(models.Model):
    name = models.TextField(unique=True)
    class Meta:
        managed = False
        db_table = 'categories'

class Subcategory(models.Model):
    name = models.TextField()
    category = models.ForeignKey(Category, models.DO_NOTHING)
    class Meta:
        managed = False
        db_table = 'subcategories'

class Manufacturer(models.Model):
    name = models.TextField(unique=True)
    class Meta:
        managed = False
        db_table = 'manufacturers'

class Material(models.Model):
    name = models.TextField(unique=True)
    class Meta:
        managed = False
        db_table = 'materials'

class Product(models.Model):
    article = models.TextField(unique=True)
    name = models.TextField(unique=True)
    description = models.TextField(blank=True, null=True)
    image_path = models.TextField(blank=True, null=True)
    base_price = models.DecimalField(max_digits=10, decimal_places=2)
    category = models.ForeignKey(Category, models.DO_NOTHING)
    subcategory = models.ForeignKey(Subcategory, models.DO_NOTHING)
    manufacturer = models.ForeignKey(Manufacturer, models.DO_NOTHING)
    material = models.ForeignKey(Material, models.DO_NOTHING)
    class Meta:
        managed = False
        db_table = 'products'

class Variant(models.Model):
    name = models.TextField(unique=True)
    class Meta:
        managed = False
        db_table = 'variants'

class ProductVariant(models.Model):
    product = models.ForeignKey(Product, models.DO_NOTHING)
    variant = models.ForeignKey(Variant, models.DO_NOTHING)
    stock_qty = models.IntegerField()
    class Meta:
        managed = False
        db_table = 'product_variants'

class Order(models.Model):
    order_number = models.IntegerField(unique=True)
    order_date = models.TextField()
    customer = models.ForeignKey(Customer, models.DO_NOTHING)
    user = models.ForeignKey(User, models.DO_NOTHING, blank=True, null=True)
    class Meta:
        managed = False
        db_table = 'orders'

class OrderItem(models.Model):
    order = models.ForeignKey(Order, models.DO_NOTHING)
    product_variant = models.ForeignKey(ProductVariant, models.DO_NOTHING)
    quantity = models.IntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    class Meta:
        managed = False
        db_table = 'order_items'