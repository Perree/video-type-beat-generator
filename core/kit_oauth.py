# -*- coding: utf-8 -*-
"""Permiso de YouTube para editar videos ya subidos de loop kits.

El token normal solo sube y lee. Cambiar descripciones necesita ``youtube.force-ssl``; el token
reconectado lo guarda y los sync lo usan tal cual está (pedir solo ``youtube.SCOPES`` al
refrescar lo dejaría otra vez sin permiso de edición).
"""
from core import youtube

EDIT_SCOPE = 'https://www.googleapis.com/auth/youtube.force-ssl'
SCOPES = list(youtube.SCOPES) + [EDIT_SCOPE]


def stored_credentials(channel, tokens_dir=None):
    """Token del canal con los permisos que tiene guardados."""
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    creds = Credentials.from_authorized_user_file(youtube._token_path(channel, tokens_dir))
    if not creds.valid:
        creds.refresh(Request())
    return creds
