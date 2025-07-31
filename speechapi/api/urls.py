from django.urls import path
from . import views  # Import views from the current app
from .views import predict, run_nsl


urlpatterns = [
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', views.LoginView.as_view(), name='login'),
    path('logout/', views.LogoutView.as_view(), name='logout'),
    path('speech-to-text/', views.SpeechToTextView.as_view(), name='speech-to-text'),
    path('speech-conversions/', views.SpeechConversionListView.as_view(), name='speech-conversions'),
    path('text-mappings/', views.TextMappingView.as_view(), name='text-mappings'),
    path('predict/', predict, name='predict'),
    path('run_nsl/', run_nsl, name='run_nsl'),

]