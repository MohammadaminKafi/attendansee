"""
Resolution of Django's SECRET_KEY.

SECRET_KEY signs sessions, password-reset tokens and, through SIMPLE_JWT's
SIGNING_KEY, every API access/refresh token. Anyone who knows it can mint a
valid JWT for any user, so production must never run with a key that is
empty, Django's "django-insecure-" development placeholder, or one of the
placeholder values published in this repository's env templates.
"""
import hashlib

from django.core.exceptions import ImproperlyConfigured

# Development-only fallback, used when DEBUG is on and no SECRET_KEY is set.
DEV_ONLY_SECRET_KEY = 'django-insecure-c$(6#78fthb(-^a1jahwg#j%q*$--_*(f609c1*l==&d=ru9d5'

# SHA-256 digests of the SECRET_KEY placeholders shipped in this public repository
# (.env.docker / .env.example and backend/.env.example). The README's quick start
# copies .env.docker verbatim, so deployments may still run with them.
PUBLISHED_SECRET_KEY_SHA256 = frozenset({
    '74cd978f063f4231c7de8e66f4009c4fbea86a8e7f5a2d567b70edc8a35216f2',
    '55a2aa619c852bbc2a756b83696b60ab1b91ab7163f3e0d8463da815fb93a268',
})

_GENERATE_HINT = (
    'Generate one with: python -c "import secrets; print(secrets.token_urlsafe(50))" '
    'and set it as SECRET_KEY in your .env (see README).'
)


def resolve_secret_key(env_value, debug, published_digests=PUBLISHED_SECRET_KEY_SHA256):
    """Return the SECRET_KEY to use, or raise ImproperlyConfigured."""
    key = (env_value or '').strip()
    if not key:
        if debug:
            return DEV_ONLY_SECRET_KEY
        raise ImproperlyConfigured('SECRET_KEY must be set when DEBUG is False. ' + _GENERATE_HINT)

    if debug:
        return key

    if key.startswith('django-insecure-'):
        raise ImproperlyConfigured(
            'SECRET_KEY is a "django-insecure-" development key and must not be used when DEBUG is False. '
            + _GENERATE_HINT
        )
    if hashlib.sha256(key.encode('utf-8')).hexdigest() in published_digests:
        raise ImproperlyConfigured(
            'SECRET_KEY is a placeholder published in this repository (an .env template default). '
            'Anyone can forge API tokens with it. Rotate it: ' + _GENERATE_HINT
        )
    return key
