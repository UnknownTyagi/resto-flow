from allauth.account.signals import user_logged_in
from django.db import transaction
from django.dispatch import receiver

from myapp.models import Membership, StaffInvite


@transaction.atomic
def accept_invites(user, emails):
    """Turn open invites for these verified emails into memberships."""
    for email in emails:
        for invite in StaffInvite.objects.filter(email__iexact=email, accepted=False):
            Membership.objects.get_or_create(
                user=user, restaurant=invite.restaurant, defaults={'role': invite.role})
            invite.accepted = True
            invite.save(update_fields=['accepted'])


@receiver(user_logged_in)
def on_google_login(sender, request, user, sociallogin=None, **kwargs):
    if sociallogin:  # password logins never claim an invite
        accept_invites(user, [e.email for e in sociallogin.email_addresses if e.verified])