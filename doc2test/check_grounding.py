#!/usr/bin/env python3
"""Check every value an LLM extracted against the source cards.

A value passes only if (1) its source card exists, (2) its quote appears in that card
character for character (whitespace ignored), and (3) the number is inside the quote.
Values with source "none" are listed as assumptions: they are the inputs nobody has evidence for.

  python3 doc2test/check_grounding.py            # report + results/doc2test_grounding.json
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')


def _norm(text):
    return re.sub(r'\s+', '', text)


def load_corpus(dirs=('corpus', 'notes')):
    cards = {}
    for d in dirs:
        for path in sorted(glob.glob(os.path.join(HERE, d, '*.md'))):
            name = os.path.splitext(os.path.basename(path))[0]
            if name.lower() == 'readme':
                continue
            cards[name] = open(path, encoding='utf-8').read()
    return cards


def check_item(item, cards):
    """Return (status, reason). status is 'grounded', 'assumed' or 'rejected'."""
    src, quote = item.get('source', 'none'), item.get('quote', '')
    if src == 'none':
        return 'assumed', '근거 카드 없음'
    if src not in cards:
        return 'rejected', '없는 카드: %s' % src
    if not quote or _norm(quote) not in _norm(cards[src]):
        return 'rejected', '인용문이 카드에 없음'
    if item.get('unit') != 'bool':
        nums = [float(n) for n in re.findall(r'\d+(?:\.\d+)?', quote)]
        if not any(abs(n - float(item['value'])) < 1e-9 for n in nums):
            return 'rejected', '인용문 안에 값이 없음'
    return 'grounded', ''


def check(extracted, cards):
    rows = []
    for item in extracted['items']:
        status, reason = check_item(item, cards)
        rows.append(dict(item, status=status, reason=reason))
    return rows


if __name__ == '__main__':
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'extracted.json')
    extracted = json.load(open(path, encoding='utf-8'))
    cards = load_corpus()
    rows = check(extracted, cards)
    count = {s: sum(r['status'] == s for r in rows) for s in ('grounded', 'assumed', 'rejected')}
    for r in rows:
        print('%-9s %-15s %-7s %-5s %s %s' % (r['status'], r['param'], r['value'], r['unit'], r['label'], r['reason']))
    print(count)
    out = {'extractor': extracted.get('extractor'), 'cards': sorted(cards), 'count': count,
           'assumed': [r['param'] for r in rows if r['status'] == 'assumed'],
           'rejected': [dict(param=r['param'], reason=r['reason']) for r in rows if r['status'] == 'rejected']}
    os.makedirs(os.path.join(ROOT, 'results'), exist_ok=True)
    json.dump(out, open(os.path.join(ROOT, 'results', 'doc2test_grounding.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    sys.exit(1 if count['rejected'] else 0)
