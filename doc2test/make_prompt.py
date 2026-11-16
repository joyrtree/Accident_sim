#!/usr/bin/env python3
"""Print the extraction prompt followed by every source card, ready to paste into a chat LLM."""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from check_grounding import load_corpus  # noqa: E402

prompt = open(os.path.join(HERE, 'prompt.md'), encoding='utf-8').read().split('---', 1)[1]
print(prompt.strip())
print('\n근거 카드\n')
for name, text in load_corpus().items():
    print('<card id="%s">\n%s\n</card>\n' % (name, re.sub(r'\n{2,}', '\n', text).strip()))
