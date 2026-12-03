from django.contrib import admin
from runners.models import RunnerProfile, UserGenrePreference, SpotifyAuth, SpotifyOAuthState


@admin.register(RunnerProfile)
class RunnerProfileAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "height_display",
        "leg_length_display",
        "target_pace_display",
        "created_at",
    )
    list_filter = ("created_at", "updated_at")
    search_fields = ("user__username", "user__email")
    readonly_fields = ("created_at", "updated_at")
    ordering = ("-created_at",)

    fieldsets = (
        (
            "User",
            {
                "fields": ("user",),
            },
        ),
        (
            "Physical Dimensions",
            {
                "fields": ("height_inches", "leg_length_inches"),
            },
        ),
        (
            "Preferences",
            {
                "fields": ("pace_unit", "race_type"),
            },
        ),
        (
            "Running Paces (seconds/km)",
            {
                "fields": (
                    "target_pace_seconds",
                    "pace_easy_seconds",
                    "pace_tempo_seconds",
                    "pace_threshold_seconds",
                    "pace_interval_seconds",
                    "pace_long_seconds",
                    "pace_race_seconds",
                ),
            },
        ),
        (
            "Measurements",
            {
                "fields": (
                    "measured_step_length_inches",
                    "measured_pace_seconds",
                ),
            },
        ),
        (
            "Metadata",
            {
                "fields": ("created_at", "updated_at"),
                "classes": ("collapse",),
            },
        ),
    )

    def height_display(self, obj):
        if obj.height_inches:
            feet = int(obj.height_inches // 12)
            inches = int(obj.height_inches % 12)
            return f"{feet}'{inches}\" ({obj.height_inches}\")"
        return "—"
    height_display.short_description = "Height"

    def leg_length_display(self, obj):
        if obj.leg_length_inches:
            return f"{obj.leg_length_inches}\""
        return "—"
    leg_length_display.short_description = "Leg Length"

    def target_pace_display(self, obj):
        if obj.target_pace_seconds:
            minutes = obj.target_pace_seconds // 60
            seconds = obj.target_pace_seconds % 60
            return f"{minutes}:{seconds:02d}/km"
        return "—"
    target_pace_display.short_description = "Target Pace"


@admin.register(UserGenrePreference)
class UserGenrePreferenceAdmin(admin.ModelAdmin):
    list_display = ("user", "genre", "preference_weight", "preference_bar")
    list_filter = ("genre", "preference_weight")
    search_fields = ("user__username", "genre__name")
    ordering = ("-preference_weight", "user__username")

    fieldsets = (
        (
            "Preference",
            {
                "fields": ("user", "genre", "preference_weight"),
            },
        ),
    )

    def preference_bar(self, obj):
        # Visual representation of preference weight (0-5 scale)
        filled = int(obj.preference_weight)
        empty = 5 - filled
        return "█" * filled + "░" * empty
    preference_bar.short_description = "Weight"


@admin.register(SpotifyAuth)
class SpotifyAuthAdmin(admin.ModelAdmin):
    list_display = ("user", "spotify_user_id_display", "is_expired_display", "created_at", "updated_at")
    list_filter = ("created_at", "updated_at")
    search_fields = ("user__username", "user__email", "spotify_user_id")
    readonly_fields = ("spotify_user_id", "access_token", "refresh_token", "token_expires_at", "created_at", "updated_at")
    ordering = ("-created_at",)

    fieldsets = (
        (
            "User",
            {
                "fields": ("user",),
            },
        ),
        (
            "Spotify Account",
            {
                "fields": ("spotify_user_id",),
            },
        ),
        (
            "Authentication Tokens",
            {
                "fields": ("access_token", "refresh_token", "token_expires_at", "scope"),
                "classes": ("collapse",),
            },
        ),
        (
            "Metadata",
            {
                "fields": ("created_at", "updated_at"),
                "classes": ("collapse",),
            },
        ),
    )

    def spotify_user_id_display(self, obj):
        return f"{obj.spotify_user_id[:20]}..." if obj.spotify_user_id else "—"
    spotify_user_id_display.short_description = "Spotify User ID"

    def is_expired_display(self, obj):
        if obj.is_expired:
            return "✗ Expired"
        else:
            return "✓ Active"
    is_expired_display.short_description = "Status"


@admin.register(SpotifyOAuthState)
class SpotifyOAuthStateAdmin(admin.ModelAdmin):
    list_display = ("user", "state_display", "created_at", "age_display")
    list_filter = ("created_at",)
    search_fields = ("user__username", "user__email", "state")
    readonly_fields = ("user", "state", "created_at")
    ordering = ("-created_at",)

    fieldsets = (
        (
            "OAuth State",
            {
                "fields": ("user", "state", "created_at"),
            },
        ),
    )

    def state_display(self, obj):
        return f"{obj.state[:20]}..."
    state_display.short_description = "State"

    def age_display(self, obj):
        from django.utils import timezone
        from datetime import timedelta
        age = timezone.now() - obj.created_at
        if age < timedelta(minutes=1):
            return "Just now"
        elif age < timedelta(minutes=5):
            return f"{age.total_seconds() / 60:.0f}m ago"
        elif age < timedelta(hours=1):
            return f"{age.total_seconds() / 60:.0f}m ago"
        else:
            return f"{age.total_seconds() / 3600:.0f}h ago"
    age_display.short_description = "Created"
