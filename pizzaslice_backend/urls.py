from django.contrib import admin
from django.http import HttpResponse
from django.urls import path, re_path
from django_ratelimit.decorators import ratelimit

from ordering import views


admin_login = admin.site.login


@ratelimit(
    group="admin-login",
    key="ip",
    rate="5/15m",
    method="POST",
    block=False,
)
def rate_limited_admin_login(request, *args, **kwargs):
    if getattr(request, "limited", False):
        return HttpResponse(
            "Too many login attempts. Please try again later.",
            status=429,
            headers={"Retry-After": "900"},
        )
    return admin_login(request, *args, **kwargs)


admin.site.login = rate_limited_admin_login


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/deals/", views.deal_list, name="deal-list"),
    path("api/orders/quote/", views.quote_order, name="quote-order"),
    path("api/pizzas/", views.pizza_list, name="pizza-list"),
    path("api/pizzas/<slug:slug>/", views.pizza_detail, name="pizza-detail"),
    path("api/orders/", views.create_order, name="create-order"),
    path("api/orders/lookup/", views.track_order, name="track-order"),
    re_path(
        r"^(?P<asset_path>.+\.(?:css|js|jpg|jpeg|png|webp|svg|ico|woff2?|mp4))$",
        views.frontend_asset,
        name="frontend-asset",
    ),
    path("", views.frontend_home, name="frontend-home"),
    path("<str:page_name>", views.frontend_page, name="frontend-page"),
]
