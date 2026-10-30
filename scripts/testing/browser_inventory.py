"""Match pinned Playwright discovery to completed cases without guessed counts."""


def cases(document, completed=False):
    found = []

    def walk(suites):
        for suite in suites:
            walk(suite.get('suites', []))
            for spec in suite.get('specs', []):
                for test in spec.get('tests', []):
                    key = (spec.get('file'), spec.get('id'), test.get('projectName'))
                    if any(not isinstance(v, str) or not v for v in key):
                        raise ValueError('invalid_browser_case_identity')
                    if test.get('expectedStatus') != 'passed':
                        raise ValueError('nonpassing_browser_expectation')
                    if completed:
                        results = test.get('results', [])
                        if (test.get('status') != 'expected' or len(results) != 1
                                or results[0].get('status') != 'passed'
                                or results[0].get('retry') != 0 or results[0].get('errors')):
                            raise ValueError('browser_case_not_passed_once')
                    found.append(key)

    if document.get('errors'):
        raise ValueError('browser_discovery_or_execution_errors')
    walk(document.get('suites', []))
    if not found or len(found) != len(set(found)):
        raise ValueError('empty_or_duplicate_browser_inventory')
    return sorted(found)


def verify(planned, observed):
    expected = cases(planned)
    if expected != cases(observed, completed=True):
        raise ValueError('browser_inventory_changed')
    return len(expected)
