"""Rehearse legacy-to-modern migrations with synthetic rows only.

Run against the explicitly guarded disposable local database. No hosted
database, secrets, or Cloudinary calls. This does not certify real data.
"""
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from spoodle_space.test_environment import require_test_database

phase = sys.argv[1]
expected = {
    "seed": "spoodle_space.test_settings",
    "verify": "spoodle_space.modernization_test_settings",
}[phase]
if os.environ.get("DJANGO_SETTINGS_MODULE") != expected:
    raise RuntimeError("Unexpected rehearsal settings")
require_test_database(os.environ, required=True)
import django
django.setup()
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import PBKDF2PasswordHasher
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from posts.models import Post
from profiles.models import Profile
from dogprofiles.models import DogProfile

User = get_user_model()
USERNAME = "migration-rehearsal-fixture"
PASSWORD = "Synthetic-rehearsal-only-27!"
TITLE = "Migration rehearsal synthetic post"
IMAGE = "images/synthetic-existing-media.png"
EVIDENCE = ROOT / "migration-rehearsal.json"
assert connection.vendor == "postgresql"
if phase == "seed":
    assert not User.objects.filter(username=USERNAME).exists()
    user = User.objects.create(
        username=USERNAME,
        password=PBKDF2PasswordHasher().encode(PASSWORD, "syntheticmigrationfixture"),
    )
    profile = Profile.objects.get(owner=user)
    profile.name = "Synthetic profile"
    profile.image = IMAGE
    profile.save(update_fields=["name", "image"])
    post = Post.objects.create(owner=user, title=TITLE, content="Synthetic existing content", image=IMAGE)
    dog = DogProfile.objects.create(owner=user, dog_name="Synthetic dog", dog_age="3")
    EVIDENCE.write_text(json.dumps({"user": user.pk, "profile": profile.pk, "post": post.pk,
                                   "dog": dog.pk}) + "\n")
    print("Seeded synthetic legacy records and media references.")
else:
    ids = json.loads(EVIDENCE.read_text())
    user = User.objects.get(pk=ids["user"], username=USERNAME)
    assert PBKDF2PasswordHasher().verify(PASSWORD, user.password)
    profile = Profile.objects.get(pk=ids["profile"], owner=user)
    assert profile.name == "Synthetic profile" and profile.image.name == IMAGE
    post = Post.objects.get(pk=ids["post"], owner=user)
    assert post.title == TITLE and post.content == "Synthetic existing content"
    assert post.image.name == IMAGE
    dog = DogProfile.objects.get(pk=ids["dog"], owner=user)
    assert dog.dog_name == "Synthetic dog" and dog.dog_age == "3"
    executor = MigrationExecutor(connection)
    assert not executor.migration_plan(executor.loader.graph.leaf_nodes())
    print("Legacy-to-modern migration preserved synthetic IDs, password hash, relations and media references; no pending migrations.")
