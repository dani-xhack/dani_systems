import os
from functools import wraps
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render as dj_render
from teleport import views as tp_views
from web import views as web_views
from web.models import Lead, Post

_TPL_MAP = {
    'teleport/index.html': 'en_portal/teleport.html',
    'web/cabinet.html': 'en_portal/cabinet.html',
    'web/partner_cabinet.html': 'en_portal/partner_cabinet.html',
    'web/manage_tickets.html': 'en_portal/manage_tickets.html',
    'web/register.html': 'en_portal/register.html',
}

def _en_wrap(fn):
    @wraps(fn)
    def _inner(request, *args, **kwargs):
        orig_render = dj_render
        def custom_render(req, tpl, ctx=None, *r_args, **r_kwargs):
            return orig_render(req, _TPL_MAP.get(tpl, tpl), ctx, *r_args, **r_kwargs)
        web_views.render = custom_render
        tp_views.render = custom_render
        try:
            return fn(request, *args, **kwargs)
        finally:
            web_views.render = orig_render
            tp_views.render = orig_render
    return _inner

def _base_ctx():
    return {
        'repo_url': os.environ.get('OPEN_PORTAL_REPO', 'https://github.com'),
        'donate_usdt': os.environ.get('DONATE_USDT', ''),
        'donate_ton': os.environ.get('DONATE_TON', ''),
        'donate_btc': os.environ.get('DONATE_BTC', ''),
    }

def index(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()[:100]
        contact = request.POST.get('contact', '').strip()[:100]
        msg = request.POST.get('message', '').strip()[:1000]
        if name and contact:
            Lead.objects.create(name=name, contact=contact, message=msg or 'OpenBiz Lead')
            return JsonResponse({'status': 'ok'})
        return JsonResponse({'status': 'error'}, status=400)
    ctx = _base_ctx()
    ctx['posts'] = Post.objects.filter(is_published=True).order_by('-created_at')[:3]
    return dj_render(request, 'en_portal/index.html', ctx)

teleport_en = _en_wrap(tp_views.teleport_index)
cabinet_en = _en_wrap(web_views.cabinet)
partner_en = _en_wrap(web_views.partner_cabinet)
manage_en = _en_wrap(web_views.manage_tickets)
register_en = _en_wrap(web_views.register_user)

def robots_txt(request):
    return HttpResponse("User-agent: *\nAllow: /\nSitemap: https://danisystems.top", content_type="text/plain")

def sitemap_xml(request):
    pages = ['', 'teleport/', 'cabinet/', 'partner/', 'manage/', 'register/client/', 'register/partner/', 'login/']
    urls = "\n".join(f"  <url><loc>https://danisystems.top{p}</loc></url>" for p in pages)
    return HttpResponse(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://sitemaps.org">\n{urls}\n</urlset>', content_type="application/xml")
