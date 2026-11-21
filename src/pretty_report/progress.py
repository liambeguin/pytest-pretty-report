'''Handle handed to tests through the ``pretty_progress`` fixture.'''

from __future__ import annotations

from rich.text import Text


class Progress:
    '''Edit the live line shown while the current test runs.

    ``message`` is free text, or a ``rich.text.Text`` to control the styling; ``completed`` / ``total`` draw a progress bar.
    '''

    def __init__(self, line):
        self._line = line

    @property
    def message(self) -> str | Text | None:
        return self._line.message

    @property
    def completed(self) -> float:
        return self._line.completed

    @property
    def total(self) -> float | None:
        return self._line.total

    @property
    def notes(self) -> list[str | Text]:
        '''The lines added with ``note()`` so far (a copy).'''
        return list(self._line.notes)

    def note(self, message: str | Text) -> None:
        '''Add a line under the test name that stays on the console.

        Unlike ``message``, which is replaced by the next update and vanishes
        with the live line, notes are printed under the final result line.
        '''
        self._line.notes.append(message)

    def update(self, *, message: str | Text | None = None, completed=None, total=None) -> None:
        '''Set any of the fields; the ones left out are kept.'''
        if message is not None:
            self._line.message = message
        if completed is not None:
            self._line.completed = completed
        if total is not None:
            self._line.total = total

    def advance(self, step: float = 1, *, message: str | Text | None = None) -> None:
        '''Move the bar forward by ``step`` and optionally set a message.'''
        self.update(completed=self._line.completed + step, message=message)


class NullProgress(Progress):
    '''Same API, used when the pretty reporter is not active.'''

    def __init__(self):
        class _Line:
            message = None
            completed = 0
            total = None

            def __init__(self):
                self.notes = []

        super().__init__(_Line())
