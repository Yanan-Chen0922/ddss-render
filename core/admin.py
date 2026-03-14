from django.contrib import admin
from .models import (
    Category, CategoryI18n,
    Restaurant, RestaurantI18n,
    RestaurantCategory,
    UserRestaurantState,
    Review
)

admin.site.register(Category)
admin.site.register(CategoryI18n)
admin.site.register(Restaurant)
admin.site.register(RestaurantI18n)
admin.site.register(RestaurantCategory)
admin.site.register(UserRestaurantState)
admin.site.register(Review)



