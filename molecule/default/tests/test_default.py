import os

import testinfra.utils.ansible_runner

testinfra_hosts = testinfra.utils.ansible_runner.AnsibleRunner(
    os.environ['MOLECULE_INVENTORY_FILE']
).get_hosts('all')


def test_hosts_file(host):
    f = host.file('/etc/hosts')

    assert f.exists
    assert f.user == 'root'
    assert f.group == 'root'


DIRT_ENV = '/home/dirt/app/.env'


def test_env_is_readable_only_by_dirt(host):
    f = host.file(DIRT_ENV)

    assert f.user == 'dirt'
    assert f.group == 'dirt'
    assert f.mode == 0o600


def test_earlier_version_env_is_readable_only_by_dirt(host):
    env = host.file('/home/dirt/app-versioned/0.0.1/.env')
    assert env.exists
    assert env.mode == 0o600
    assert env.user == 'dirt'


def test_env_holds_dirt_settings(host):
    env = host.file(DIRT_ENV).content_string.splitlines()

    assert 'export SERVER_PORT=3100' in env
    assert ('export POSTGRES_CONNECTION='
            'postgres://onadata:p%40ss%2Fw%3Ard@192.168.100.229:5432/onadata'
            ) in env
    assert ('export CORS_ORIGINS=http://localhost:3000,https://ona.io,'
            'https://preview.ona.io,https://stage.ona.io') in env
    assert 'export POSTGRES_STATEMENT_TIMEOUT=0' in env
    assert 'export TRUST_PROXY=loopback' in env
    assert 'export RATE_MAX=600' in env
    assert not any(line.startswith('export SSL_ROOT_CERT') for line in env)


def test_dirt_answers_on_its_port(host):
    response = host.check_output(
        'curl -fsS -D - --retry 15 --retry-connrefused --retry-delay 2 '
        '-H "Origin: https://ona.io" http://127.0.0.1:3100/health-check'
    )

    assert response.endswith('healthy')
    assert 'access-control-allow-origin: https://ona.io' in response.lower()


DIRT_VERSION = '0.6.4'
NODE_BIN = '/home/dirt/.nvm/versions/node/v22.23.5/bin'
DIRT_GIT_URL = 'https://github.com/onaio/dirt-simple-postgis-http-api.git'


def test_pm2_service_is_running(host):
    service = host.service('pm2-dirt')

    assert service.is_enabled
    assert service.is_running


def test_dirt_runs_under_pm2(host):
    processes = host.check_output(
        'sudo -u dirt env HOME=/home/dirt '
        f'PATH={NODE_BIN}:/usr/bin:/bin pm2 jlist'
    )

    assert '"name":"dirt"' in processes
    assert '"status":"online"' in processes


def test_deployed_checkout_is_the_default_version(host):
    app = host.file('/home/dirt/app')
    checkout = f'/home/dirt/app-versioned/{DIRT_VERSION}'

    assert app.is_symlink
    assert app.linked_to == checkout

    git = f'git -c safe.directory={checkout} -C {checkout}'
    deployed = host.check_output(f'{git} rev-parse HEAD')
    tagged = host.check_output(
        f'git ls-remote {DIRT_GIT_URL} refs/tags/{DIRT_VERSION}'
    ).split()[0]

    assert deployed == tagged
