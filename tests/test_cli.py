import subprocess

import pytest

from zymogen import cli
from zymogen.cli import ZymogenError


def test_a_success_returns_its_data_and_the_command_asks_for_json(fake_cli):
    fake = fake_cli("inbox_add")
    data = cli.run(["inbox", "add", "--workspace", "Main", "-"], cli=fake.command, input="")
    assert [item["id"] for item in data["added"]] == [12]
    assert fake.given["args"] == ["inbox", "add", "--workspace", "Main", "-", "--json"]


@pytest.mark.parametrize("fixture, code, hint", [
    ("beta_off", "beta_off", "Turn on Command Line in Zymogen's Settings › Beta Features."),
    ("license_required", "license_required", "Open Zymogen and choose Buy Now."),
    ("workspace_not_found", "workspace_not_found", "zymogen-cli workspaces list"),
    ("host_unavailable", "host_unavailable", "Open Zymogen once, then try again."),
])
def test_an_error_is_raised_with_zymogens_own_words(fake_cli, fixture, code, hint):
    with pytest.raises(ZymogenError) as raised:
        cli.run(["status"], cli=fake_cli(fixture).command)
    assert raised.value.code == code
    assert raised.value.hint == hint
    assert str(raised.value) == f"{raised.value.message}\n{hint}"


def test_suggestions_are_said_once_since_the_message_carries_them(fake_cli):
    with pytest.raises(ZymogenError) as raised:
        cli.run(["status"], cli=fake_cli("workspace_not_found").command)
    assert raised.value.details["suggestions"] == ["Main"]
    assert str(raised.value).count("Did you mean") == 1


def test_a_path_with_any_letters_reaches_the_cli_intact(fake_cli):
    fake = fake_cli("inbox_add")
    path = "C:\\ComfyUI\\output\\Café 東京_00001_.png\n"
    cli.run(["inbox", "add", "--workspace", "Main", "-"], cli=fake.command, input=path)
    assert fake.given["stdin"] == path


def test_output_that_is_not_json_says_what_the_cli_said():
    with pytest.raises(ZymogenError) as raised:
        cli.read_envelope("", 1, "Unhandled exception.\nSystem.IO.IOException: The pipe is broken.")
    assert raised.value.code == "internal"
    assert "exit code 1" in raised.value.message
    assert raised.value.hint == "System.IO.IOException: The pipe is broken."


def test_another_api_version_is_refused():
    with pytest.raises(ZymogenError) as raised:
        cli.read_envelope('{"apiVersion": 2, "ok": true, "data": {}}', 0)
    assert raised.value.code == "api_version"


def test_a_cli_that_does_not_answer_in_time_is_an_error_not_a_hang():
    def times_out(command, **kwargs):
        raise subprocess.TimeoutExpired(command, kwargs["timeout"])

    with pytest.raises(ZymogenError) as raised:
        cli.run(["status"], cli=["zymogen-cli"], runner=times_out, timeout=120)
    assert raised.value.code == "timeout"
    assert "120 seconds" in raised.value.message


def test_a_cli_that_cannot_be_started_says_how_to_get_one():
    def not_there(command, **kwargs):
        raise FileNotFoundError(command[0])

    with pytest.raises(ZymogenError) as raised:
        cli.run(["status"], cli=["zymogen-cli"], runner=not_there)
    assert raised.value.code == "cli_not_found"
    assert "ZYMOGEN_CLI" in raised.value.hint


LOCAL = "C:\\Users\\a\\AppData\\Local"
ALIAS = LOCAL + "\\Microsoft\\WindowsApps\\zymogen-cli.exe"
PERSONAL = LOCAL + "\\Microsoft\\WindowsApps\\zymogen-personal.exe"


def find(environ, files=(), on_path=None):
    return cli.find_cli(environ=environ, which=(on_path or {}).get, exists=lambda p: p in files)


def test_zymogen_cli_comes_first_when_set():
    assert find({"ZYMOGEN_CLI": '"D:\\dev\\zymogen-cli.exe"', "LOCALAPPDATA": LOCAL},
                files={"D:\\dev\\zymogen-cli.exe", ALIAS}) == ["D:\\dev\\zymogen-cli.exe"]


def test_zymogen_cli_naming_a_missing_file_is_an_error_not_a_fallback():
    with pytest.raises(ZymogenError) as raised:
        find({"ZYMOGEN_CLI": "D:\\gone.exe", "LOCALAPPDATA": LOCAL}, files={ALIAS})
    assert "D:\\gone.exe" in raised.value.message


def test_zymogens_alias_comes_before_path():
    assert find({"LOCALAPPDATA": LOCAL}, files={ALIAS}, on_path={"zymogen-cli": "D:\\bin\\zymogen-cli.exe"}) == [ALIAS]


def test_path_comes_before_personal():
    assert find({"LOCALAPPDATA": LOCAL}, files={PERSONAL},
                on_path={"zymogen-cli": "D:\\bin\\zymogen-cli.exe"}) == ["D:\\bin\\zymogen-cli.exe"]


def test_personal_is_found_last():
    assert find({"LOCALAPPDATA": LOCAL}, files={PERSONAL}) == [PERSONAL]


def test_no_cli_anywhere_says_how_to_get_one():
    with pytest.raises(ZymogenError) as raised:
        find({"LOCALAPPDATA": LOCAL})
    assert raised.value.code == "cli_not_found"
