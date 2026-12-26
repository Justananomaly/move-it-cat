#!/usr/bin/env python3
"""Builds the mock device's starting state for the browser test: the module's own snapshot (test_rsnap) + its parameter definitions."""
import json, sys, re
mod, snapfile, out = sys.argv[1:4]
snap = json.load(open(snapfile)); snap.pop('_v', None)
s = open('%s/ui_params.js' % mod).read()
P = json.JSONDecoder().raw_decode(s[s.index('var P_DEFS=') + len('var P_DEFS='):])[0]
json.dump({'snap': snap, 'labels': {p['k']: p['o'] for p in P if p.get('e')}, 'defs': {p['k']: p for p in P}}, open(out, 'w'))
