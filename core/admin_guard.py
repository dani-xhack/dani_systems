from django.contrib.auth import authenticate, logout
from django.http import HttpResponseNotFound
from django.shortcuts import redirect

ADMIN_GATE_PATH = '/xhack-adm/'

class AdminIsolationMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path

        if path == '/login/' and request.method == 'POST':
            u = authenticate(
                request,
                username=request.POST.get('username', ''),
                password=request.POST.get('password', '')
            )
            if u and (u.is_staff or u.is_superuser):
                return redirect('/login/?admin_blocked=1')

        if path.startswith(ADMIN_GATE_PATH):
            u = getattr(request, 'user', None)
            if request.method == 'GET' and u and u.is_authenticated and (u.is_staff or u.is_superuser):
                return redirect('/admin/')
            resp = self.get_response(request)
            u = getattr(request, 'user', None)
            if request.method == 'POST' and u and u.is_authenticated and (u.is_staff or u.is_superuser):
                request.session['admin_gate_ok'] = True
                return redirect('/admin/')
            return resp

        if path.startswith('/admin/') or path.startswith('/manage/'):
            u = getattr(request, 'user', None)
            if not (u and u.is_authenticated and (u.is_staff or u.is_superuser)):
                if u and u.is_authenticated:
                    logout(request)
                return HttpResponseNotFound('<h1>404 Not Found</h1>')

        return self.get_response(request)
