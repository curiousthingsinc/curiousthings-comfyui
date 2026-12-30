import functools

import pytest

from imagent import cli, inbox
from imagent.cli import ImagentError

PATHS = ["C:\\ComfyUI\\output\\Imagent_00001_.png", "C:\\ComfyUI\\output\\Imagent_00002_.png",
         "C:\\ComfyUI\\output\\Imagent_00003_.png"]


def over(fake):
    return functools.partial(cli.run, cli=fake.command)


def test_the_paths_go_on_stdin_one_per_line(fake_cli):
    fake = fake_cli("inbox_add")
    inbox.add("Main", PATHS, run=over(fake))
    assert fake.given["args"] == ["inbox", "add", "--workspace", "Main", "-", "--json"]
    assert fake.given["stdin"].splitlines() == PATHS


def test_the_result_says_what_became_of_each_image(fake_cli):
    text = inbox.add("Main", PATHS, run=over(fake_cli("inbox_add")))
    assert text == "1 image sent to the Inbox of Main; 1 image already in its Inbox; 1 image already in Main."


def test_the_workspace_is_named_as_typed_without_its_spaces(fake_cli):
    fake = fake_cli("inbox_add")
    inbox.add("  Main  ", PATHS, run=over(fake))
    assert fake.given["args"][3] == "Main"


def test_no_workspace_named_is_an_error_before_imagent_is_asked():
    def never(*args, **kwargs):
        raise AssertionError("the CLI was run")

    with pytest.raises(ImagentError) as raised:
        inbox.add("   ", PATHS, run=never)
    assert raised.value.code == "usage"


def test_files_imagent_refused_are_an_error_that_names_them(fake_cli):
    with pytest.raises(ImagentError) as raised:
        inbox.add("Main", PATHS, run=over(fake_cli("inbox_add_refused")))
    assert raised.value.code == "not_sent"
    assert "Imagent_00001_.png" in raised.value.message
    assert "notes.txt" in raised.value.message


def test_a_workspace_imagent_does_not_have_comes_back_with_its_suggestion(fake_cli):
    with pytest.raises(ImagentError) as raised:
        inbox.add("Mian", PATHS, run=over(fake_cli("workspace_not_found")))
    assert raised.value.code == "workspace_not_found"
    assert 'Did you mean "Main"?' in str(raised.value)


def answering(fake_cli, **fixtures):
    """A run that answers each command (its first word) with its own fixture."""
    return lambda args, **given: cli.run(args, cli=fake_cli(fixtures[args[0]]).command, **given)


def test_a_workspace_imagent_does_not_have_comes_back_with_the_ones_it_has(fake_cli):
    with pytest.raises(ImagentError) as raised:
        inbox.add("Mian", PATHS, run=answering(fake_cli, inbox="workspace_not_found", workspaces="workspaces_list"))
    assert raised.value.code == "workspace_not_found"
    assert str(raised.value) == (
        'There is no workspace named "Mian". Did you mean "Main"?\nWorkspaces in this Imagent: Main, Second')


def test_the_wrong_name_is_still_the_error_when_the_workspaces_cannot_be_listed(fake_cli):
    with pytest.raises(ImagentError) as raised:
        inbox.add("Mian", PATHS, run=answering(fake_cli, inbox="workspace_not_found", workspaces="host_unavailable"))
    assert raised.value.code == "workspace_not_found"
    assert raised.value.hint == "imagent-cli workspaces list"


def test_another_error_does_not_ask_for_the_workspaces(fake_cli):
    with pytest.raises(ImagentError) as raised:
        inbox.add("Main", PATHS, run=answering(fake_cli, inbox="beta_off"))
    assert raised.value.code == "beta_off"


def test_counts_are_plural_past_one():
    result = {"added": [{}, {}], "already": [], "inWorkspace": [{}, {}, {}], "notFiles": [], "unsupported": []}
    assert inbox.describe("Main", result) == "2 images sent to the Inbox of Main; 3 images already in Main."


def test_an_empty_result_says_so():
    assert inbox.describe("Main", {"added": [], "already": [], "inWorkspace": []}) == "Nothing was sent."
