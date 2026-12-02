"""Verify exact candidate file inventory and SHA-256. No model calls or data access beyond candidate."""
from pathlib import Path
import hashlib
r=Path(__file__).resolve().parents[2]
manifest=r/'SHA256SUMS.txt'
entries={}
for line in manifest.read_text(encoding='utf8').splitlines():
    h,n=line.split('  ',1)
    if n in entries or Path(n).is_absolute() or '..' in Path(n).parts:raise SystemExit('Invalid manifest entry')
    entries[n]=h
actual={p.relative_to(r).as_posix() for p in r.rglob('*') if p.is_file() and p!=manifest}
if actual!=set(entries):raise SystemExit('Inventory mismatch: '+str(sorted(actual^set(entries))))
for n,h in entries.items():
    if hashlib.sha256((r/n).read_bytes()).hexdigest()!=h:raise SystemExit('Checksum mismatch: '+n)
print('PASS: exact candidate inventory and SHA-256',len(entries),'files')
