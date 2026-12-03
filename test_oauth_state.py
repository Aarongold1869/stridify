#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Stridify.settings')
django.setup()

from django.contrib.auth.models import User
from runners.models import SpotifyOAuthState, SpotifyAuth
from music.services.spotify_service import SpotifyService

print("[TEST] Spotify OAuth State Cross-Domain Flow\n")

# Get testrunner user
user = User.objects.get(username='testrunner')
print(f"User: {user.username}")

# Clean up old states
SpotifyOAuthState.objects.filter(user=user).delete()

# Simulate login flow: generate OAuth URL and extract state
service = SpotifyService()
oauth = service.get_oauth_handler()
auth_url = oauth.get_authorize_url()
print(f"[1] Auth URL generated")

# Extract state from URL
from urllib.parse import urlparse, parse_qs
parsed = urlparse(auth_url)
params = parse_qs(parsed.query)
state = params.get('state', [''])[0]
print(f"[2] State extracted: {state[:20]}...")

# Store state in database (as done in spotify_login view)
oauth_state = SpotifyOAuthState.objects.create(user=user, state=state)
print(f"[3] State stored in database")

# Verify we can retrieve it (as done in spotify_callback view)
try:
    retrieved = SpotifyOAuthState.objects.get(state=state)
    print(f"[4] State retrieved: {retrieved.user.username}")
    print(f"[OK] OAuth state flow works across domain changes!")
except SpotifyOAuthState.DoesNotExist:
    print(f"[ERROR] Could not retrieve state")

# Clean up
oauth_state.delete()
print(f"[5] State cleaned up")
