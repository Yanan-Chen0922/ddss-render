from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views

from core import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("restaurants/<int:pk>/update-status/", views.update_status_view, name="update_status"),
    path("restaurants/<int:restaurant_id>/review/", views.add_review, name="add_review"),
    path("review/<int:review_id>/delete/", views.delete_review, name="delete_review"),

    # Site Map: /
    path("", views.home_view, name="home"),

    # Site Map: /register
    path("register/", views.register_view, name="register"),

    # Site Map: /login
    path("login/", views.login_view, name="login"),

    # ✅ 解决 NoReverseMatch：模板里 {% url 'logout' %}
    path(
        "logout/",
        auth_views.LogoutView.as_view(next_page="login"),
        name="logout",
    ),

    # Site Map: /restaurants/<id>/
    path("restaurants/<int:pk>/", views.restaurant_detail_view, name="restaurant_detail"),

    # Site Map: /saved
    path("saved/", views.saved_view, name="saved"),

    # Site Map: /settings
    path("settings/", views.settings_view, name="settings"),
]