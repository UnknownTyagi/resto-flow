from django.conf import settings
from django.contrib import admin
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.urls import include, path, re_path
from django.views.static import serve

# Only the superuser may open /admin.
admin.site.has_permission = lambda request: (
        request.user.is_active and request.user.is_superuser)


def admin_login(request):
    """The admin uses the site's own login page."""
    if request.user.is_superuser:
        return redirect('admin:index')
    if request.user.is_authenticated:
        raise PermissionDenied
    return redirect_to_login(request.GET.get('next', '/admin/'), 'login')


urlpatterns = [
    path('admin/login/', admin_login),
    path('admin/', admin.site.urls),
    path('', include('myapp.urls')),
]

# Dish photos. Django serves them itself, which is enough for a demo project.
urlpatterns += [re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT})]