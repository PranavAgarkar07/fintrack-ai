from django.urls import path
from . import views

urlpatterns = [
    path('upload/', views.upload_csv, name='upload_csv'),
    path('analyze/', views.analyze_transactions, name='analyze_transactions'),
]
