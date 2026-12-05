"""Settings read from the credentials of the systemd unit."""

import os
from typing import Annotated

from pydantic import StringConstraints
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
)

VERSION = r"[0-9]+\.[0-9]+\.[0-9]+"


class Settings(BaseSettings):
    """Every field is required and has no default."""

    # despliegue.md, «Configuración»: the units load the credentials
    # folder with this prefix.
    model_config = SettingsConfigDict(env_prefix="app_")

    # autenticacion.md: the Android origins of the keys that sign
    # the apps of this deployment.
    app_origins: list[str]
    # autenticacion.md: where a notice tells the holder to write.
    contact: str
    database_url: str
    # The domain of this machine: the RP ID of the passkeys.
    domain: str
    # The key of this deployment as a client of Equipaggio.
    equipaggio_key: str
    # fastapi.md, «Correo y SMS»: the public key with which Equipaggio
    # signs its webhooks, whpk_ and its 32 bytes in base64.
    equipaggio_webhook_key: Annotated[str, StringConstraints(pattern=r"^whpk_[A-Za-z0-9+/]{43}=$")]
    # The service account of Firebase; {} without FCM.
    firebase_credentials: dict[str, str]
    health_token: str
    min_client_versions: dict[str, Annotated[str, StringConstraints(pattern=f"^{VERSION}$")]]
    page_token_key: str
    # autenticacion.md: 256 random bits that sign the refresh tokens.
    refresh_key: str
    # autenticacion.md: the fixed code of each review phone, by its
    # number; {} without one.
    review_codes: dict[
        Annotated[str, StringConstraints(pattern=r"^\+[1-9][0-9]{7,14}$")],
        Annotated[str, StringConstraints(pattern=r"^[0-9]{6}$")],
    ]
    # autenticacion.md: the code that registers the first superadmin.
    setup_code: str
    # The SMS hash of each Android app, by the piece of its User-Agent.
    sms_hashes: dict[str, str]
    valkey_url: str
    # fastapi.md: 32 random bytes, the private key of VAPID.
    vapid_key: str

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        """Read only the credentials: a value comes from one place."""
        return (file_secret_settings,)


settings = Settings(_secrets_dir=os.environ["CREDENTIALS_DIRECTORY"])
