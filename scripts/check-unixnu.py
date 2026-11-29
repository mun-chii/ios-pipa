#!/usr/bin/env python3
"""Check a UniXNU checkout against this board before a long build.

  check-unixnu.py /path/to/UniXNU [--skip-patches]

Run after "unixnu defconfig pipa_defconfig -D <this repository>" and "unixnu fetch".
  1. the checkout is at the commit in unixnu.pin (later UniXNU renamed the sheng-* boot arguments, which an old
     board.toml then passes without any effect, and two board patches stop applying);
  2. the whole XNU patch series applies to the pinned XNU source (in a temporary clone);
  3. every archive builder named by board.toml exists. Missing ones are listed as build blockers.
Exit status: 0 all good, 1 pin or patch failure, 2 only missing builders.
"""
import argparse
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

DEVICE = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(['git', *map(str, args)], text=True).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('unixnu', type=Path)
    parser.add_argument('--skip-patches', action='store_true')
    args = parser.parse_args()
    root = args.unixnu.resolve()
    pin = (DEVICE / 'unixnu.pin').read_text().strip()
    head = git('-C', root, 'rev-parse', 'HEAD')
    if head != pin:
        print(f'FAIL pin: UniXNU is at {head}, unixnu.pin wants {pin}')
        return 1
    print(f'ok   pin {pin[:12]}')

    sys.path.insert(0, str(root / 'scripts'))
    from unixnu import cli, feeds, patches
    ctx = cli.Context(cli.parser().parse_args(['build', 'kernel', '-D', str(DEVICE)]))
    modules = feeds.resolve(ctx)
    if not args.skip_patches:
        source = modules[('refer', 'xnu')].path
        if source is None:
            print('FAIL XNU source missing: run "unixnu fetch"')
            return 1
        selected = patches.plan(ctx, modules)
        failed = []
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory) / 'xnu'
            git('clone', '-q', '--shared', '--no-checkout', source, work)
            git('-C', work, 'checkout', '-q', '--detach', git('-C', source, 'rev-parse', 'HEAD'))
            for path in selected:
                result = subprocess.run(['git', '-C', work, 'apply', path], capture_output=True, text=True)
                if result.returncode:
                    failed.append(path.name)
                    print(f'FAIL patch {path.name}\n{result.stderr.strip()}')
        print(f'{"FAIL" if failed else "ok  "} XNU patches: {len(selected) - len(failed)}/{len(selected)} apply')
        if failed:
            return 1

    board = tomllib.loads((DEVICE / 'board.toml').read_text())
    scripts = {entry.split()[0] for entry in board['kernel']['archives'] if not entry.startswith('component:')}
    missing = sorted(name for name in scripts
                     if not (DEVICE / 'scripts' / name).is_file() and not (root / 'scripts' / name).is_file())
    for name in missing:
        print(f'BLOCKER archive builder not found in the board or UniXNU: scripts/{name}')
    if missing:
        return 2
    print(f'ok   {len(scripts)} archive builders present')
    return 0


if __name__ == '__main__':
    sys.exit(main())
