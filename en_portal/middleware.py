class HostRouterMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        host = request.get_host().split(':')[0].lower()
        if host == 'open.danisystems.top' or host.startswith('open.'):
            request.urlconf = 'en_portal.urls'
        return self.get_response(request)
