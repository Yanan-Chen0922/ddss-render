from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models


class Category(models.Model):
    """
    Category: category_id (PK), slug (UNIQUE NOT NULL)
    """
    slug = models.SlugField(unique=True)

    def __str__(self):
        return self.slug


class CategoryI18n(models.Model):
    """
    CategoryI18n: (category_id, lang) composite PK in design
    Django doesn't support composite PK easily -> use UniqueConstraint.
    """
    LANG_CHOICES = [
        ('en', 'English'),
        ('zh', 'Chinese'),
    ]

    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='i18n')
    lang = models.CharField(max_length=2, choices=LANG_CHOICES)
    display_name = models.CharField(max_length=255)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['category', 'lang'], name='uq_category_lang')
        ]

    def __str__(self):
        return f"{self.category.slug} ({self.lang})"


class Restaurant(models.Model):
    """
    Restaurant: restaurant_id (PK), rating [0,5], rating_count, avg_price >=0, currency
    """
    # ✅ 新增：是否为真正餐饮场所
    is_food_place = models.BooleanField(default=True, db_index=True)

    rating = models.FloatField(validators=[MinValueValidator(0.0), MaxValueValidator(5.0)])
    rating_count = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    avg_price = models.DecimalField(max_digits=8, decimal_places=2, validators=[MinValueValidator(0)])
    currency = models.CharField(max_length=8, default='GBP')

    # Many-to-many via junction table
    categories = models.ManyToManyField(Category, through='RestaurantCategory', related_name='restaurants')

    def __str__(self):
        return f"Restaurant#{self.id}"


class RestaurantI18n(models.Model):
    """
    RestaurantI18n: (restaurant_id, lang) composite PK in design
    """
    LANG_CHOICES = [
        ('en', 'English'),
        ('zh', 'Chinese'),
    ]

    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='i18n')
    lang = models.CharField(max_length=2, choices=LANG_CHOICES)
    name = models.CharField(max_length=255)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['restaurant', 'lang'], name='uq_restaurant_lang')
        ]

    def __str__(self):
        return f"{self.name} ({self.lang})"


class RestaurantCategory(models.Model):
    """
    Junction table: RestaurantCategory(restaurant_id, category_id) with composite PK in design
    """
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE)
    category = models.ForeignKey(Category, on_delete=models.CASCADE)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['restaurant', 'category'], name='uq_restaurant_category')
        ]

    def __str__(self):
        return f"{self.restaurant_id} - {self.category_id}"


class UserRestaurantState(models.Model):
    """
    Junction table: UserRestaurantState(user_id, restaurant_id, state, updated_at)
    state in {FAV, WANT, VISITED}
    """
    STATE_CHOICES = [
        ('FAV', 'Favourite'),
        ('WANT', 'Want to Go'),
        ('VISITED', 'Visited'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE)
    state = models.CharField(max_length=10, choices=STATE_CHOICES)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'restaurant'], name='uq_user_restaurant_state')
        ]

    def __str__(self):
        return f"{self.user_id} - {self.restaurant_id} ({self.state})"


class Review(models.Model):
    """
    New feature: User can manually add a review/comment.
    Review: review_id (PK), user_id FK, restaurant_id FK, content, optional rating, created_at, updated_at
    """
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reviews')
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='reviews')
    content = models.TextField()
    rating = models.FloatField(
        null=True, blank=True,
        validators=[MinValueValidator(0.0), MaxValueValidator(5.0)]
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['restaurant']),
            models.Index(fields=['user']),
        ]

    def __str__(self):
        return f"Review#{self.id} by {self.user_id} on {self.restaurant_id}"