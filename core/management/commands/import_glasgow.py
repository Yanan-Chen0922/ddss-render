import pandas as pd
import re
from decimal import Decimal
from django.core.management.base import BaseCommand
from core.models import (
    Restaurant, RestaurantI18n,
    Category, CategoryI18n,
    RestaurantCategory
)

def slugify(text: str) -> str:
    text = (text or "").strip().lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-") or "other"

class Command(BaseCommand):
    help = "Import real Glasgow restaurants from CSV into DDSS database."

    def add_arguments(self, parser):
        parser.add_argument("--csv", type=str, default="glasgow_restaurants_merged.csv")
        parser.add_argument("--limit", type=int, default=0, help="0 means import all rows")
        parser.add_argument("--wipe", action="store_true", help="Delete existing restaurant data before import")

    def handle(self, *args, **options):
        csv_path = options["csv"]
        limit = options["limit"]
        wipe = options["wipe"]

        df = pd.read_csv(csv_path)

        if limit and limit > 0:
            df = df.head(limit)

        # 可选：清空旧数据（推荐你第一次导入用 wipe）
        if wipe:
            RestaurantCategory.objects.all().delete()
            RestaurantI18n.objects.all().delete()
            Restaurant.objects.all().delete()
            # Category 如果你之前人工录过可保留；想完全重建就取消注释：
            # CategoryI18n.objects.all().delete()
            # Category.objects.all().delete()

        created_r = 0
        created_i18n = 0
        created_link = 0
        created_cat = 0

        for _, row in df.iterrows():
            name = str(row.get("name", "")).strip()
            cuisine = str(row.get("cuisine", "Other")).strip() or "Other"

            # --- 评分与均价：优先用真实列；缺失就留空或给默认 ---
            user_rating = row.get("user_rating", None)
            avg_price = row.get("avg_price_gbp", None)

            # 你的 Restaurant.rating/avg_price 目前是非空字段的话：
            # 这里给缺失值一个安全默认（也可以后面把字段改成 null=True 更真实）
            if pd.isna(user_rating):
                user_rating = 0.0
            if pd.isna(avg_price):
                avg_price = 0.0

            # 1) Category
            cat_slug = slugify(cuisine)
            cat, is_new = Category.objects.get_or_create(slug=cat_slug)
            if is_new:
                created_cat += 1
            CategoryI18n.objects.update_or_create(
                category=cat,
                lang="en",
                defaults={"display_name": cuisine},
            )
            CategoryI18n.objects.update_or_create(
                category=cat,
                lang="zh",
                defaults={"display_name": cuisine},
            )

            # 2) Restaurant
            r = Restaurant.objects.create(
                rating=float(user_rating),
                rating_count=0,  # 真实数据里没有 count，就先 0
                avg_price=Decimal(str(avg_price)),
                currency="GBP",
            )
            created_r += 1

            # 3) RestaurantI18n（英文真实名）
            RestaurantI18n.objects.create(restaurant=r, lang="en", name=name)
            created_i18n += 1

            # 可选：中文名没有来源时，不要瞎翻译（真实项目应 fallback en）
            # 但如果你想保持“zh切换也有东西”，可以先用英文占位：
            RestaurantI18n.objects.create(restaurant=r, lang="zh", name=name)
            created_i18n += 1

            # 4) Link Restaurant-Category
            RestaurantCategory.objects.create(restaurant=r, category=cat)
            created_link += 1

        self.stdout.write(self.style.SUCCESS(
            f"✅ Imported {created_r} restaurants, {created_i18n} i18n rows, {created_link} links, {created_cat} new categories."
        ))