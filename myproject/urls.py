from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.urls import include, path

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

# Uploaded photos; static() does nothing when DEBUG is off.
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)