import sys
from unittest.mock import patch

from pytest import MonkeyPatch

from redai.identity_cli import main


def test_cli_requires_database(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setattr(sys, "argv", ["identity_cli", "migrate"])
    assert main() == 1


def test_cli_migrate_and_password_confirmation(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "fixture")
    monkeypatch.setattr(sys, "argv", ["identity_cli", "migrate"])
    with patch("redai.identity_cli.migrate") as migrate:
        assert main() == 0
        migrate.assert_called_once_with("fixture")
    monkeypatch.setattr(sys, "argv", [
        "identity_cli", "create-admin", "--email", "fixture@example.test", "--name", "Fixture",
    ])
    with (
        patch("redai.identity_cli.migrate"),
        patch("redai.identity_cli.getpass.getpass", side_effect=["one", "two"]),
    ):
        assert main() == 1
    with (
        patch("redai.identity_cli.migrate"),
        patch("redai.identity_cli.getpass.getpass", return_value="synthetic-password"),
        patch("redai.identity_cli.IdentityService") as service,
    ):
        assert main() == 0
        service.return_value.create_admin.assert_called_once_with(
            "fixture@example.test", "Fixture", "synthetic-password",
        )
    with patch("redai.identity_cli.migrate", side_effect=RuntimeError):
        assert main() == 1
