from django.urls import path, include
from . import views

app_name = 'engine'

web_patterns = [
    path('', views.ExecutionUploadView.as_view(), name='home'),
    path('history/', views.ExecutionListView.as_view(), name='execution_history'),
    path('execution/<int:pk>/', views.ExecutionDetailView.as_view(), name='execution_detail'),
    path('download/<int:pk>/', views.download_csv, name='download_csv'),
    path('download/input/<int:pk>/', views.download_input, name='download_input'),
    path('download/output/<int:pk>/', views.download_output, name='download_output'),
]

urlpatterns = web_patterns
