#!/usr/bin/env python3
"""Split a compound path into separate paths without changing any geometry, so that letters or parts fused
into one element can be grouped (e.g. to build a short form from a logo's own initial).
Usage: split_path.py logo.svg                      list the subpaths of every path
       split_path.py logo.svg out.svg N "0-3;4,5"  split path element N into those groups of subpaths"""
import re, sys
import xml.etree.ElementTree as ET
from common import Logo, NS, die

ARGS = {'m': 2, 'l': 2, 'h': 1, 'v': 1, 'c': 6, 's': 4, 'q': 4, 't': 2, 'a': 7, 'z': 0}
NUM = r'[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?'


def subpaths(d):
    """Return [(start_x, start_y, d)] with every subpath starting from an absolute moveto."""
    out, body, cur, start, i = [], [], (0.0, 0.0), (0.0, 0.0), 0
    tokens = re.findall(rf'[A-Za-z]|{NUM}', d)
    cmd = None

    def flush():
        if body:
            out.append((first[0], first[1], ''.join(body)))

    first = (0.0, 0.0)
    while i < len(tokens):
        if tokens[i].isalpha():
            cmd = tokens[i]
            i += 1
        low = cmd.lower()
        if low == 'a':  # the two flags may be written without separators ("0 01-3"): split them apart
            for f in (i + 3, i + 4):
                if f < len(tokens) and len(tokens[f]) > 1 and tokens[f][0] in '01':
                    tokens[f:f + 1] = [tokens[f][0], tokens[f][1:]]
        values = [float(v) for v in tokens[i:i + ARGS[low]]]
        i += ARGS[low]
        rel = cmd.islower()
        if low == 'm':
            point = (values[0] + (cur[0] if rel else 0), values[1] + (cur[1] if rel else 0))
            flush()
            body.clear()
            body.append(f'M{point[0]:.4f},{point[1]:.4f}')
            cur = start = first = point
            cmd = 'l' if rel else 'L'  # further pairs are implicit linetos
            continue
        if not body:  # drawing after Z without a moveto continues from the subpath start
            body.append(f'M{cur[0]:.4f},{cur[1]:.4f}')
            first = cur
        body.append(cmd + ' '.join(f'{v:g}' for v in values))
        if low == 'z':
            cur = start
            flush()
            body.clear()
        elif low == 'h':
            cur = (values[0] + (cur[0] if rel else 0), cur[1])
        elif low == 'v':
            cur = (cur[0], values[0] + (cur[1] if rel else 0))
        else:
            cur = (values[-2] + (cur[0] if rel else 0), values[-1] + (cur[1] if rel else 0))
    flush()
    return out


def main():
    if len(sys.argv) not in (2, 5):
        die(__doc__)
    logo = Logo(sys.argv[1])
    if len(sys.argv) == 2:
        for n, (el, tag, fill, _) in enumerate(logo.leaves):
            if tag == 'path':
                print(f'element {n} ({fill}):', ', '.join(f'{k}@({x:.1f},{y:.1f})' for k, (x, y, _) in enumerate(subpaths(el.get('d')))))
        return
    target = logo.leaves[int(sys.argv[3])][0]
    parts = subpaths(target.get('d'))
    parents = {child: parent for parent in logo.root.iter() for child in parent}
    parent = parents[target]
    at = list(parent).index(target)
    parent.remove(target)
    used = []
    for offset, group in enumerate(sys.argv[4].split(';')):
        keys = []
        for item in group.split(','):
            a, _, b = item.partition('-')
            keys += range(int(a), int(b or a) + 1)
        used += keys
        node = ET.Element(f'{{{NS}}}path', dict(target.attrib))
        node.set('d', ''.join(parts[k][2] for k in keys))
        parent.insert(at + offset, node)
    if sorted(used) != list(range(len(parts))):
        die(f'groups must use each of the {len(parts)} subpaths exactly once (a hole belongs with its outline)')
    ET.ElementTree(logo.root).write(sys.argv[2])
    print('written', sys.argv[2], '- compare renders of both files before using it')


if __name__ == '__main__':
    main()
