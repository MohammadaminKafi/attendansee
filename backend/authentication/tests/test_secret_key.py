"""
Regression tests for SECRET_KEY resolution (attendansee_backend/security.py).

SECRET_KEY is also SIMPLE_JWT's SIGNING_KEY, so a publicly known value lets anyone
forge an access token for any user. These tests need no database.
"""
import hashlib
import os
import subprocess
import sys
from pathlib import Path

import pytest
from django.core.exceptions import ImproperlyConfigured

from attendansee_backend.security import DEV_ONLY_SECRET_KEY, resolve_secret_key

STRONG_KEY = 'k3J9-q_Vb2xN8wTz4LpR6sYc1HmUe0GdAa7fWtQ5nZo'
PUBLISHED = 'published-placeholder-value'
PUBLISHED_DIGESTS = frozenset({hashlib.sha256(PUBLISHED.encode()).hexdigest()})
BACKEND_DIR = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize('value', [None, '', '   '])
def test_missing_key_is_rejected_in_production(value):
    with pytest.raises(ImproperlyConfigured, match='must be set'):
        resolve_secret_key(value, debug=False)


@pytest.mark.parametrize('value', [None, ''])
def test_missing_key_falls_back_to_dev_key_in_debug(value):
    assert resolve_secret_key(value, debug=True) == DEV_ONLY_SECRET_KEY


def test_django_insecure_key_is_rejected_in_production():
    with pytest.raises(ImproperlyConfigured, match='django-insecure'):
        resolve_secret_key(DEV_ONLY_SECRET_KEY, debug=False)


def test_published_placeholder_is_rejected_in_production():
    with pytest.raises(ImproperlyConfigured, match='placeholder published'):
        resolve_secret_key(PUBLISHED, debug=False, published_digests=PUBLISHED_DIGESTS)


def test_published_placeholder_is_allowed_in_debug():
    assert resolve_secret_key(PUBLISHED, debug=True, published_digests=PUBLISHED_DIGESTS) == PUBLISHED


def test_strong_key_is_accepted_and_stripped():
    assert resolve_secret_key(f'  {STRONG_KEY}\n', debug=False) == STRONG_KEY


def test_repository_env_templates_are_rejected_in_production():
    """The SECRET_KEY values shipped in the repo's env templates must never start production."""
    repo_root = BACKEND_DIR.parent
    templates = [repo_root / '.env.docker', repo_root / '.env.example', BACKEND_DIR / '.env.example']
    values = []
    for template in templates:
        if not template.exists():
            continue
        for line in template.read_text(encoding='utf-8').splitlines():
            if line.startswith('SECRET_KEY='):
                values.append(line.split('=', 1)[1])
    for value in values:
        with pytest.raises(ImproperlyConfigured):
            resolve_secret_key(value, debug=False)


def _import_settings(env_overrides):
    env = {k: v for k, v in os.environ.items() if k not in ('SECRET_KEY', 'DEBUG')}
    env.update(env_overrides)
    return subprocess.run(
        [sys.executable, '-c', 'import attendansee_backend.settings as s; print(s.SECRET_KEY == ' + repr(STRONG_KEY) + ')'],
        cwd=BACKEND_DIR, env=env, capture_output=True, text=True, timeout=60,
    )


def test_settings_refuse_to_load_in_production_without_key():
    result = _import_settings({'DEBUG': 'False'})
    assert result.returncode != 0
    assert 'SECRET_KEY must be set' in result.stderr


def test_settings_load_in_production_with_strong_key():
    result = _import_settings({'DEBUG': 'False', 'SECRET_KEY': STRONG_KEY})
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == 'True'
