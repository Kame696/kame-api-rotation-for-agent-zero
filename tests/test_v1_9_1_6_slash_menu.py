"""1.9.1.6 (the owner asked, 2026-12-23: does KAME get in the way of /clear or of another command?).

Agent Zero's menu of slash commands (``plugins/_commands/webui/commands-slash-store.js``, 2.16) shows every command whose name OR
DESCRIPTION holds what was typed, in alphabetical order, and Enter runs the first one. So a word in a description of KAME's can take
the Enter of a command of Agent Zero's: "/model" ran /kame-quota ("the quota picture per key and model") instead of /models.
"""
import os

import pytest

yaml = pytest.importorskip("yaml", reason="PyYAML comes with Agent Zero")

COMMANDS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "commands")
#: Agent Zero 2.16's own commands (``_commands``, ``_goal``, ``_chat_naming``), name and description, as its menu reads them.
HOST = [
    ('goal', 'Create, inspect, pause, resume, edit, or delete this chat goal.'),
    ('rename', 'Rename this chat manually or with the Utility Model.'),
    ('attach', 'Attach local image file(s) to the next message.'),
    ('browser', 'Choose Browser host/container mode and manage host-browser control.'),
    ('chat', 'Switch to a chat context by id.'),
    ('chats', 'List previous chats (default sorted by last updated). Use --project to filter by active project.'),
    ('clear', 'Clear the visible chat log.'),
    ('compact', 'Open the connector-backed compaction confirmation flow.'),
    ('computer-use', 'Turn local Computer Use on or off.'),
    ('copy', 'Copy the currently visible transcript text to the clipboard.'),
    ('models', 'Open Main/Utility model runtime editor.'),
    ('new', 'Create a brand-new empty chat context.'),
    ('nudge', 'Nudge the current agent run.'),
    ('pause', 'Pause the active agent run.'),
    ('permissions', 'Edit permissions for the current agent profile.'),
    ('plugins', 'Open the installed-only Agent Zero plugin toggle view.'),
    ('presets', 'Open preset picker with Main/Utility model details.'),
    ('profile', 'Manage, select, or quickly create an agent profile.'),
    ('project', 'Open the project menu, or switch directly with /project <name>.'),
    ('queue', 'Show, send, clear, or remove queued messages.'),
    ('quit', 'Disconnect and exit the CLI.'),
    ('resume', 'Resume a paused agent run.'),
    ('send', 'Send all queued messages now.'),
    ('status', "Show this chat's project, model, agent, and queue state."),
    ('stop', 'Stop the active agent run.'),
]


def ours():
    out = []
    for name in sorted(os.listdir(COMMANDS)):
        if name.endswith(".command.yaml"):
            with open(os.path.join(COMMANDS, name), encoding="utf-8") as fh:
                row = yaml.safe_load(fh)
            out.append((row["name"], row["description"]))
    return out


def first(menu, typed):
    return next((name for name, text in sorted(menu) if typed in f"{name} {text}".lower()), None)


@pytest.mark.parametrize("command", [name for name, _ in HOST])
def test_enter_runs_the_same_command_with_and_without_kame(command):
    for end in range(1, len(command) + 1):
        typed = command[:end]
        if typed in ("q", "qu"):
            continue            # the name kame-quota holds it; without KAME these two ran /profile, which nobody typing them wants
        assert first(HOST + ours(), typed) == first(HOST, typed), f"/{typed} and Enter"


def test_kame_takes_no_name_of_agent_zero():
    assert not {name for name, _ in ours()} & {name for name, _ in HOST}
    assert all(name.startswith("kame") for name, _ in ours())


@pytest.mark.parametrize("command", ["kame", "kame-keys", "kame-quota"])
def test_kames_own_commands_are_still_the_first_when_typed_whole(command):
    assert first(HOST + ours(), command) == command
