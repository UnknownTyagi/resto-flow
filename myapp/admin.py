from django.apps import apps
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from unfold.admin import ModelAdmin
from unfold.forms import AdminPasswordChangeForm, UserChangeForm, UserCreationForm

admin.site.unregister(User)


@admin.register(User)
class UnfoldUserAdmin(UserAdmin, ModelAdmin):
    form = UserChangeForm
    add_form = UserCreationForm
    change_password_form = AdminPasswordChangeForm


for model in apps.get_app_config('myapp').get_models():
    has_restaurant = any(f.name == 'restaurant' for f in model._meta.fields)
    admin.site.register(model, type(f'{model.__name__}Admin', (ModelAdmin,), {
        'list_display': ('__str__', 'restaurant') if has_restaurant else ('__str__',),
        'list_filter': ('restaurant',) if has_restaurant else (),
    }))