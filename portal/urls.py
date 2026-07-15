from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.dashboard_view, name='dashboard'),
    path('signup/', views.signup_view, name='signup'),
    path('login/', auth_views.LoginView.as_view(template_name='portal/login.html', redirect_authenticated_user=True), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('video/<int:video_id>/', views.video_detail_view, name='video_detail'),
    
    # API endpoints
    path('api/bookmark/save/', views.save_bookmark, name='save_bookmark'),
    path('api/bookmark/delete/', views.delete_bookmark, name='delete_bookmark'),
    path('api/progress/update/', views.update_progress, name='update_progress'),
]
