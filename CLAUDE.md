# Stridify — Running Playlist Generator

## Current Status: Working MVP ✓

**Last Updated:** Dec 1, 2024 (This session)
**Working Features:**
- User Spotify OAuth + library sync (50+ liked songs)
- Cadence calculation (corrected Dec 1 — now pace-dependent)
- Playlist generation with BPM matching
- SonoVault integration for accurate BPM data
- Spotify playlist export
- Friendly naming (e.g., "30min Run - Pace 8:03/mile")

**Active User Test Case:**
- Username: `user_session` (Spotify connected)
- Pace: 7:30 min/km (450 seconds/km) → 118 SPM → matches 100-130 BPM library
- Example playlist: https://open.spotify.com/playlist/1Ee9gXu2sldIF7sCvpDfo1

## Critical Bugs Fixed (Dec 1)

### 1. Cadence Calculation Unit Mismatch
**Problem:** Cadence was constant (160 SPM) for all paces
**Root Cause:** `calculate_cadence()` expects pace in seconds/mile, but we passed seconds/km
**Fix:** Added conversion in `resolve_runner_cadence()` using `KM_PER_MILE = 1.60934`
**File:** `runners/services/cadence.py:205+`

### 2. Model Design Flaw
**Problem:** `measured_cadence_spm` as single value broke multi-pace playlists
**Root Cause:** Cadence is pace-dependent; runners have different cadences at different paces
**Fix:** Replaced with `measured_step_length_inches + measured_pace_seconds` (paired values)
**Migration:** `runners/migrations/0004_remove_runnerprofile_cadence_observed_pace_seconds_and_more.py`

### 3. Recommendation Engine Genre Filter Too Strict
**Problem:** Only 1 track found at target BPM (should be 280+)
**Root Cause:** Genre filter eliminated 302/309 synced Spotify tracks (no genres assigned)
**Fix:** Skip genre filter when synced library lacks genre metadata
**File:** `playlists/services/recommendation.py:313+`

## Unit Convention ✓

**All pace measurements are NOW in seconds/km** (verified Dec 1):
- `RunnerProfile.target_pace_seconds` → seconds/km (e.g., 450 = 7:30/km)
- `Playlist.target_pace_seconds` → seconds/km
- Conversion to miles only at display layer (generator.py:29-38, admin.py, serializers.py)
- Internal calculations always use km-based units

## Known Issues

### Spotify Search Fallback (Non-critical)
**Error:** `HTTP 400: Invalid limit` when recommendation engine tries to search Spotify
**Impact:** Fallback doesn't trigger, but enough local tracks exist so playlists still generate
**Location:** `playlists/services/recommendation.py:238+`
**Next Step:** Debug spotipy search parameter passing

## How to Test (Fresh Session)

```python
# 1. Verify cadence varies by pace
from runners.services.cadence import resolve_runner_cadence
result = resolve_runner_cadence(
    target_pace_seconds=450,  # 7:30/km
    height_inches=71,
)
assert result.cadence_spm == Decimal('118')  # Should vary by pace

# 2. Generate end-to-end
from playlists.services.generator import generate_playlist, PlaylistGenerationRequest
result = generate_playlist(
    PlaylistGenerationRequest(
        user=user_session,
        playlist_name="test",
        duration_minutes=30,
    )
)
assert result.tracks_selected > 5  # Should have >5 tracks now
```

## Next Steps (Priority Order)

1. **Fix Spotify Search Bug** — Debug "Invalid limit" error in recommendation fallback
2. **Sync Genres** — Enhance Spotify artist genre sync (currently 302/309 tracks have no genres)
3. **UI/Frontend** — Build user-facing web interface (currently CLI/Django admin only)
4. **Multiple Paces** — Allow users to generate playlists for different running paces
5. **Wearable Integration** — Strava/Garmin/Apple Fitness for automatic cadence measurement

## Files Modified This Session

- `runners/models.py` — Removed `measured_cadence_spm`, added `measured_pace_seconds`
- `runners/services/cadence.py` — Fixed unit conversion, removed measured_cadence priority
- `playlists/services/generator.py` — Added friendly naming, Spotify-only track filter
- `playlists/services/recommendation.py` — Fixed genre filter logic
- `music/services/spotify_service.py` — Fixed deprecated `/v1/users/{id}/playlists` endpoint

## Git History

```
d50102f - todo
1a18e4c - successfull e2e test
37f3396 - Integrate SonoVault API for accurate BPM enrichment
1b5fa8e - no bpm data sad
368cc00 - Clean up .cache security issue and add defensive warnings
```

Need to commit Dec 1 fixes: Cadence bug, model refactor, recommendation engine fix
