# =========================================
# 评论功能 - Task C 新增
# =========================================
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.contrib import messages
from django.core.paginator import Paginator
from django import forms

from .models import Restaurant, Category, UserRestaurantState, Review


# 评论表单模型
class ReviewForm(forms.ModelForm):
    """
    评论表单：包含评论内容和可选评分
    """
    class Meta:
        model = Review
        fields = ['content', 'rating']
        widgets = {
            'content': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Write your review...'}),
            'rating': forms.NumberInput(attrs={'min': 0, 'max': 5, 'step': 0.1}),
        }

    def clean_content(self):
        """验证评论内容不为空"""
        content = self.cleaned_data.get('content')
        if not content or not content.strip():
            raise forms.ValidationError("Review content cannot be empty.")
        return content.strip()


# 添加评论视图
@login_required
def add_review(request, restaurant_id):
    """
    处理用户提交评论
    - 需要登录才能访问
    - POST 方式提交评论内容
    - 成功后返回详情页并显示成功消息
    """
    if request.method == "POST":
        restaurant = get_object_or_404(Restaurant, pk=restaurant_id, is_food_place=True)
        form = ReviewForm(request.POST)
        
        if form.is_valid():
            review = form.save(commit=False)
            review.user = request.user
            review.restaurant = restaurant
            review.save()
            messages.success(request, "Review added successfully!" if request.GET.get('lang') != 'zh' else "评论发布成功！")
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, error)
    
    return redirect("restaurant_detail", pk=restaurant_id)


# 删除评论视图
@login_required
def delete_review(request, review_id):
    """
    删除用户自己的评论
    - 需要登录才能访问
    - 只能删除自己发布的评论（通过 user=request.user 过滤）
    - 删除成功后返回详情页
    """
    review = get_object_or_404(Review, pk=review_id, user=request.user)
    restaurant_id = review.restaurant_id
    review.delete()
    messages.success(request, "Review deleted." if request.GET.get('lang') != 'zh' else "评论已删除。")
    
    return redirect("restaurant_detail", pk=restaurant_id)


@login_required
def update_status_view(request, pk):
    if request.method == "POST":
        # 获取前端传来的状态：FAV, WANT, 或 VISITED
        status_code = request.POST.get("status")
        restaurant = get_object_or_404(Restaurant, pk=pk)

        # 更新或创建记录
        UserRestaurantState.objects.update_or_create(
            user=request.user,
            restaurant=restaurant,
            defaults={'state': status_code}  # 注意你的 models 里字段名叫 state
        )

    # 完成后跳回详情页
    return redirect("restaurant_detail", pk=pk)


# =========================================
# 登录视图 - Task C 新增（支持双语）
# =========================================
def login_view(request):
    """
    用户登录视图
    - 支持中英文双语提示
    - 登录成功后显示成功消息并跳转到首页
    - 使用 Django 内置的 AuthenticationForm
    """
    from django.contrib.auth.forms import AuthenticationForm
    lang = request.session.get("lang", "en")
    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            from django.contrib.auth import authenticate
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, "Login successful!" if lang != 'zh' else "登录成功！")
                return redirect("home")
        else:
            messages.error(request, "Invalid username or password." if lang != 'zh' else "用户名或密码错误！")
    else:
        form = AuthenticationForm()
    
    return render(request, "accounts/login.html", {"lang": lang, "form": form})

def get_restaurant_name(r, lang: str) -> str:
    """
    Return restaurant name in requested language.
    Fallback strategy:
    - if zh requested but zh name missing or equals en -> show en + '（暂无中文名）'
    - otherwise show requested language name
    """
    # requested lang
    obj = r.i18n.filter(lang=lang).first()
    name = obj.name.strip() if obj and obj.name else ""

    # english fallback
    en_obj = r.i18n.filter(lang="en").first()
    en_name = en_obj.name.strip() if en_obj and en_obj.name else f"Restaurant {r.id}"

    if lang == "zh":
        # no zh, or zh is same as en -> mark missing translation
        if (not name) or (name == en_name):
            return f"{en_name}（暂无中文名）"
        return name

    # lang == "en" or others
    return name if name else en_name


@login_required
def home_view(request):
    lang = request.GET.get("lang") or request.session.get("lang", "en")
    if lang not in ("en", "zh"):
        lang = "en"
    request.session['lang'] = lang

    # ✅ 3.3：新增筛选参数
    category_id = request.GET.get("category")   # Category id
    min_rating = request.GET.get("min_rating")
    max_rating = request.GET.get("max_rating")
    min_price  = request.GET.get("min_price")
    max_price  = request.GET.get("max_price")

    sort = request.GET.get("sort", "rating")
    page_number = request.GET.get("page", 1)

    # ✅ 关键：只显示真正餐饮场所
    qs = Restaurant.objects.filter(is_food_place=True)

    # ✅ 分类筛选（你 models 里 Restaurant 有 categories M2M）
    if category_id:
        qs = qs.filter(categories__id=category_id)

    # ✅ rating 范围筛选
    if min_rating:
        qs = qs.filter(rating__gte=min_rating)
    if max_rating:
        qs = qs.filter(rating__lte=max_rating)

    # ✅ price 范围筛选
    if min_price:
        qs = qs.filter(avg_price__gte=min_price)
    if max_price:
        qs = qs.filter(avg_price__lte=max_price)

    # M2M filter 可能造成重复，去重一下
    qs = qs.distinct()

    # ✅ 排序逻辑
    if sort == "price":
        qs = qs.order_by("avg_price", "id")
    else:
        qs = qs.order_by("-rating", "id")

    # ✅ 分页
    paginator = Paginator(qs, 50)
    page_obj = paginator.get_page(page_number)

    restaurant_data = []
    for r in page_obj.object_list:
        name = get_restaurant_name(r, lang)
        # =========================================
        # 获取分类信息用于显示背景图 - Task C 新增
        # 根据餐厅的第一个分类显示对应的背景图片
        # 例如：chinese -> chinese.jpg, indian -> indian.jpg
        # =========================================
        category_slug = r.categories.first().slug if r.categories.exists() else "default"
        # 处理 png 格式的图片（fast-food, cafe）
        category_ext = "png" if category_slug in ["fast-food", "cafe"] else "jpg"
        restaurant_data.append({
            "id": r.id,
            "name": name,
            "rating": r.rating,
            "price": r.avg_price,
            "currency": r.currency,
            "category_slug": category_slug,
            "category_ext": category_ext,
        })

    labels_map = {
        "en": {"rating": "Rating", "price": "Avg Price", "currency": "GBP"},
        "zh": {"rating": "评分", "price": "平均价格", "currency": "英镑"},
    }
    labels = labels_map.get(lang, labels_map["en"])

    # ✅ 3.3：给下拉框用
    categories = Category.objects.all().order_by("id")

    # ✅ 3.3：把用户输入回显（“stored and reused” 在页面上复用 GET 参数）
    filters = {
        "category": category_id or "",
        "min_rating": min_rating or "",
        "max_rating": max_rating or "",
        "min_price": min_price or "",
        "max_price": max_price or "",
    }

    return render(request, "home.html", {
        "restaurants": restaurant_data,
        "categories": categories,
        "filters": filters,
        "page_obj": page_obj,
        "lang": lang,
        "sort": sort,
        "labels": labels,
    })


def register_view(request):
    lang = request.session.get("lang", "en")
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Welcome! Registration successful!" if lang != 'zh' else "注册成功，欢迎！")
            return redirect("home")
    else:
        form = UserCreationForm()

    return render(request, "accounts/register.html", {"form": form, "lang": lang})


@login_required
def restaurant_detail_view(request, pk):
    lang = request.GET.get("lang") or request.session.get("lang", "en")
    if lang not in ("en", "zh"):
        lang = "en"
    request.session['lang'] = lang

    r = get_object_or_404(Restaurant, pk=pk, is_food_place=True)

    # ✅ 获取餐厅名称（复用你写好的函数）
    name = get_restaurant_name(r, lang)

    labels_map = {
        "en": {
            "back": "← Back",
            "id": "ID",
            "rating": "Rating",
            "avg_price": "Avg Price",
        },
        "zh": {
            "back": "← 返回",
            "id": "编号",
            "rating": "评分",
            "avg_price": "平均价格",
        },
    }

    labels = labels_map.get(lang, labels_map["en"])

    reviews = r.reviews.all().order_by("-created_at")

    return render(request, "restaurant_detail.html", {
        "lang": lang,
        "labels": labels,
        "name": name,
        "restaurant": r,
        "reviews": reviews,
    })

@login_required
def saved_view(request):
    lang = request.GET.get("lang") or request.session.get("lang", "en")
    if lang not in ("en", "zh"):
        lang = "en"
    request.session['lang'] = lang

    fav = UserRestaurantState.objects.filter(user=request.user, state="FAV").select_related("restaurant")
    want = UserRestaurantState.objects.filter(user=request.user, state="WANT").select_related("restaurant")
    visited = UserRestaurantState.objects.filter(user=request.user, state="VISITED").select_related("restaurant")

    def pack(qs):
        items = []
        for s in qs:
            r = s.restaurant
            # 保险：只显示餐饮
            if hasattr(r, "is_food_place") and (not r.is_food_place):
                continue
            items.append({
                "id": r.id,
                "name": get_restaurant_name(r, lang),
                "rating": r.rating,
                "price": r.avg_price,
                "currency": r.currency,
                "state": s.state,
            })
        return items

    return render(request, "saved.html", {
        "lang": lang,
        "fav": pack(fav),
        "want": pack(want),
        "visited": pack(visited),
    })


@login_required
def settings_view(request):
    lang = request.GET.get("lang", request.session.get("lang", "en"))
    if lang not in ("en", "zh"):
        lang = "en"
    
    if request.method == "POST":
        lang = request.POST.get("lang", lang)
        if lang in ("en", "zh"):
            request.session['lang'] = lang
            messages.success(request, "Language updated!" if lang == "en" else "语言已更新！")
    
    request.session['lang'] = lang
    
    return render(request, "settings.html", {"lang": lang})