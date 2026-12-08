"""Build the installable plugin zip: python3 build.py -> dist/calishelf-<version>.zip"""
import os, re, zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, 'plugin')
version = re.search(r'version = \((\d+), (\d+), (\d+)\)', open(os.path.join(SRC, '__init__.py')).read()).groups()
os.makedirs(os.path.join(ROOT, 'dist'), exist_ok=True)
out = os.path.join(ROOT, 'dist', 'calishelf-%s.zip' % '.'.join(version))
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as zf:
    for dirpath, dirnames, filenames in os.walk(SRC):
        dirnames[:] = [d for d in dirnames if d != '__pycache__']
        for name in sorted(filenames):
            if name.endswith('.pyc'):
                continue
            full = os.path.join(dirpath, name)
            zf.write(full, os.path.relpath(full, SRC))
print(out)
