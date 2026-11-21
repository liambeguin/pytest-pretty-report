'''rich.text.Text objects are used as given; plain strings keep our styling.'''

from types import SimpleNamespace

import pytest

from rich.console import Console
from rich.text import Text

from pretty_report.progress import NullProgress, Progress
from pretty_report.reporter import _RunningLine, format_prompt
from pretty_report.userinput import UserInput, builtin_ask

RED = '\x1b[31m'
BOLD = '\x1b[1m'


def ansi(renderable):
    console = Console(width=80, force_terminal=True, color_system='standard', file=open('/dev/null', 'w'), record=True)
    console.print(renderable, end='')
    return console.export_text(styles=True)


# -- progress message -------------------------------------------------------
def test_progress_message_text_keeps_its_style():
    line = _RunningLine('t.py::test_x', False, None)
    Progress(line).update(message=Text('uploading', style='red'))
    out = ansi(line)
    assert RED in out
    assert 'uploading' in out


def test_progress_message_string_is_still_literal():
    line = _RunningLine('t.py::test_x', False, None)
    Progress(line).update(message='[red]not markup[/red]')
    out = ansi(line)
    assert '[red]not markup[/red]' in out
    assert RED not in out


def test_progress_advance_accepts_text():
    line = _RunningLine('t.py::test_x', False, None)
    progress = Progress(line)
    progress.update(total=2)
    progress.advance(message=Text('half', style='red'))
    assert RED in ansi(line)


def test_null_progress_accepts_text():
    progress = NullProgress()
    progress.update(message=Text('x'))
    assert isinstance(progress.message, Text)


def test_progress_message_text_is_not_mutated():
    line = _RunningLine('t.py::test_x', False, None)
    message = Text('uploading', style='red')
    Progress(line).update(message=message)
    ansi(line)
    assert message.plain == 'uploading'
    assert message.style == 'red'


# -- prompt formatting ------------------------------------------------------
def test_string_prompt_is_bold_and_indented():
    prompt = format_prompt('Ready? ')
    assert prompt.plain == '  Ready? '
    assert BOLD in ansi(prompt)


def test_string_prompt_is_literal():
    assert format_prompt('[red]x[/red]').plain == '  [red]x[/red]'


def test_text_prompt_is_indented_but_not_bold():
    out = ansi(format_prompt(Text('Ready? ', style='red')))
    assert RED in out
    assert BOLD not in out
    assert format_prompt(Text('Ready? ')).plain == '  Ready? '


def test_text_prompt_keeps_inner_spans():
    message = Text.assemble('Is the ', ('LED', 'red'), ' on? ')
    out = ansi(format_prompt(message))
    assert RED in out
    assert BOLD not in out


# -- user input handle ------------------------------------------------------
def make(*answers):
    prompts, queue = [], list(answers)

    def ask(message, secret):
        prompts.append(message)
        return queue.pop(0)

    return UserInput(SimpleNamespace(stash={}), ask), prompts


def test_text_message_is_passed_through_with_its_style():
    handle, prompts = make('x')
    handle(Text('Name? ', style='red'))
    (prompt,) = prompts
    assert isinstance(prompt, Text)
    assert RED in ansi(prompt)


def test_text_message_gets_a_plain_default_suffix():
    handle, prompts = make('')
    assert handle(Text('Name?', style='red'), default='rpi4') == 'rpi4'
    (prompt,) = prompts
    assert prompt.plain == 'Name? [rpi4] '


def test_text_message_is_not_mutated_by_the_default_suffix():
    handle, _ = make('')
    message = Text('Name?   ')
    handle(message, default='rpi4')
    assert message.plain == 'Name?   '


def test_confirm_accepts_text_and_adds_the_hint():
    handle, prompts = make('maybe', 'y')
    assert handle.confirm(Text('Proceed?', style='red'), default=False) is True
    assert [p.plain for p in prompts] == [
        'Proceed? [y/N] ',
        'Please answer yes or no. Proceed? [y/N] ',
    ]
    assert all(RED in ansi(p) for p in prompts)


def test_string_messages_are_still_plain_strings():
    handle, prompts = make('')
    handle('Name?', default='rpi4')
    assert prompts == ['Name? [rpi4] ']


# -- input() fallback -------------------------------------------------------
def test_builtin_ask_gets_the_plain_text(monkeypatch):
    seen = []
    monkeypatch.setattr('builtins.input', lambda prompt='': seen.append(prompt) or 'ok')
    assert builtin_ask(Text('Name? ', style='red'), False) == 'ok'
    assert seen == ['Name? ']


# -- end to end -------------------------------------------------------------
def test_text_prompt_in_a_real_terminal(pytester, pty_session):
    pytester.makepyfile(
        '''
        from rich.text import Text

        def test_x(pretty_input, pretty_progress):
            pretty_progress.update(message=Text('working', style='red'))
            assert pretty_input(Text('Styled? ', style='red')) == 'a'
            assert pretty_input('[red]Literal?[/red] ') == 'b'
        '''
    )
    lines, code = pty_session(['--pretty'], [('Styled?', 'a\n', 0.1), ('Literal?', 'b\n', 0.1)])
    assert code == 0, lines
    first, second = pty_session.snapshots
    assert '  Styled?' in first
    assert '  [red]Literal?[/red]' in second
