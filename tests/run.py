"""Runs every test, each test class in its own process at the same time. Run: python tests/run.py"""
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent


def main():
    jobs = [f'{file.stem}.{name}' for file in sorted(HERE.glob('test_*.py'))
            for name in re.findall(r'^class (\w+)\(unittest\.TestCase\)', file.read_text(encoding='utf-8'), re.M)]
    running = [(job, subprocess.Popen([sys.executable, '-m', 'unittest', job], cwd=HERE, stdout=subprocess.PIPE,
                                      stderr=subprocess.STDOUT, text=True)) for job in jobs]
    failed, count = [], 0
    for job, process in running:
        text = process.communicate()[0]
        ran = re.search(r'Ran (\d+) test', text)
        count += int(ran[1]) if ran else 0
        if process.returncode or not ran or ran[1] == '0':
            failed.append(job)
            print(f'--- {job}\n{text}')
    print(f'{count} tests, {len(jobs)} groups, failed: {", ".join(failed) or "none"}')
    return bool(failed)


if __name__ == '__main__':
    sys.exit(main())
