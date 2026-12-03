"""Benchmark repeated wet-lawn searches without changing the example files.

Run after the notebook has written grass.c, grass.py, run-fork.c,
run-tinyos1.c and tinyos.c/h. Compilation and process startup are outside
reported timings. Each search must enumerate exactly 23 wet cases.
"""
import argparse
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import tempfile

C_COMMON = r'''
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <sys/wait.h>
#include <unistd.h>
#include <errno.h>
static volatile int wet_count;
static double seconds(void) {
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts)) abort();
    return ts.tv_sec + ts.tv_nsec * 1e-9;
}
'''
C_MAIN = r'''
int main(int argc, char **argv) {
    int repetitions = atoi(argv[1]), batches = atoi(argv[2]);
    for (int i = 0; i < 20; ++i) run_once();
    for (int batch = 0; batch < batches; ++batch) {
        double start = seconds();
        for (int i = 0; i < repetitions; ++i) run_once();
        printf("%.9f\n", (seconds() - start) / repetitions);
    }
    return 0;
}
'''
FORK_DRIVER = r'''
static void run_once(void) {
    pid_t root = getpid();
    wet_count = 0;
    grass_model();
    int total = wet_count, status;
    pid_t child;
    for (;;) {
        child = wait(&status);
        if (child > 0) {
            if (!WIFEXITED(status) || WEXITSTATUS(status) > 23) _exit(250);
            total += WEXITSTATUS(status);
        } else if (errno == EINTR) continue;
        else if (errno == ECHILD) break;
        else _exit(250);
    }
    /* Children finish this search; only the original root repeats it. */
    if (getpid() != root) _exit(total);
    if (total != 23) abort();
}
'''
# The teaching TinyOS omits deallocation. Track its 63 allocated contexts
# so repetitions have bounded memory. This bookkeeping is included in timing.
C_ALLOC = r'''
static void *allocations[64];
static int allocated;
static void *tracked_malloc(size_t size) {
    if (allocated >= 64) abort();
    void *p = malloc(size);
    if (!p) abort();
    allocations[allocated++] = p;
    return p;
}
'''
TINY_DRIVER = r'''
static void run_once(void) {
    wet_count = 0;
    allocated = 0;
    tiny_init();
    tiny_spawn(grass_model, sizeof(grass_context_t));
    tiny_mainloop();
    tiny_fini();
    if (wet_count != 23) abort();
    for (int i = 0; i < allocated; ++i) free(allocations[i]);
}
'''
PY_DRIVER = '''
import sys
import timeit
import pyos7

def run_once():
    pyos7.benchmark_wet_count = 0
    sched = Scheduler()
    sched.new(grass_model())
    sched.mainloop()
    assert pyos7.benchmark_wet_count == 23, pyos7.benchmark_wet_count

repetitions, batches = map(int, sys.argv[1:])
for i in range(20):
    run_once()
for batch in range(batches):
    elapsed = timeit.default_timer()
    for i in range(repetitions):
        run_once()
    print((timeit.default_timer() - elapsed) / repetitions)
'''


def count_instead_of_print(source):
    source, count = re.subn(r'printf\("rain=.*?\);', '++wet_count;', source,
                            flags=re.DOTALL)
    if count != 1:
        raise ValueError('Expected exactly one wet-case printf in example')
    return source


def prepare(directory, source):
    directory = Path(directory)
    source = Path(source)
    fork = (source / 'run-fork.c').read_text().split('int main(void)', 1)[0]
    # Fail explicitly rather than treating a failed fork as the true branch.
    fork = fork.replace('return fork() ? true : false;',
                        'pid_t child = fork(); if (child < 0) _exit(250); return child != 0;')
    (directory / 'bench-fork.c').write_text(
        C_COMMON + count_instead_of_print((source / 'grass.c').read_text())
        + fork + FORK_DRIVER + C_MAIN)
    tiny = (source / 'run-tinyos1.c').read_text().split('int main(void)', 1)[0]
    (directory / 'bench-tiny.c').write_text(
        C_COMMON + C_ALLOC + '#define malloc tracked_malloc\n'
        + (source / 'tinyos.c').read_text() + '\n#undef malloc\n'
        + count_instead_of_print(tiny) + TINY_DRIVER + C_MAIN)
    shutil.copy2(source / 'tinyos.h', directory / 'tinyos.h')
    shutil.copy2(source / 'pyos7.py', directory / 'pyos7.py')
    python = (source / 'grass.py').read_text().split('sched = Scheduler()', 1)[0]
    python = 'import pyos7\n' + python
    python, count = re.subn(r'(?m)^        print\(.*$', '        pyos7.benchmark_wet_count += 1', python)
    if count != 1:
        raise ValueError('Expected exactly one wet-case print in example')
    (directory / 'bench-python.py').write_text(python + PY_DRIVER)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repetitions', type=int, default=1000)
    parser.add_argument('--batches', type=int, default=5)
    parser.add_argument('--runs', type=int, default=3)
    args = parser.parse_args()
    if min(args.repetitions, args.batches, args.runs) < 1:
        parser.error('repetitions, batches and runs must be positive')
    with tempfile.TemporaryDirectory(prefix='continuation-benchmark-') as temporary:
        work = Path(temporary)
        prepare(work, Path.cwd())
        for name in ('fork', 'tiny'):
            subprocess.run(['gcc', '-O0', '-o', 'bench-' + name,
                            'bench-' + name + '.c'], cwd=work, check=True)
        commands = {'OS fork': ['./bench-fork'],
                    'PyPy coroutine': ['pypy', 'bench-python.py'],
                    'C coroutine': ['./bench-tiny']}
        print('{} separate runs; 20 warm-up searches per process; {} batches of {} searches.'
              .format(args.runs, args.batches, args.repetitions), flush=True)
        print('23 wet cases checked per search. Times exclude executable/interpreter startup.',
              flush=True)
        medians = {name: [] for name in commands}
        for run in range(args.runs):
            print('Run {}'.format(run + 1), flush=True)
            # Rotate execution order to reduce systematic order effects.
            names = list(commands)
            names = names[run % 3:] + names[:run % 3]
            for name in names:
                result = subprocess.run(commands[name] + [str(args.repetitions), str(args.batches)],
                                        cwd=work, stdout=subprocess.PIPE, text=True, check=True)
                samples = [float(line) * 1e6 for line in result.stdout.splitlines()]
                if len(samples) != args.batches:
                    raise ValueError('Unexpected timing output: ' + result.stdout)
                medians[name].append(statistics.median(samples))
                print('{:16s}: median {:9.3f} us/search (batch means {:.3f}–{:.3f})'
                      .format(name, statistics.median(samples), min(samples), max(samples)),
                      flush=True)
        print('Across runs (median of run medians; range of run medians):')
        for name, values in medians.items():
            print('{:16s}: {:.3f} us/search ({:.3f}–{:.3f})'
                  .format(name, statistics.median(values), min(values), max(values)))
        for name in ('OS fork', 'PyPy coroutine'):
            ratios = [value / tiny for value, tiny in
                      zip(medians[name], medians['C coroutine'])]
            print('{} / C coroutine: median {:.0f}x ({:.0f}–{:.0f}x across runs)'
                  .format(name, statistics.median(ratios), min(ratios), max(ratios)))


if __name__ == '__main__':
    main()
