import os
from django.http import HttpResponse
from django.shortcuts import render

def _base_ctx():
    return {
        'repo_url': os.environ.get('OPEN_PORTAL_REPO', 'https://github.com'),
        'donate_usdt': os.environ.get('DONATE_USDT', ''),
        'donate_ton': os.environ.get('DONATE_TON', ''),
        'donate_btc': os.environ.get('DONATE_BTC', ''),
    }

def index(request):
    return render(request, 'en_portal/index.html', _base_ctx())

def teleport_demo(request):
    return render(request, 'en_portal/teleport.html', _base_ctx())

def cabinet_demo(request):
    return render(request, 'en_portal/cabinet.html', _base_ctx())

def partner_demo(request):
    return render(request, 'en_portal/partner.html', _base_ctx())

def manage_demo(request):
    return render(request, 'en_portal/manage.html', _base_ctx())

def register_demo(request):
    return render(request, 'en_portal/register.html', _base_ctx())

def robots_txt(request):
    txt = "User-agent: *\nAllow: /\nSitemap: https://danisystems.top"
    return HttpResponse(txt, content_type="text/plain; charset=utf-8")

def sitemap_xml(request):
    pages = ['', 'teleport/', 'cabinet/', 'partner/', 'manage/', 'register/']
    urls = "\n".join(f"  <url><loc>https://danisystems.top{p}</loc></url>" for p in pages)
    xml = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://sitemaps.org">\n{urls}\n</urlset>'
    return HttpResponse(xml, content_type="application/xml; charset=utf-8")
