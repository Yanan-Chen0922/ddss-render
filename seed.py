import os
import django
from decimal import Decimal

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ddss.settings")
django.setup()

from django.contrib.auth.models import User
from core.models import (
    Category, CategoryI18n,
    Restaurant, RestaurantI18n,
    RestaurantCategory
)

def get_or_create_category(slug, en, zh):
    cat, _ = Category.objects.get_or_create(slug=slug)
    CategoryI18n.objects.get_or_create(category=cat, lang="en", display_name=en)
    CategoryI18n.objects.get_or_create(category=cat, lang="zh", display_name=zh)
    return cat

def run():
    # 1) categories
    cats = {
        "chinese": get_or_create_category("chinese", "Chinese", "中餐"),
        "western": get_or_create_category("western", "Western", "西餐"),
        "dessert": get_or_create_category("dessert", "Dessert", "甜品"),
        "cafe": get_or_create_category("cafe", "Cafe", "咖啡"),
        "japanese": get_or_create_category("japanese", "Japanese", "日料"),
        "korean": get_or_create_category("korean", "Korean", "韩餐"),
        "thai": get_or_create_category("thai", "Thai", "泰餐"),
    }

    # 2) restaurants (20)
    data = [
        ("Golden Dragon", "金龙餐厅", "chinese", 4.5, 120, "GBP", "18.50"),
        ("Noodle House", "面馆", "chinese", 4.2, 88, "GBP", "12.00"),
        ("Sichuan Palace", "川味坊", "chinese", 4.6, 200, "GBP", "22.00"),
        ("Little Dumpling", "小笼包", "chinese", 4.1, 60, "GBP", "10.00"),
        ("West Grill", "西式烤肉", "western", 4.3, 140, "GBP", "25.00"),
        ("Pasta Corner", "意面角", "western", 4.0, 90, "GBP", "16.00"),
        ("Burger Lab", "汉堡实验室", "western", 4.4, 210, "GBP", "14.50"),
        ("Steak & Co", "牛排馆", "western", 4.7, 300, "GBP", "35.00"),
        ("Sweet Cloud", "甜云", "dessert", 4.6, 180, "GBP", "9.50"),
        ("Cake Atelier", "蛋糕工坊", "dessert", 4.2, 75, "GBP", "8.00"),
        ("Milk Tea Station", "奶茶站", "dessert", 4.1, 95, "GBP", "6.50"),
        ("Gelato Garden", "冰淇淋花园", "dessert", 4.5, 160, "GBP", "7.00"),
        ("Bean & Brew", "豆与萃", "cafe", 4.3, 130, "GBP", "5.50"),
        ("Morning Roast", "晨烘", "cafe", 4.0, 70, "GBP", "4.80"),
        ("City Cafe", "城市咖啡", "cafe", 4.2, 110, "GBP", "6.00"),
        ("Matcha Bar", "抹茶吧", "cafe", 4.4, 150, "GBP", "6.80"),
        ("Sakura Sushi", "樱花寿司", "japanese", 4.6, 240, "GBP", "28.00"),
        ("Ramen Street", "拉面街", "japanese", 4.3, 170, "GBP", "15.00"),
        ("Seoul Kitchen", "首尔厨房", "korean", 4.2, 130, "GBP", "18.00"),
        ("Bangkok Bowl", "曼谷碗", "thai", 4.1, 90, "GBP", "13.50"),
    ]

    for en_name, zh_name, cat_slug, rating, rating_count, currency, avg_price in data:
        r = Restaurant.objects.create(
            rating=rating,
            rating_count=rating_count,
            avg_price=Decimal(avg_price),
            currency=currency
        )
        RestaurantI18n.objects.create(restaurant=r, lang="en", name=en_name)
        RestaurantI18n.objects.create(restaurant=r, lang="zh", name=zh_name)
        RestaurantCategory.objects.create(restaurant=r, category=cats[cat_slug])

    print("✅ Seed completed: categories + 20 restaurants inserted.")

if __name__ == "__main__":
    run()