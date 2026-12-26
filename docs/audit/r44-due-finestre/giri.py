"""giri.py <modo> <processi> <giri per processo>: lancia banco.py in parallelo e conta gli esiti. IMC_TEST_DIST = la build da provare."""
import subprocess, sys, os, re, collections
D = os.path.dirname(os.path.abspath(__file__)); modo, n, k = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); c = collections.Counter()
pp = [subprocess.Popen([sys.executable, os.environ.get('BANCO', 'banco.py'), modo, str(k)], cwd=D, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True) for _ in range(n)]
for p in pp:
    for r in p.communicate(timeout=560)[0].split('\n'):
        if '|' in r: c[re.sub(r' [0-9.]+s', '', r)] += 1
print(modo, '|', '; '.join('%d× %s' % (v, q) for q, v in c.most_common()))
