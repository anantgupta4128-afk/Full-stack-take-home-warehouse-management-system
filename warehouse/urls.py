from django.urls import path

from . import views

urlpatterns = [
    path("auth/login/", views.login),
    path("auth/logout/", views.logout),
    path("auth/me/", views.me),
    path("locations/", views.locations),
    path("locations/<str:code>/unload/", views.unload),
    path("pallets/load/", views.load),
    path("shuttle/", views.shuttle),
    path("dashboard/", views.dashboard),
    path("users/", views.users),
    path("users/<int:pk>/", views.user_detail),
]