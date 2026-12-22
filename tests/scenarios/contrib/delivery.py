"""Run gated acceptance checks outside the browser editor's cached configuration."""
from pathlib import Path
import subprocess
import sys

TESTS = Path(__file__).resolve().parents[2]

# These fixtures already exercise complete flows through the real request handlers.
CHECKS = {
    'join': ('test_contribution_status', 'Status.test_join_plain_post'),
    'code': ('test_fp1011', 'Account.test_human_code_lane_and_decision'),
    'peer-review': ('test_cj1718', 'Reports.test_no_partial_or_stale_approval',
                    'Reports.test_credit_variants_on_exact_version'),
    'reproduce': ('test_cj1718', 'Reports.test_different_to_author_error'),
    'withdraw': ('test_cj1718', 'Reports.test_same_cannot_run_and_withdraw'),
    'assisted-access': ('test_cj19', 'Assistant.test_only_confirmed_edit_enters_inbox_and_is_claimed',
                        'Assistant.test_no_authority_even_if_mixed_with_person_cookie'),
}
for name in ('data', 'mediated', 'resources'):
    CHECKS[name] = ('test_contrib_kinds', 'Kinds.test_' + name)
for name in ('report', 'claim-check', 'ask-fa', 'problem', 'idea', 'decision', 'project',
             'design', 'moderate', 'unclear', 'me-too', 'verified', 'owner'):
    CHECKS[name] = ('test_scenario_delivery', 'Delivery.test_' + name.replace('-', '_'))


def verify(name):
    run_checks(*CHECKS[name])
    if name == 'withdraw':
        run_checks('test_cjp1', 'Inbox.test_appeal_once_and_different_decider')


def run_checks(module, *cases):
    result = subprocess.run([sys.executable, '-B', TESTS / (module + '.py'), *cases],
                            cwd=TESTS.parent, capture_output=True, text=True)
    # unittest exits zero for skips and expected failures too.
    if result.returncode or not result.stderr.rstrip().endswith('\nOK'):
        raise AssertionError(f'Run python3 -B tests/{module}.py {" ".join(cases)}')
