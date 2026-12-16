"""Synthetic ring with one function and one import per module."""
import platform
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter
import tracemalloc

from codewissen.source_index import analyze

print(platform.system(), platform.machine(), platform.python_version())
print('Modules | Median ms (5 runs) | Peak Python MiB (separate run)')
print('---|---|---')
for size in (100,500,1000):
    with TemporaryDirectory() as folder:
        for i in range(size):
            Path(folder,f'm{i}.py').write_text(f'import m{(i+1)%size}\ndef f(x):\n return x if x else 0\n')
        timings = []
        for _ in range(5):
            start = perf_counter()
            result = analyze(folder)
            timings.append((perf_counter()-start)*1000)
            assert len(result['cycles'][0]) == size
        tracemalloc.start()
        analyze(folder)
        print(f'{size} | {median(timings):.2f} | {tracemalloc.get_traced_memory()[1]/2**20:.2f}')
        tracemalloc.stop()
