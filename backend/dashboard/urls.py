from django.urls import path
from . import views

urlpatterns = [
    path('stats/', views.dashboard_stats_view, name='dashboard_stats'),
    path('realtime/', views.realtime_stats_view, name='realtime_stats'),
]