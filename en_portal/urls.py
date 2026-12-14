from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='en_index'),
    path('robots.txt', views.robots_txt, name='en_robots'),
    path('sitemap.xml', views.sitemap_xml, name='en_sitemap'),
]
