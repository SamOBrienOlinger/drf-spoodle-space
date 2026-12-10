"""Profile and user identifiers are independent API fields."""
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from followers.models import Follower
from .models import Profile


class ProfileFollowIdentityTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.viewer = User.objects.create_user(username="follow-viewer", password="fixture-only")
        self.target = User.objects.create_user(username="follow-target", password="fixture-only")
        self.target_profile_id = self.target.profile.pk + 50
        Profile.objects.filter(owner=self.target).update(id=self.target_profile_id)
        self.client.force_authenticate(self.viewer)

    def test_follow_and_unfollow_use_user_id_when_profile_id_differs(self):
        response = self.client.get(f"/profiles/{self.target_profile_id}/")
        self.assertEqual(response.status_code, 200)
        self.assertNotEqual(response.data["id"], response.data["owner_id"])
        self.assertEqual(response.data["owner_id"], self.target.pk)
        followed = self.client.post("/followers/", {"followed": response.data["owner_id"]}, format="json")
        self.assertEqual(followed.status_code, 201)
        relationship = Follower.objects.get(pk=followed.data["id"])
        self.assertEqual(relationship.owner, self.viewer)
        self.assertEqual(relationship.followed, self.target)
        profile = self.client.get(f"/profiles/{self.target_profile_id}/")
        self.assertEqual(profile.data["following_id"], relationship.pk)
        self.assertEqual(profile.data["followers_count"], 1)
        self.assertEqual(self.client.delete(f"/followers/{relationship.pk}/").status_code, 204)
        profile = self.client.get(f"/profiles/{self.target_profile_id}/")
        self.assertIsNone(profile.data["following_id"])
        self.assertEqual(profile.data["followers_count"], 0)

    def test_profile_owner_id_is_read_only(self):
        profile = Profile.objects.get(owner=self.viewer)
        response = self.client.patch(f"/profiles/{profile.pk}/", {"owner_id": self.target.pk}, format="json")
        self.assertEqual(response.status_code, 200)
        profile.refresh_from_db()
        self.assertEqual(profile.owner_id, self.viewer.pk)
        self.assertEqual(response.data["owner_id"], self.viewer.pk)
