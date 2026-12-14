import os
from django.http import HttpResponse
from django.shortcuts import render

def index(request):
    ctx = {
        'repo_url': os.environ.get('OPEN_PORTAL_REPO', 'https://github.com'),
        'donate_usdt': os.environ.get('DONATE_USDT', ''),
        'donate_ton': os.environ.get('DONATE_TON', ''),
        'donate_btc': os.environ.get('DONATE_BTC', ''),
    }
    return render(request, 'en_portal/index.html', ctx)

def robots_txt(request):
    txt = "User-agent: *\nAllow: /\nSitemap: https://danisystems.top"
    return HttpResponse(txt, content_type="text/plain; charset=utf-8")

def sitemap_xml(request):
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://sitemaps.org">\n'
        '  <url><loc>https://danisystems.top</loc><priority>1.0</priority></url>\n'
        '</urlset>'
    )
    return HttpResponse(xml, content_type="application/xml; charset=utf-8")
