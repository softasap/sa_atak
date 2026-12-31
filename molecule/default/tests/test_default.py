import os

import testinfra.utils.ansible_runner

testinfra_hosts = testinfra.utils.ansible_runner.AnsibleRunner(
    os.environ['MOLECULE_INVENTORY_FILE']).get_hosts('all')


def test_hosts_file(host):
    f = host.file('/etc/hosts')

    assert f.exists
    assert f.user == 'root'
    assert f.group == 'root'


def test_docker_engine(host):
    docker = host.file('/usr/bin/docker')

    assert docker.exists
    assert docker.is_file


def test_lazydocker_installed(host):
    lazydocker = host.file('/usr/local/bin/lazydocker')

    assert lazydocker.exists
    assert lazydocker.mode == 0o755
