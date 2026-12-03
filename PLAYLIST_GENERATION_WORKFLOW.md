# Stridify Automatic Playlist Generation Workflow

## Overview
When a user connects their Spotify account, Stridify automatically:
1. Syncs all liked songs from Spotify
2. Analyzes genres and artist preferences from the library
3. Generates playlists for each **pace × genre** combination
4. Names playlists automatically (e.g., "30 min hip hop tempo - 7:40/km")

## User Flow

### 1. User Creates Profile
- User registers and sets up running profile
- Provides height, leg length (optional)
- Specifies target paces for different workout types:
  - Easy Run
  - Tempo Run
  - Threshold Run
  - Interval/Speed Work
  - Long Run
  - Race Pace
- Selects preferred distance unit (km or miles)
- Selects goal race type (5K, 10K, Half Marathon, Marathon)

### 2. User Authenticates Spotify
- Navigates to dashboard
- Sees "Connect Spotify" button (if not already connected)
- Clicks button → redirects to `/auth/spotify/login/`
- Session user ID saved to prevent session hijacking
- Redirects to Spotify OAuth login
- User authorizes Stridify to access playlist and library data

### 3. Spotify OAuth Callback
- Spotify redirects to `/auth/spotify/callback/?code=<AUTH_CODE>`
- Web view exchanges code for access token
- Stores SpotifyAuth record with:
  - access_token
  - refresh_token (if available)
  - spotify_user_id
  - token_expires_at

### 4. Library Sync
- Syncs ALL liked songs from user's Spotify library (paginated)
- Fetches audio features (BPM) from Spotify
- Falls back to SonoVault ISRC lookup for accurate BPM
- Falls back to Last.fm estimate if needed
- Stores tracks in database with:
  - Spotify ID, title, artist, album
  - BPM (tempo in beats per minute)
  - Genres (from Spotify artist data)
  - Duration

### 5. Genre Analysis
- Extracts all genres from synced library tracks
- If no genres found, uses first available genre as default
- These genres drive playlist generation

### 6. Automatic Playlist Generation
For each **target pace** (easy, tempo, threshold, interval, long, race):
  For each **genre** in user's library:
    1. Calculate cadence (SPM) from target pace
    2. Calculate target BPM for 1.0 sync ratio:
       - BPM = cadence_spm (one beat per step)
    3. Score all tracks matching this genre:
       - Prefer 1.0:1.0 sync (BPM ≈ cadence_spm ±5%)
       - Allow 2.0:1.0 sync (BPM ≈ cadence_spm×2 ±5%) with lower score
       - Exclude 0.5:1.0 sync (half-time)
    4. Select top tracks up to 30-minute duration
    5. Create playlist with auto-generated name:
       - Format: "30min {genre} {pace_label} - {pace_display}"
       - Example: "30min hip hop tempo - 7:40/km"

## Implementation Details

### URLs
- `/auth/spotify/login/` → `spotify_login` view (web)
- `/auth/spotify/callback/` → `spotify_callback` view (web)

### Views
- `spotify_login(request)`: Saves session, redirects to Spotify OAuth
- `spotify_callback(request)`: Handles OAuth callback, syncs library, generates playlists

### Services
- `music.services.spotify_service.SpotifyService`: Spotify API interactions
- `music.services.library_sync.sync_user_library()`: Syncs liked songs
- `playlists.services.auto_generator.auto_generate_playlists()`: Creates playlists for each pace × genre combo
- `runners.services.cadence.resolve_runner_cadence()`: Calculates cadence from pace
- `music.services.tempo.calculate_target_bpm()`: Calculates target BPM from cadence

### Database Models
- `runners.models.SpotifyAuth`: Stores OAuth tokens, user ID, expiry
- `music.models.Track`: Synced Spotify tracks with BPM and genres
- `playlists.models.Playlist`: Generated playlists with target pace/BPM/cadence
- `playlists.models.PlaylistTrack`: Tracks in playlist with sync ratio and match score

## Example

**User Profile:**
- Target Easy Pace: 7:30/km (450 sec/km)
- Height: 71 inches
- Preferred Unit: Miles

**After Spotify Connect:**
1. Library sync: 50 liked songs
2. Genres found: Hip Hop, Electronic, Rock, Pop

**Playlists Generated:**
- "30min hip hop easy run - 7:30/km" (118 SPM ≈ 118 BPM)
- "30min electronic easy run - 7:30/km"
- "30min rock easy run - 7:30/km"
- "30min pop easy run - 7:30/km"
- ... (repeat for tempo, threshold, interval, long, race paces)

**Result:** 4 genres × 6 pace types = 24 playlists auto-generated!

## Future Enhancements
1. Manual genre/artist preferences if no liked songs
2. Customizable playlist duration
3. Playlist regeneration on new library items
4. Playlist export to Spotify
5. Wearable integration for automatic cadence measurement
