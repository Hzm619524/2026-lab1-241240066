"""Application entry point."""

from __future__ import annotations

from app.db import Database
from app.ui.login_window import LoginWindow


def main() -> None:
    """Initialize the database and open the login window."""
    database = Database()
    database.initialize()
    LoginWindow(database).mainloop()


if __name__ == "__main__":
    main()
