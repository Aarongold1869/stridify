from django.db import models

# Create your models here.

from django.conf import settings
from django.core.validators import (
    MinValueValidator,
    MaxValueValidator,
)
from django.db import models


class RunnerProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="runner_profile",
    )

    height_inches = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
    )

    leg_length_inches = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
    )

    # User's target pace in seconds per km (kept for backward compatibility)
    target_pace_seconds = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        help_text="Target running pace in seconds per kilometer",
    )

    # Preferred distance unit for display
    pace_unit = models.CharField(
        max_length=10,
        choices=[('km', 'Kilometers'), ('miles', 'Miles')],
        default='km',
    )

    # Race type preference
    race_type = models.CharField(
        max_length=50,
        choices=[
            ('', 'None - focusing on general fitness'),
            ('5k', '5K'),
            ('10k', '10K'),
            ('half_marathon', 'Half Marathon'),
            ('marathon', 'Marathon'),
        ],
        blank=True,
        default='',
    )

    # Specific pace types in seconds per km
    pace_easy_seconds = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        help_text="Easy run pace in seconds per kilometer",
    )

    pace_tempo_seconds = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        help_text="Tempo run pace in seconds per kilometer",
    )

    pace_threshold_seconds = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        help_text="Threshold run pace in seconds per kilometer",
    )

    pace_interval_seconds = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        help_text="Interval/speed work pace in seconds per kilometer",
    )

    pace_long_seconds = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        help_text="Long run pace in seconds per kilometer",
    )

    pace_race_seconds = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        help_text="Race pace in seconds per kilometer",
    )

    # Measured stride length at a specific pace (see measured_pace_seconds)
    # Stride = distance covered in one complete gait cycle (both feet)
    measured_step_length_inches = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        help_text="Runner's actual stride length measured at measured_pace_seconds",
    )

    # Pace at which stride length was measured (seconds per km)
    # Must be paired with measured_step_length_inches
    measured_pace_seconds = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        help_text="Pace (seconds/km) at which measured_step_length_inches was recorded",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Runner Profile"

    def __str__(self):
        return f"{self.user} - Runner Profile"



class UserGenrePreference(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="genre_preferences",
    )

    genre = models.ForeignKey(
        "music.Genre",
        on_delete=models.CASCADE,
        related_name="user_preferences",
    )

    # Allows users to eventually rank their genre preferences.
    preference_weight = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        default=1.0,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(5),
        ],
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "genre"],
                name="unique_user_genre_preference",
            )
        ]

    def __str__(self):
        return f"{self.user} - {self.genre}"


class SpotifyAuth(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="spotify_auth",
    )

    spotify_user_id = models.CharField(
        max_length=255,
        unique=True,
    )

    access_token = models.TextField()

    refresh_token = models.TextField()

    token_expires_at = models.DateTimeField()

    scope = models.CharField(
        max_length=500,
        default="playlist-modify-public playlist-modify-private",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Spotify Authorization"

    def __str__(self):
        return f"{self.user} - Spotify"

    @property
    def is_expired(self):
        from django.utils import timezone
        return timezone.now() >= self.token_expires_at

    def refresh_access_token(self, sp_oauth):
        """Refresh access token using refresh token"""
        token_info = sp_oauth.refresh_access_token(self.refresh_token)

        from django.utils import timezone
        from datetime import timedelta

        self.access_token = token_info['access_token']
        if 'refresh_token' in token_info:
            self.refresh_token = token_info['refresh_token']
        self.token_expires_at = timezone.now() + timedelta(seconds=token_info['expires_in'])
        self.save()

        return self.access_token


class SpotifyOAuthState(models.Model):
    """Track OAuth state across domain changes (localhost -> ngrok)"""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="spotify_oauth_states",
    )

    state = models.CharField(
        max_length=255,
        unique=True,
        db_index=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Spotify OAuth State"

    def __str__(self):
        return f"{self.user} - {self.state[:20]}..."
