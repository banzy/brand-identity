"""Build one variation of a brand (another style or direction) without touching the deliverables."""
import json, pathlib, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent


def merge(cfg, changes):
    """brand.json with a variation's changes. Colours change one by one, a font role or the graphic element as a
    whole; everything else is replaced."""
    out = dict(cfg)
    for key, value in changes.items():
        if key in ('colours', 'fonts'):
            out[key] = {**cfg.get(key, {}), **value}
        else:
            out[key] = value
    return out


def build(brand, cfg, label, scripts=('logo_package.py', 'build_templates.py')):
    """Write cfg beside brand.json (its paths are relative), run the scripts into work/<label>/, clean up."""
    out = brand.parent / 'work' / label
    tmp = brand.with_name(f'.{brand.stem}.{label.replace("/", "-")}.json')
    tmp.write_text(json.dumps({**cfg, 'out': str(out), 'checks': str(out / 'checks')}))
    try:
        for script in scripts:
            run = subprocess.run([sys.executable, HERE / script, tmp], capture_output=True, text=True)
            if run.returncode:
                raise SystemExit(f'ERROR: {script} failed for {label}: {(run.stderr or run.stdout)[-600:]}')
    finally:
        tmp.unlink(missing_ok=True)
    return out
