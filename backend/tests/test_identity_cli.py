import sys
from unittest.mock import patch

from pytest import CaptureFixture, MonkeyPatch

from redai.identity import InvalidIdentity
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


def test_cli_safe_password_validation(
    monkeypatch: MonkeyPatch, capsys: CaptureFixture[str],
) -> None:
    monkeypatch.setenv("DATABASE_URL", "fixture")
    monkeypatch.setattr(sys, "argv", [
        "identity_cli", "create-admin", "--email", "fixture@example.test", "--name", "Fixture",
    ])
    with (
        patch("redai.identity_cli.migrate"),
        patch("redai.identity_cli.getpass.getpass", return_value="short"),
        patch("redai.identity_cli.IdentityService") as service,
    ):
        service.return_value.create_admin.side_effect = InvalidIdentity(
            "Password must contain 15 to 256 characters"
        )
        assert main() == 1
    assert "Password must contain 15 to 256 characters" in capsys.readouterr().out
