from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='en_index'),
    path('teleport/', views.teleport_demo, name='en_teleport'),
    path('cabinet/', views.cabinet_demo, name='en_cabinet'),
    path('partner/', views.partner_demo, name='en_partner'),
    path('manage/', views.manage_demo, name='en_manage'),
    path('register/', views.register_demo, name='en_register'),
    path('robots.txt', views.robots_txt, name='en_robots'),
    path('sitemap.xml', views.sitemap_xml, name='en_sitemap'),
]
