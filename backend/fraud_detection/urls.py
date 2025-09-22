from django.urls import path
from vendors.views import analyze_fraud_view
from . import views

urlpatterns = [
    path('analyze/', analyze_fraud_view, name='analyze_fraud'),
    path('model-info/', views.model_info_view, name='model_info'),
    path('batch-analyze/', views.batch_analyze_view, name='batch_analyze'),
]