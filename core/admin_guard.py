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

        if path.startswith(ADMIN_GATE_PATH) and request.method == 'GET':
            u = getattr(request, 'user', None)
            if u and u.is_authenticated and (u.is_staff or u.is_superuser) and request.session.get('admin_gate_ok'):
                return redirect('/admin/')

        if path.startswith(ADMIN_GATE_PATH) and request.method == 'POST':
            resp = self.get_response(request)
            if getattr(request, 'user', None) and request.user.is_authenticated and (request.user.is_staff or request.user.is_superuser):
                request.session['admin_gate_ok'] = True
                return redirect('/admin/')
            return resp

        if path.startswith('/admin/') or path.startswith('/manage/'):
            u = getattr(request, 'user', None)
            if not (u and u.is_authenticated and (u.is_staff or u.is_superuser) and request.session.get('admin_gate_ok')):
                if u and u.is_authenticated:
                    logout(request)
                return HttpResponseNotFound('<h1>404 Not Found</h1>')

        return self.get_response(request)
