from django.contrib import admin
from django.urls import include, path

from warehouse.views import health

urlpatterns = [
    path("admin/", admin.site.urls),
    path("health/", health),
    path("api/", include("warehouse.urls")),
]