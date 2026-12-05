"""Installer commands and prompts shared by both websites."""

from ebrain.cli import connect
from ebrain.contracts import views
from ebrain.web import cli_package, installer

ONE_WINDOWS = "irm {server}{path} | iex"
ONE_UNIX = "curl -fsSL {server}{path} | sh"
# the installer reads this and shows the sessions of that period for approval
RESTORE_WINDOWS = "$env:EBRAIN_HISTORY_DAYS={days}; irm {server}{path} | iex"
RESTORE_UNIX = "curl -fsSL {server}{path} | EBRAIN_HISTORY_DAYS={days} sh"
FRESH = "Start fresh from today"
RESTORE = "Restore my previous knowledge"
PERIODS = ("Last 7 days", "Last 14 days", "Last 30 days", "Last 50 days", "Custom")
RESTORE_PROMPT = "Restore my approved E-BRAIN history and save each part."

CLI_WINDOWS = '& "$(uv tool dir)\\ebrain\\Scripts\\python.exe" -P -m ebrain.cli'
CLI_UNIX = '"$(uv tool dir)/ebrain/bin/python" -P -m ebrain.cli'
MANAGE = ("capture status", "capture off", "capture on", "history approve --days 14", "history status")

INSTALL_WINDOWS = """py -3.12 -m venv "$env:LOCALAPPDATA\\ebrain-cli"
& "$env:LOCALAPPDATA\\ebrain-cli\\Scripts\\python.exe" -m pip install "$HOME\\Downloads\\{package}"
& "$env:LOCALAPPDATA\\ebrain-cli\\Scripts\\python.exe" -m ebrain.cli connect --server {server}"""

INSTALL_UNIX = """python3.12 -m venv ~/.local/share/ebrain-cli
~/.local/share/ebrain-cli/bin/python -m pip install ~/Downloads/{package}
~/.local/share/ebrain-cli/bin/python -m ebrain.cli connect --server {server}"""

DISCONNECT = ("capture off", "logout --agent claude-code")


def _commands(actions: tuple[str, ...]) -> views.PlatformCommands:
    return views.PlatformCommands(
        windows=[f"{CLI_WINDOWS} {action}" for action in actions],
        unix=[f"{CLI_UNIX} {action}" for action in actions],
    )


def setup_info(server: str) -> views.SetupInfo:
    return views.SetupInfo(
        server=server,
        windows_command=ONE_WINDOWS.format(server=server, path=installer.WINDOWS_PATH),
        unix_command=ONE_UNIX.format(server=server, path=installer.UNIX_PATH),
        restore_windows_command=RESTORE_WINDOWS.format(server=server, path=installer.WINDOWS_PATH, days="{days}"),
        restore_unix_command=RESTORE_UNIX.format(server=server, path=installer.UNIX_PATH, days="{days}"),
        restore_periods=[int(period.split()[1]) for period in PERIODS[:-1]],
        restore_min=1,
        restore_max=3650,
        restore_prompt=RESTORE_PROMPT,
        demo_save_prompt=connect.DEMO_SAVE,
        demo_ask_prompt=connect.DEMO_ASK,
        manage_commands=_commands(MANAGE),
        disconnect_commands=_commands(DISCONNECT),
        manual_install=views.ManualInstall(
            windows=INSTALL_WINDOWS.format(server=server, package=cli_package.FILE_NAME),
            unix=INSTALL_UNIX.format(server=server, package=cli_package.FILE_NAME),
        ),
        package_path=installer.PACKAGE_PATH,
        package_file=cli_package.FILE_NAME,
    )
