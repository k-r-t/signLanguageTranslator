"""
URL configuration for speechapi project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('api.urls')), 
]
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('api.urls')),
]

from django.contrib import admin
from django.urls import path
from api.views import (
    RegisterView,
    LoginView,
    LogoutView,
    SpeechToTextView,
    SpeechConversionListView,
    TextMappingView,
    predict,
    run_nsl,
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/register/', RegisterView.as_view(), name='register'),
    path('api/login/', LoginView.as_view(), name='login'),
    path('api/logout/', LogoutView.as_view(), name='logout'),
    path('api/speech-to-text/', SpeechToTextView.as_view(), name='speech-to-text'),
    path('api/speech-conversions/', SpeechConversionListView.as_view(), name='speech-conversions'),
    path('api/text-mappings/', TextMappingView.as_view(), name='text-mappings'),
    path('api/predict/', predict, name='predict'),
    path('api/run_nsl/', run_nsl),
]