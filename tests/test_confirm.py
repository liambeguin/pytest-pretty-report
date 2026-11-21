'''pretty_input.confirm() asks a yes/no question.'''

from types import SimpleNamespace

import pytest

from pretty_report.userinput import UserInput


def make(*answers):
    '''A UserInput fed with canned answers; records the prompts it showed.'''
    prompts, queue = [], list(answers)

    def ask(message, secret):
        prompts.append(message)
        return queue.pop(0)

    return UserInput(SimpleNamespace(stash={}), ask), prompts


@pytest.mark.parametrize('answer', ['y', 'Y', 'yes', 'YES', ' yes '])
def test_yes_answers(answer):
    handle, _ = make(answer)
    assert handle.confirm('Proceed?') is True


@pytest.mark.parametrize('answer', ['n', 'N', 'no', 'No', ' no '])
def test_no_answers(answer):
    handle, _ = make(answer)
    assert handle.confirm('Proceed?') is False


@pytest.mark.parametrize(
    ('default', 'suffix', 'expected'),
    [(None, '[y/n]', None), (True, '[Y/n]', True), (False, '[y/N]', False)],
)
def test_suffix_shows_the_default(default, suffix, expected):
    handle, prompts = make('y' if expected is None else '')
    result = handle.confirm('Proceed?', default=default)
    assert prompts == [f'Proceed? {suffix} ']
    assert result is (True if expected is None else expected)


def test_empty_answer_without_default_asks_again():
    handle, prompts = make('', 'yes')
    assert handle.confirm('Proceed?') is True
    assert len(prompts) == 2
    assert 'yes or no' in prompts[1]


def test_invalid_answer_asks_again_until_valid():
    handle, prompts = make('maybe', 'what', 'n')
    assert handle.confirm('Proceed?', default=True) is False
    assert len(prompts) == 3


def test_message_trailing_space_is_not_doubled():
    handle, prompts = make('y')
    handle.confirm('Proceed?   ')
    assert prompts == ['Proceed? [y/n] ']


def test_every_prompt_is_not_secret():
    seen = []
    handle = UserInput(SimpleNamespace(stash={}), lambda m, s: seen.append(s) or 'y')
    handle.confirm('Proceed?')
    assert seen == [False]


def test_confirm_in_a_real_terminal(pytester, pty_session):
    pytester.makepyfile(
        '''
        def test_x(pretty_input):
            assert pretty_input.confirm('Proceed?', default=False) is False
            assert pretty_input.confirm('Really?') is True
        '''
    )
    lines, code = pty_session(
        ['--pretty'], [('Proceed?', '\n', 0.1), ('Really?', 'maybe\n', 0.1), ('yes or no', 'y\n', 0.1)]
    )
    assert code == 0, lines
    assert '[y/N]' in ' '.join(pty_session.snapshots[0])


def test_confirm_is_skipped_without_a_terminal(pytester):
    pytester.makepyfile('def test_x(pretty_input): pretty_input.confirm("Proceed?")')
    result = pytester.runpytest_subprocess('-rs')
    result.assert_outcomes(skipped=1)
    result.stdout.fnmatch_lines(['*no terminal*'])
