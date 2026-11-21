'''Handle handed to tests through the ``pretty_input`` fixture.'''

from __future__ import annotations

import contextlib
import getpass
import signal
import time

import pytest

from _pytest.stash import StashKey
from rich.text import Text

YES = frozenset({'y', 'yes'})
NO = frozenset({'n', 'no'})
NO_TERMINAL = 'no terminal available for user input'

#: Seconds the current test spent waiting for the user.
WAITED = StashKey[float]()
#: Whether the max_runtime timer of the current test is armed.
TIMER_ARMED = StashKey[bool]()


@contextlib.contextmanager
def clock_paused(item):
    '''Do not count the time spent in the block towards ``max_runtime``.'''
    started = time.perf_counter()
    remaining = 0.0
    if item.stash.get(TIMER_ARMED, False):
        remaining = signal.setitimer(signal.ITIMER_REAL, 0)[0]
    try:
        yield
    finally:
        item.stash[WAITED] = item.stash.get(WAITED, 0.0) + time.perf_counter() - started
        if remaining:
            signal.setitimer(signal.ITIMER_REAL, remaining)


def join_prompt(message: str | Text, suffix: str, prefix: str = '') -> str | Text:
    '''``prefix + message (trailing space dropped) + suffix``, keeping the type.

    A ``Text`` is copied, never modified, and keeps its styles; the prefix and
    suffix we add are unstyled.
    '''
    if isinstance(message, Text):
        body = message.copy()
        body.rstrip()
        return Text.assemble(prefix, body, suffix)
    return f'{prefix}{message.rstrip()}{suffix}'


def with_default(message: str | Text, default: str | None) -> str | Text:
    if default is None:
        return message
    return join_prompt(message, f' [{default}] ')


class UserInput:
    '''Block the test until the user types an answer.

    ``pretty_input('Board name? ', default='rpi4')``. The answer is returned
    as a string; an empty answer gives ``default`` (or ``''``). With
    ``secret=True`` nothing is echoed. The message may be a ``rich.text.Text``,
    which is shown as given (no bold added). The test is skipped when there is no
    terminal to ask on. Time spent waiting does not count towards
    ``min_runtime``/``max_runtime``. ``confirm()`` asks a yes/no question.
    '''

    def __init__(self, item, ask):
        self._item = item
        self._ask = ask

    def __call__(self, message: str | Text, *, default: str | None = None, secret: bool = False) -> str:
        with clock_paused(self._item):
            answer = self._ask(with_default(message, default), secret)
        if answer == '' and default is not None:
            return default
        return answer

    def confirm(self, message: str | Text, *, default: bool | None = None) -> bool:  # noqa: FBT001
        '''Ask a yes/no question and return the answer as a bool.

        Accepts ``y``/``yes``/``n``/``no`` in any case. An empty answer gives
        ``default``; without a default, or for anything else, the question is
        asked again.
        '''
        hint = {None: '[y/n]', True: '[Y/n]', False: '[y/N]'}[default]
        prompt = join_prompt(message, f' {hint} ')
        while True:
            with clock_paused(self._item):
                answer = self._ask(prompt, False).strip().lower()
            if answer in YES:
                return True
            if answer in NO:
                return False
            if answer == '' and default is not None:
                return default
            prompt = join_prompt(message, f' {hint} ', 'Please answer yes or no. ')


def builtin_ask(message: str | Text, secret: bool) -> str:  # noqa: FBT001
    '''Fallback used when the pretty reporter is off: plain ``input()``.'''
    if isinstance(message, Text):
        message = message.plain
    try:
        return getpass.getpass(message) if secret else input(message)
    except (OSError, EOFError):  # pytest raises OSError when stdin is captured
        pytest.skip(NO_TERMINAL)
