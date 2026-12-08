from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include,path
urlpatterns=[path('admin/',admin.site.urls),path('',include('core.urls'))]
if settings.DEBUG: urlpatterns += static(settings.MEDIA_URL,document_root=settings.MEDIA_ROOT)
elif settings.SERVE_FILES:
    # Single-machine deployment without a separate web server: serve static
    # files and uploaded media from Django. The protected PR media routes in
    # core.urls are matched first and keep their access checks.
    from django.contrib.staticfiles.views import serve as serve_static
    from django.urls import re_path
    from django.views.static import serve as serve_media
    urlpatterns += [
        re_path(r'^static/(?P<path>.*)$', serve_static, {'insecure': True}),
        re_path(r'^media/(?P<path>.*)$', serve_media, {'document_root': settings.MEDIA_ROOT}),
    ]
