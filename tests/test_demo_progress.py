'''Demo of the ``pretty_progress`` fixture; run it in a terminal to watch.'''

import time


def test_demo_progress_bar(pretty_progress):
    pretty_progress.update(total=10)
    for i in range(1, 11):
        pretty_progress.advance(message=f'processing item {i}')
        time.sleep(0.4)


def test_demo_status_message(pretty_progress):
    for step in ('connecting', 'authenticating', 'downloading', 'verifying'):
        pretty_progress.update(message=step)
        time.sleep(0.8)


def test_demo_kept_notes(pretty_progress):
    '''Each note stays under the test name after the test is done.'''
    pretty_progress.update(total=3)
    for board in ('rpi3', 'rpi4', 'rpi5'):
        pretty_progress.update(message=f'flashing {board}')
        time.sleep(1)
        pretty_progress.advance()
        pretty_progress.note(f'flashed {board}')
