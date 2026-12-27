from allauth.account.adapter import DefaultAccountAdapter
from allauth.core.exceptions import ImmediateHttpResponse
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from django.contrib import messages
from django.shortcuts import redirect


class AccountAdapter(DefaultAccountAdapter):
    def is_open_for_signup(self, request):
        return False  # no password sign-up page


class GoogleAdapter(DefaultSocialAccountAdapter):
    def is_open_for_signup(self, request, sociallogin):
        return True  # a new Gmail becomes a customer

    def pre_social_login(self, request, sociallogin):
        if not any(e.verified for e in sociallogin.email_addresses):
            messages.error(request, 'Google has not verified this email.')
            raise ImmediateHttpResponse(redirect('login'))