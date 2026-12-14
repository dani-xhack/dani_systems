from django.contrib import admin
from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='en_index'),
    path('register/', views.register_view, name='en_register'),
    path('login/', views.login_view, name='en_login'),
    path('logout/', views.logout_view, name='en_logout'),
    path('cabinet/', views.cabinet_view, name='en_cabinet'),
    path('partner/', views.partner_view, name='en_partner'),
    path('manage/', views.manage_view, name='en_manage'),
    path('teleport/', views.teleport_view, name='en_teleport'),
    path('teleport/hex/', views.teleport_hex_api, name='en_teleport_hex'),
    path('admin/', admin.site.urls),
    path('robots.txt', views.robots_txt, name='en_robots'),
    path('sitemap.xml', views.sitemap_xml, name='en_sitemap'),
]
