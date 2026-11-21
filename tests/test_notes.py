'''pretty_progress.note() leaves a line under the test name once the test is done.'''

import pytest

from rich.console import Console
from rich.text import Text

from pretty_report.progress import NullProgress, Progress
from pretty_report.reporter import _RunningLine, format_note

RED = '\x1b[31m'


def ansi(renderable):
    console = Console(
        width=80, force_terminal=True, color_system='standard', file=open('/dev/null', 'w'), record=True
    )
    console.print(renderable, end='')
    return console.export_text(styles=True)


# -- handle -----------------------------------------------------------------
def test_note_is_recorded_in_order():
    line = _RunningLine('t.py::test_x', False, None)
    progress = Progress(line)
    progress.note('first')
    progress.note('second')
    assert progress.notes == ['first', 'second']


def test_notes_property_is_a_copy():
    progress = Progress(_RunningLine('t.py::test_x', False, None))
    progress.notes.append('nope')
    assert progress.notes == []


def test_null_progress_accepts_notes():
    progress = NullProgress()
    progress.note('x')
    progress.note(Text('y'))
    assert len(progress.notes) == 2


# -- live line --------------------------------------------------------------
def test_running_line_shows_notes_under_the_name():
    line = _RunningLine('t.py::test_x', False, None)
    Progress(line).note('flashed 3 boards')
    rows = ansi(line).splitlines()
    assert 't.py::test_x' in rows[0]
    assert rows[1].strip() == 'flashed 3 boards'
    assert rows[1].index('flashed') == 2  # past the spinner, like the timing row


def test_running_line_shows_notes_before_the_progress_bar():
    line = _RunningLine('t.py::test_x', False, None)
    progress = Progress(line)
    progress.update(message='working')
    progress.note('kept')
    rows = [r.strip() for r in ansi(line).splitlines()]
    assert rows.index('kept') < rows.index('working')


def test_running_line_note_text_keeps_style():
    line = _RunningLine('t.py::test_x', False, None)
    Progress(line).note(Text('bad board', style='red'))
    assert RED in ansi(line)


def test_running_line_note_string_is_literal():
    line = _RunningLine('t.py::test_x', False, None)
    Progress(line).note('[red]x[/red]')
    out = ansi(line)
    assert '[red]x[/red]' in out
    assert RED not in out


# -- what stays on the console ---------------------------------------------
def test_format_note_indents_strings_without_markup():
    assert format_note('hello').plain == '  hello'
    assert format_note('[red]x[/red]').plain == '  [red]x[/red]'


def test_format_note_keeps_text_styles():
    assert RED in ansi(format_note(Text('hello', style='red')))
    assert format_note(Text('hello')).plain == '  hello'


@pytest.fixture(params=['--pretty'])
def run(pytester, request):
    def _run(source, *args):
        pytester.makepyfile(source)
        return pytester.runpytest_subprocess(request.param, *args)

    return _run


def test_notes_stay_under_the_result_line(run):
    result = run(
        '''
        def test_x(pretty_progress):
            pretty_progress.note('first')
            pretty_progress.note('second')
        '''
    )
    result.assert_outcomes(passed=1)
    result.stdout.fnmatch_lines(['*::test_x PASSED*', '  first', '  second'])


def test_notes_are_printed_for_failures(run):
    result = run(
        '''
        def test_x(pretty_progress):
            pretty_progress.note('about to fail')
            assert 0
        '''
    )
    result.stdout.fnmatch_lines(['*::test_x FAILED*', '  about to fail'])


def test_notes_do_not_leak_into_the_next_test(run):
    result = run(
        '''
        def test_a(pretty_progress):
            pretty_progress.note('only a')

        def test_b(pretty_progress):
            pass
        '''
    )
    out = result.stdout.str()
    assert out.count('only a') == 1
    result.stdout.fnmatch_lines(['*::test_a PASSED*', '  only a', '*::test_b PASSED*'])


def test_notes_from_a_fixture_and_the_body_are_kept_in_order(run):
    result = run(
        '''
        import pytest

        @pytest.fixture
        def board(pretty_progress):
            pretty_progress.note('setup done')

        def test_x(board, pretty_progress):
            pretty_progress.note('body done')
        '''
    )
    result.stdout.fnmatch_lines(['*::test_x PASSED*', '  setup done', '  body done'])


def test_text_note_is_kept_with_its_text(run):
    result = run(
        '''
        from rich.text import Text

        def test_x(pretty_progress):
            pretty_progress.note(Text('styled note', style='red'))
        '''
    )
    result.stdout.fnmatch_lines(['*::test_x PASSED*', '  styled note'])


def test_tests_without_notes_print_nothing_extra(run):
    result = run('def test_x(): pass')
    lines = result.stdout.str().splitlines()
    index = next(i for i, line in enumerate(lines) if '::test_x PASSED' in line)
    assert not lines[index + 1].startswith('  ')


def test_note_is_a_no_op_without_the_pretty_reporter(pytester):
    pytester.makepyfile(
        '''
        def test_x(pretty_progress):
            pretty_progress.note('ignored')
        '''
    )
    pytester.runpytest_subprocess('--no-pretty').assert_outcomes(passed=1)


def test_notes_remain_once_on_a_real_terminal(pytester, pty_screen):
    pytester.makepyfile(
        '''
        import time

        def test_x(pretty_progress):
            pretty_progress.note('kept line')
            time.sleep(0.5)  # long enough for the live display to draw it
        '''
    )
    lines = pty_screen('--pretty')
    assert sum('kept line' in line for line in lines) == 1
    row = next(i for i, line in enumerate(lines) if '::test_x PASSED' in line)
    assert lines[row + 1] == '  kept line'
