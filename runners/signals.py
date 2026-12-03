from django.db.models.signals import post_save
from django.dispatch import receiver
from runners.models import RunnerProfile
from playlists.models import Playlist


@receiver(post_save, sender=RunnerProfile)
def regenerate_playlists_on_pace_change(sender, instance, created, update_fields, **kwargs):
    """
    When runner profile paces change, delete and regenerate playlists.

    This ensures playlists always match the current target paces.
    """
    if created:
        # New profile - no playlists to regenerate yet
        return

    # Check if any pace fields were updated
    pace_fields = {
        'pace_easy_seconds',
        'pace_tempo_seconds',
        'pace_threshold_seconds',
        'pace_interval_seconds',
        'pace_long_seconds',
        'pace_race_seconds',
    }

    # If update_fields is None, all fields were updated (safe to assume paces changed)
    paces_changed = update_fields is None or bool(pace_fields & set(update_fields))

    if paces_changed:
        # Delete old playlists
        Playlist.objects.filter(user=instance.user).delete()

        # Regenerate new playlists with updated paces
        try:
            from playlists.services.auto_generator import auto_generate_playlists
            auto_generate_playlists(instance.user)
        except Exception as e:
            # Log error but don't fail the profile save
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Failed to regenerate playlists for user {instance.user.id}: {e}")
