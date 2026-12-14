"""Trusted operator CLI. Never accept passwords as command arguments."""
import argparse
import getpass
import os

import psycopg

from redai.identity import IdentityService, InvalidIdentity, migrate


def main() -> int:
    parser = argparse.ArgumentParser(description="RedAI local identity operator commands")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("migrate")
    admin = commands.add_parser("create-admin")
    admin.add_argument("--email", required=True)
    admin.add_argument("--name", required=True)
    args = parser.parse_args()
    database_url = os.environ.get("DATABASE_URL", "")
    if not database_url:
        print("DATABASE_URL is required")
        return 1
    try:
        migrate(database_url)
        if args.command == "create-admin":
            password = getpass.getpass("New administrator password: ")
            if password != getpass.getpass("Confirm password: "):
                print("Passwords do not match")
                return 1
            IdentityService(database_url).create_admin(args.email, args.name, password)
            print("Local administrator created")
        else:
            print("Identity schema ready")
        return 0
    except (InvalidIdentity, psycopg.Error, RuntimeError):
        print("Operation failed; check input, database availability or existing account")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
