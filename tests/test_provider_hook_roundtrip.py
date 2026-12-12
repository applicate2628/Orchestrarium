"""Actual temporary hook registration/removal, with no model execution."""
from pathlib import Path
import json
import os
import subprocess
import sys
import pytest

from tests.fixtures.runtime_capabilities import codex_hook_host_env

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize('client', ['codex', 'claude'])
def test_hook_enabled_install_and_uninstall_keep_foreign_settings(tmp_path, client):
    project = tmp_path / 'project'
    project.mkdir()
    # A project target does not make global policy lookups project-local.
    home = tmp_path / 'home'
    home.mkdir()
    environment = dict(
        os.environ,
        HOME=str(home),
        USERPROFILE=str(home),
        CODEX_HOME=str(home / '.codex'),
        CLAUDE_CONFIG_DIR=str(home / '.claude'),
    )
    if client == 'codex':
        environment = codex_hook_host_env(environment, ROOT)

    def run(*args):
        result = subprocess.run([sys.executable, str(ROOT / 'install.py'), '--clients', client,
            '--target', str(project), '--allow-unsafe-target', *args], cwd=ROOT,
            capture_output=True, text=True, encoding='utf-8', timeout=420, env=environment)
        assert result.returncode == 0, result.stdout + result.stderr
        return result
    run()
    provider = project / ('.' + client)
    config_path = provider / ('hooks.json' if client == 'codex' else 'settings.json')
    config = json.loads(config_path.read_text(encoding='utf-8'))
    assert config.get('hooks')
    config['orche_test_foreign_setting'] = {'preserve': True}
    config_path.write_text(json.dumps(config), encoding='utf-8')
    receipt = json.loads((provider / '.orche-install.v1.json').read_text(encoding='utf-8'))
    registration = config_path.relative_to(project).as_posix()
    assert receipt['configs'][registration]['handlers']
    run('--uninstall', '--apply')
    remaining = json.loads(config_path.read_text(encoding='utf-8'))
    assert remaining['orche_test_foreign_setting'] == {'preserve': True}
    assert not any(group.get('hooks') for groups in remaining.get('hooks', {}).values() for group in groups)
