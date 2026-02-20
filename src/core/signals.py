import logging
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.core.cache import cache
from django.db.utils import ProgrammingError
from .models import LoggerConfig


CACHE_KEY = "dynamic_logger_levels"
CACHE_KEY_VERSION = "dynamic_logger_version"


def rebuild_cache():
    """
    Rebuild cache and bump version.
    Database is source of truth.
    """
    try:
        configs = {
            obj.name: obj.level
            for obj in LoggerConfig.objects.all()
        }

        cache.set(CACHE_KEY, configs, timeout=None)

        # Safely increment version
        try:
            cache.incr(CACHE_KEY_VERSION)
        except Exception:
            cache.set(CACHE_KEY_VERSION, 1, timeout=None)

    except ProgrammingError:
        # Table does not exist during migrations
        pass

    except Exception:
        # Redis unavailable
        pass


@receiver(post_save, sender=LoggerConfig)
def update_logger_on_save(sender, instance, **kwargs):
    rebuild_cache()


@receiver(post_delete, sender=LoggerConfig)
def update_logger_on_delete(sender, **kwargs):
    rebuild_cache()
