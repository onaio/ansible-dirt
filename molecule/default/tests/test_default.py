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
