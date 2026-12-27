from django.apps import AppConfig


class MyappConfig(AppConfig):
    name = 'myapp'

    def ready(self):
        from .services import invites  # noqa: F401 (connects the signal)