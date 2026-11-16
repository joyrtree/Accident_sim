"""The grounding check must accept a faithful quote and reject invented ones."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'doc2test'))
from check_grounding import check_item, load_corpus  # noqa: E402

CARDS = load_corpus()
GOOD = {'param': 'radar_res', 'value': 0.75, 'unit': 'm', 'source': 'ld2410_manual', 'quote': '레이더의 거리 분해능은 0.75 m다.'}


def test_faithful_quote_passes():
    assert check_item(GOOD, CARDS)[0] == 'grounded'


def test_invented_quote_is_rejected():
    assert check_item(dict(GOOD, quote='레이더의 거리 분해능은 0.2 m다.', value=0.2), CARDS)[0] == 'rejected'


def test_real_quote_with_wrong_number_is_rejected():
    assert check_item(dict(GOOD, value=0.5), CARDS)[0] == 'rejected'


def test_unknown_card_is_rejected():
    assert check_item(dict(GOOD, source='no_such_card'), CARDS)[0] == 'rejected'


def test_value_without_source_is_listed_as_assumption():
    assert check_item({'param': 'brake_delay', 'value': 0.1, 'unit': 's', 'source': 'none', 'quote': ''}, CARDS)[0] == 'assumed'
