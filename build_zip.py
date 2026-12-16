"""Pack the data and the licence into revops_metrics.zip. Same input, same
bytes. The folder name inside matches the path that OpenCompass looks for."""
import hashlib
import zipfile

with zipfile.ZipFile('revops_metrics.zip', 'w', zipfile.ZIP_STORED) as z:
    for name in ('revops_metrics_v1.jsonl', 'LICENSE'):
        info = zipfile.ZipInfo(f'revops_metrics/{name}', (2026, 1, 1, 0, 0, 0))
        info.create_system, info.external_attr = 3, 0o644 << 16
        with open(name, 'rb') as f:
            z.writestr(info, f.read())
with open('revops_metrics.zip', 'rb') as f:
    print('md5', hashlib.md5(f.read()).hexdigest())
