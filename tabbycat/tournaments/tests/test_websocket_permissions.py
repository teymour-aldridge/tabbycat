from unittest.mock import AsyncMock, Mock, patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.test import TestCase

from actionlog.consumers import ActionLogEntryConsumer
from results.consumers import BallotResultConsumer, BallotStatusConsumer
from tournaments.models import Tournament
from users.models import UserPermission
from users.permissions import Permission


class TournamentWebsocketPermissionTests(TestCase):

    def setUp(self):
        self.tournament = Tournament.objects.create(name="Private", slug="private")
        self.other_tournament = Tournament.objects.create(name="Other", slug="other")
        self.user = get_user_model().objects.create_user("socket-user")

    def connect(self, consumer_class, user, tournament):
        consumer = consumer_class()
        consumer.scope = {
            "user": user,
            "url_route": {"kwargs": {"tournament_slug": tournament.slug}},
        }
        consumer.channel_name = "test-channel"
        consumer.channel_layer = Mock(group_add=AsyncMock())
        consumer.accept = Mock()
        consumer.close = Mock()
        consumer.connect()
        return consumer

    def test_streams_require_their_own_tournament_permission(self):
        for consumer_class, permission in (
            (BallotResultConsumer, Permission.VIEW_BALLOTSUBMISSIONS),
            (BallotStatusConsumer, Permission.VIEW_BALLOTSUBMISSION_GRAPH),
            (ActionLogEntryConsumer, Permission.VIEW_ACTIONLOGENTRIES),
        ):
            with self.subTest(consumer=consumer_class.__name__):
                # A permission in another tournament cannot authorize this URL.
                UserPermission.objects.create(
                    user=self.user, tournament=self.other_tournament,
                    permission=permission,
                )
                denied = self.connect(consumer_class, self.user, self.tournament)
                denied.close.assert_called_once()
                denied.accept.assert_not_called()
                denied.channel_layer.group_add.assert_not_called()

                UserPermission.objects.create(
                    user=self.user, tournament=self.tournament,
                    permission=permission,
                )
                allowed = self.connect(consumer_class, self.user, self.tournament)
                allowed.close.assert_not_called()
                allowed.accept.assert_called_once()
                allowed.channel_layer.group_add.assert_awaited_once_with(
                    consumer_class.group_prefix + "_private", "test-channel",
                )

    def test_other_permissions_and_public_release_do_not_grant_access(self):
        # These streams include live, potentially unreleased ballot and log data.
        # Public results availability must not be treated as stream access.
        UserPermission.objects.create(
            user=self.user, tournament=self.tournament,
            permission=Permission.VIEW_RESULTS,
        )
        with patch.object(Tournament, 'pref', return_value=True):
            for consumer_class in (BallotResultConsumer, BallotStatusConsumer, ActionLogEntryConsumer):
                with self.subTest(consumer=consumer_class.__name__):
                    denied = self.connect(consumer_class, self.user, self.tournament)
                    denied.close.assert_called_once()
                    denied.channel_layer.group_add.assert_not_called()

    def test_anonymous_is_denied_and_superuser_is_allowed(self):
        superuser = get_user_model().objects.create_user("socket-admin", is_superuser=True)
        for consumer_class in (BallotResultConsumer, BallotStatusConsumer, ActionLogEntryConsumer):
            with self.subTest(consumer=consumer_class.__name__):
                denied = self.connect(consumer_class, AnonymousUser(), self.tournament)
                denied.close.assert_called_once()
                denied.channel_layer.group_add.assert_not_called()
                allowed = self.connect(consumer_class, superuser, self.tournament)
                allowed.accept.assert_called_once()
                allowed.channel_layer.group_add.assert_awaited_once()
