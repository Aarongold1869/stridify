# Spotify OAuth Flow - Fixed for ngrok Cross-Domain

## Changes Made

### 1. CSRF Configuration (settings.py)
Added CSRF_TRUSTED_ORIGINS for ngrok:
```python
CSRF_TRUSTED_ORIGINS = [
    'https://endowment-sleep-starting.ngrok-free.dev',
    'http://localhost:8000',
    'http://127.0.0.1:8000',
]
```

### 2. OAuth State Management (models.py)
New `SpotifyOAuthState` model to track state across domain changes:
- Stores user + state parameter in database
- Survives localhost ↔ ngrok redirect
- Cleaned up after use

### 3. Manual State Generation (views.py)
Updated `spotify_login` to:
- Generate secure random state using UUID
- Store state in database
- Build authorization URL manually with state parameter
- State is properly included in Spotify redirect URL

### 4. CSRF Exempt Callback (views.py)
Marked `spotify_callback` with `@csrf_exempt`:
- Spotify redirect is not a CSRF attack
- Receives authorization code + state from Spotify
- Looks up user from state in database
- Exchanges code for token using spotipy

## OAuth Flow (Updated)

```
User clicks "Connect Spotify" on localhost
  ↓
[spotify_login]
  - Generate state = UUID
  - Save SpotifyOAuthState(user=testrunner, state=abc123...)
  - Build auth URL: https://accounts.spotify.com/authorize?...&state=abc123...
  - Redirect to auth URL
  ↓
Spotify login/authorize on Spotify domain
  ↓
Spotify redirects to ngrok callback
  GET https://endowment-sleep-starting.ngrok-free.dev/auth/spotify/callback/?code=...&state=abc123...
  ↓
[spotify_callback]
  - Extract state from query params: state='abc123...'
  - Look up: SpotifyOAuthState.objects.get(state='abc123...')
  - Find user: testrunner
  - Exchange code for token
  - Save SpotifyAuth
  - Sync library
  - Generate playlists
  - Delete OAuthState
  - Redirect to localhost dashboard
  ↓
User back on localhost dashboard - Spotify connected!
```

## Key Improvements

✅ State parameter properly included in authorization URL
✅ CSRF validation skipped for Spotify redirect (safe)
✅ User identified via state, not session (works across domains)
✅ All OAuth data stored securely in database
✅ Automatic cleanup of used OAuth states

## Testing

Run: `python debug_state.py` - shows authorization URL with state parameter
Run: `python test_oauth_state.py` - verifies state storage/retrieval
