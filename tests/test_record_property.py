'''The plugin plays well with record_property and the other junitxml fixtures.'''

import xml.etree.ElementTree as ET

import pytest


@pytest.fixture(params=['--pretty', '--no-pretty'])
def run(pytester, request):
    def _run(source, *args):
        pytester.makepyfile(source)
        result = pytester.runpytest_subprocess(request.param, '--junitxml=out.xml', *args)
        return result, ET.parse(pytester.path / 'out.xml').getroot()

    return _run


def properties(testcase):
    return {p.get('name'): p.get('value') for p in testcase.iter('property')}


def test_record_property_reaches_the_xml(run):
    result, root = run(
        '''
        import pretty_report

        @pretty_report.slow()
        def test_x(record_property):
            record_property('board', 'rpi4')
        '''
    )
    result.assert_outcomes(passed=1)
    assert properties(root.find('.//testcase')) == {'board': 'rpi4'}


def test_record_xml_attribute_and_testsuite_property(run):
    result, root = run(
        '''
        def test_x(record_xml_attribute, record_testsuite_property):
            record_xml_attribute('flavour', 'blue')
            record_testsuite_property('suite_key', 'suite_value')
        ''',
        '-o',
        'junit_family=xunit1',  # xunit2 drops custom testcase attributes
    )
    result.assert_outcomes(passed=1)
    assert root.find('.//testcase').get('flavour') == 'blue'
    assert properties(root.find('.//testsuite')) == {'suite_key': 'suite_value'}


def test_properties_survive_a_bounds_failure(run):
    result, root = run(
        '''
        import time
        from datetime import timedelta
        import pretty_report

        @pretty_report.slow(max_runtime=timedelta(milliseconds=50))
        def test_x(record_property):
            record_property('board', 'rpi4')
            time.sleep(0.3)
        '''
    )
    result.assert_outcomes(failed=1)
    case = root.find('.//testcase')
    assert properties(case) == {'board': 'rpi4'}
    assert 'exceeded the maximum' in case.find('failure').get('message')


def test_properties_work_with_the_fixtures_of_this_plugin(run):
    result, root = run(
        '''
        def test_x(record_property, pretty_progress, pretty_input):
            pretty_progress.update(message='working')
            record_property('seen', pretty_progress.message)
        '''
    )
    result.assert_outcomes(passed=1)
    assert properties(root.find('.//testcase')) == {'seen': 'working'}


def test_xml_path_is_reported_in_the_terminal_summary(run):
    result, _ = run('def test_x(): pass')
    result.stdout.fnmatch_lines(['*generated xml file*out.xml*'])


def test_record_property_fixtures_are_still_listed(pytester):
    result = pytester.runpytest_subprocess('--fixtures')
    result.stdout.fnmatch_lines(
        ['*record_property*', '*record_xml_attribute*', '*record_testsuite_property*']
    )
    result.stdout.fnmatch_lines(['*pretty_input*', '*pretty_progress*'])
