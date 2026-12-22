"""Fail closed unless the EC2 source matches a successful main push on GitHub."""
import hashlib
import json
import re
from pathlib import Path
import sys
from urllib.request import Request, urlopen

REPO = 'Doc-Mic/GTD-DevOps-Capstone'
WORKFLOW = 'integration-e2e.yml'
ROOT = Path(__file__).resolve().parents[2]
DIRECTORIES = ('ansible', 'backend-php', 'frontend', 'ml-service', 'deploy', 'tests')
FILES = ('compose.yaml', 'compose.ec2.yaml')


def github(route):
    request = Request(f'https://api.github.com/repos/{REPO}/{route}',
                      headers={'Cache-Control': 'no-cache', 'Accept': 'application/vnd.github+json',
                               'User-Agent': 'GTD-EC2-release-check'})
    with urlopen(request, timeout=20) as response:
        return json.load(response)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def require_run(runs, sha):
    require(runs, 'No integration run for the current main revision')
    run = max(runs, key=lambda row: row['id'])
    require(run['head_sha'] == sha and run['head_branch'] == 'main'
            and run['event'] == 'push' and run['head_repository']['full_name'] == REPO
            and run['path'] == '.github/workflows/' + WORKFLOW,
            'Untrusted integration run')
    require(run['status'] == 'completed' and run['conclusion'] == 'success',
            'Latest integration run is pending, cancelled or unsuccessful')
    return run['id']


def verify_files(root, tree):
    require(not tree['truncated'], 'Incomplete GitHub tree')
    expected = {e['path']: e['sha'] for e in tree['tree']
                if e['type'] == 'blob' and (e['path'] in FILES
                or e['path'].split('/')[0] in DIRECTORIES)}
    actual = set(FILES)
    for name in DIRECTORIES:
        folder = root / name
        require(folder.is_dir() and not folder.is_symlink(), 'Missing or linked ' + name)
        for path in folder.rglob('*'):
            require(not path.is_symlink(), 'Symlink in release')
            if not path.is_dir():
                actual.add(path.relative_to(root).as_posix())
    require(expected and actual == set(expected), 'Missing or unexpected release files')
    for name, oid in expected.items():
        path = root / name
        require(path.is_file() and not path.is_symlink(), 'Invalid file ' + name)
        data = path.read_bytes()
        # Compare the Git blob object ID, including Git's length header.
        blob = b'blob ' + str(len(data)).encode() + b'\0' + data
        require(hashlib.sha1(blob).hexdigest() == oid, 'Release differs from GitHub: ' + name)
    return len(actual)


def verify(revision):
    require(re.fullmatch('[0-9a-f]{40}', revision), 'Supply the full commit ID from git archive')
    ref = github('commits/main')
    sha = ref['sha']
    require(sha == revision, 'Archive revision differs from the current main commit')
    runs = github(f'actions/workflows/{WORKFLOW}/runs?branch=main&event=push&head_sha={sha}&per_page=10')
    run_id = require_run(runs['workflow_runs'], sha)
    jobs = github(f'actions/runs/{run_id}/jobs?filter=latest&per_page=100')['jobs']
    passed = {job['name'] for job in jobs if job['conclusion'] == 'success'}
    require({'integration', 'deployment-gate'} <= passed, 'Missing passing integration or gate job')
    tree = github('git/trees/' + ref['commit']['tree']['sha'] + '?recursive=1')
    count = verify_files(ROOT, tree)
    require(github('commits/main')['sha'] == sha, 'main changed during verification')
    print(f'PASS: {sha} / Actions run {run_id} / {count} deployment files verified')


if __name__ == '__main__':
    try:
        require(len(sys.argv) == 2, 'Expected the commit ID from git archive')
        verify(sys.argv[1])
    except Exception as exc:
        sys.exit(f'DEPLOYMENT BLOCKED: {exc}')
