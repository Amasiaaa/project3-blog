from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from .forms import BlogAuthenticationForm

app_name = 'blogs'

urlpatterns = [
    path('', views.home, name='home'),
    path('accounts/login/', auth_views.LoginView.as_view(
        template_name='blogs/login.html',
        authentication_form=BlogAuthenticationForm,
        redirect_authenticated_user=True,
    ), name='login'),
    path('accounts/logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('posts/new/', views.new_post, name='new_post'),
    path('posts/<int:pk>/', views.post_detail, name='post_detail'),
    path('posts/<int:pk>/edit/', views.edit_post, name='edit_post'),
]
