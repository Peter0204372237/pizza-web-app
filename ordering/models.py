import uuid
from urllib.parse import urlsplit

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models


def new_order_reference():
    return f"PS-{uuid.uuid4().hex.upper()}"


def is_safe_deal_button_url(value):
    if (
        not isinstance(value, str)
        or not value
        or value != value.strip()
        or "\\" in value
        or any(ord(character) < 32 for character in value)
    ):
        return False

    try:
        parsed = urlsplit(value)
        if parsed.scheme:
            return (
                parsed.scheme.lower() == "https"
                and bool(parsed.hostname)
                and parsed.username is None
                and parsed.password is None
            )
    except ValueError:
        return False

    return not parsed.netloc and not parsed.path.startswith("//")


class Category(models.Model):
    name = models.CharField(max_length=40, unique=True)
    slug = models.SlugField(max_length=50, unique=True)
    parent = models.ForeignKey(
        "self",
        related_name="children",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name

    def clean(self):
        super().clean()
        if self.parent_id == self.pk and self.pk is not None:
            raise ValidationError({"parent": "A category cannot be its own parent."})
        if self.parent and self.parent.parent_id is not None:
            raise ValidationError({"parent": "Categories can only be one level deep."})


class Pizza(models.Model):
    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=100)
    category = models.ForeignKey(
        Category,
        related_name="pizzas",
        on_delete=models.PROTECT,
    )
    description = models.TextField()
    ingredients = models.JSONField(default=list)
    image = models.CharField(max_length=200)
    small_price = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        default=20,
        validators=[MinValueValidator(0)],
    )
    medium_price = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        default=30,
        validators=[MinValueValidator(0)],
    )
    large_price = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        default=40,
        validators=[MinValueValidator(0)],
    )
    extra_large_price = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        default=50,
        validators=[MinValueValidator(0)],
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def price_for_size(self, size):
        price_fields = {
            "S": "small_price",
            "M": "medium_price",
            "L": "large_price",
            "XL": "extra_large_price",
        }
        return getattr(self, price_fields[size])


class MenuItem(models.Model):
    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=100)
    category = models.ForeignKey(
        Category,
        related_name="menu_items",
        on_delete=models.PROTECT,
    )
    description = models.TextField()
    image = models.CharField(
        max_length=200,
        help_text="Static image filename/path or an absolute image URL.",
    )
    price = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Deal(models.Model):
    class PromotionType(models.TextChoices):
        NONE = "none", "Informational only"
        BUNDLE = "bundle", "Fixed-price bundle"
        CATEGORY_PAIR = "category_pair", "Fixed price for two eligible pizzas"
        PIZZA_PRICE = "pizza_price", "Fixed price for one pizza"

    class Schedule(models.TextChoices):
        ANY_DAY = "any_day", "Any day"
        TUESDAY = "tuesday", "Tuesday only"
        WEEKEND = "weekend", "Saturday and Sunday"

    title = models.CharField(max_length=100)
    badge = models.CharField(max_length=40, blank=True)
    description = models.TextField()
    image = models.CharField(max_length=200)
    image_alt = models.CharField(max_length=150)
    offer_text = models.CharField(max_length=80)
    previous_price = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        null=True,
        blank=True,
    )
    button_text = models.CharField(max_length=40, default="Browse menu")
    button_url = models.CharField(max_length=250, default="menu.html")
    is_featured = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveSmallIntegerField(default=0)
    promotion_type = models.CharField(
        max_length=20,
        choices=PromotionType.choices,
        default=PromotionType.NONE,
    )
    promotion_price = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
    )
    promotion_schedule = models.CharField(
        max_length=10,
        choices=Schedule.choices,
        default=Schedule.ANY_DAY,
    )
    eligible_pizzas = models.ManyToManyField(
        Pizza,
        related_name="deals",
        blank=True,
    )

    def clean(self):
        super().clean()
        if not is_safe_deal_button_url(self.button_url):
            raise ValidationError(
                {"button_url": "Use a relative URL or an absolute HTTPS URL."}
            )

    class Meta:
        ordering = ["-is_featured", "sort_order", "title"]

    def __str__(self):
        return self.title


class Order(models.Model):
    class Status(models.TextChoices):
        RECEIVED = "received", "Order received"
        PREPARING = "preparing", "Preparing"
        IN_OVEN = "in_oven", "In the oven"
        OUT_FOR_DELIVERY = "out_for_delivery", "Out for delivery"
        DELIVERED = "delivered", "Delivered"
        CANCELLED = "cancelled", "Cancelled"

    reference = models.CharField(
        max_length=35,
        unique=True,
        default=new_order_reference,
        editable=False,
    )
    idempotency_key = models.CharField(
        max_length=36,
        null=True,
        blank=True,
        unique=True,
    )
    request_fingerprint = models.CharField(
        max_length=64,
        null=True,
        blank=True,
    )
    customer_name = models.CharField(max_length=120)
    phone = models.CharField(max_length=15, db_index=True)
    address = models.CharField(max_length=250)
    city = models.CharField(max_length=100)
    instructions = models.CharField(max_length=500, blank=True)
    payment_method = models.CharField(max_length=30, default="Cash on delivery")
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.RECEIVED,
    )
    subtotal = models.DecimalField(max_digits=9, decimal_places=2, default=0)
    discount_total = models.DecimalField(max_digits=9, decimal_places=2, default=0)
    discounts = models.JSONField(default=list)
    total = models.DecimalField(max_digits=9, decimal_places=2)
    placed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-placed_at"]

    def __str__(self):
        return self.reference


class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name="items", on_delete=models.CASCADE)
    pizza = models.ForeignKey(
        Pizza,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    menu_item = models.ForeignKey(
        MenuItem,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
    )
    pizza_name = models.CharField(max_length=100)
    quantity = models.PositiveSmallIntegerField()
    unit_price = models.DecimalField(max_digits=7, decimal_places=2)
    options = models.JSONField(default=dict)

    def __str__(self):
        return f"{self.quantity} x {self.pizza_name}"
