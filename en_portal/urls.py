from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import path
from teleport import views as tp_views
from web import views as web_views
from . import views as en_views

urlpatterns = [
    path('', en_views.index, name='en_index'),
    path('teleport/', en_views.teleport_en, name='teleport'),
    path('teleport/api/hex/', tp_views.teleport_hex_api, name='teleport_hex_api'),
    path('cabinet/', en_views.cabinet_en, name='cabinet'),
    path('partner/', en_views.partner_en, name='partner_cabinet'),
    path('manage/', en_views.manage_en, name='manage_tickets'),
    path('register/client/', en_views.register_en, {'role': 'client'}, name='register_client'),
    path('register/partner/', en_views.register_en, {'role': 'partner'}, name='register_partner'),
    path('register/', en_views.register_en, {'role': 'client'}, name='en_register'),
    path('login/', auth_views.LoginView.as_view(template_name='en_portal/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='/'), name='logout'),
    path('invoice/<int:invoice_id>/', web_views.invoice_print, name='invoice_print'),
    path('offer/', web_views.offer_page, name='offer_page'),
    path('privacy/', web_views.privacy_policy, name='privacy_policy'),
    path('blog/', web_views.blog_list, name='blog_list'),
    path('admin/', admin.site.urls),
    path('robots.txt', en_views.robots_txt, name='en_robots'),
    path('sitemap.xml', en_views.sitemap_xml, name='en_sitemap'),
]
