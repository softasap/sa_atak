sa_atak
=========

[![Build Status](https://github.com/softasap/sa_atak/workflows/CI/badge.svg?event=push)](https://github.com/softasap/sa_atak/actions?query=workflow%3ACI)

Installs a dockerized [TAK server](https://tak.gov/products/tak-server) using the
[Cloud-RF/tak-server](https://github.com/Cloud-RF/tak-server) docker wrapper
(5.7-r32 at the time of writing). The wrapper gives you a turnkey TAK server
with SSL which works with ATAK, iTAK and WinTAK: PostgreSQL + the TAK server
JVM container behind docker compose, with the root CA, server and admin
certificates generated and the admin user provisioned for you.

Important: the TAK server release zip is a consumer prerequisite
----------------------------------------------------------------

The official `takserver-docker-X.X-RELEASE-*.zip` is distributed by
[TAK Product Center](https://tak.gov/products/tak-server) behind a **free
account registration**. There is no public mirror of the release zip itself —
the Cloud-RF repository is only the docker build *wrapper* (its GitHub release
assets do not include the zip; images are built locally from the zip content).

Before running the role you must:

1. Register at tak.gov and download the current `takserver-docker-*.zip`
   (integrity of the release is verified by the wrapper's MD5/SHA1 checksums —
   see the wrapper README).
2. Have the zip placed into `tak_server_install_path` (default
   `/home/<user>/tak-server`) — the role locates it there via the
   `*-RELEASE-*.zip` glob. Cloning the Cloud-RF wrapper repo into the install
   path (the wrapper's `docker-compose.yml`, `docker/` build context and
   `CoreConfig.xml` live at its root) is the documented consumer flow the
   role builds upon; alternatively the commented-out clone task in
   `tasks/main.yml` can be re-enabled to have the role do it.
3. Have docker with the compose v2 plugin on the target, with the connecting
   user able to run `docker` without sudo (the wrapper's documented
   requirement — `usermod -aG docker <user>`).

Old releases are a security risk (known vulnerabilities) — track the current
tak.gov release. `tak_template_version` tracks the Cloud-RF wrapper release
(bumped 5.5-r58 → 5.7-r32 during the 2026-12 boilerplate migration).

Example of usage (all parameters are optional)
----------------------------------------------

Simple

```YAML
  roles:
    - {
        role: "sa_atak"
      }
```


Advanced (all params optional):


```YAML
  roles:
    - {
        role: "sa_atak",
        tak_server_install_path: "/home/vagrant/tak-server",
        admin_user: admin,
        admin_password: "changem3",
        pg_password: "changem3",
        cert_country: US,
        cert_state: California,
        cert_city: San Francisco,
        cert_orgunit: TAK,
        mem_kb: 4000000
      }
```



Role variables
--------------

| Variable | Purpose |
|----------|---------|
| `tak_template_repository` | Cloud-RF docker wrapper repository |
| `tak_template_version` | wrapper release to track (5.7-r32) |
| `tak_server_docker_release_local_path` | where the consumer keeps the downloaded tak.gov zip on the controller (documentation default; the role itself globs the zip in the install path) |
| `tak_server_install_path` | install path on the target (default `/home/<user>/tak-server`) |
| `tak_required_ports` | ports the role checks to be free: 5432, 8089, 8443, 8444, 8446, 9000, 9001 |
| `mem_kb` | JVM memory in kB patched into `tak/setenv.sh` (default 4000000) |
| `admin_user` / `admin_password` | TAK admin credentials created by the role |
| `pg_password` | PostgreSQL password patched into `CoreConfig.xml` |
| `cert_country` / `cert_state` / `cert_city` / `cert_orgunit` | certificate metadata |
| `tak_volume` | docker volume name for the database data |
| `release_glob` | release zip glob resolved inside the install path |
| `docker_compose_cmd` | compose command (default `docker compose`, v2 syntax) |

What the role does
------------------

1. Installs prerequisites: `git`, `net-tools`, `unzip`, `p7zip-full`,
   lazydocker (current release, into `/usr/local/bin`).
2. Detects the architecture (x86_64/arm64 — arm64 hosts use the wrapper's
   `docker-compose.arm.yml`).
3. Tears down any previous installation (compose down -v, volume removal,
   payload directory removal).
4. Verifies the required ports are free.
5. Locates the `*-RELEASE-*.zip` in the install path, extracts the `tak/`
   payload directory into the install path and layers the wrapper's
   `CoreConfig.xml` into it.
6. Patches the payload: PostgreSQL password, host IP and keystore name in
   `CoreConfig.xml`, JVM memory in `setenv.sh`, certificate country in
   `cert-metadata.sh`; writes the compose `.env` with certificate metadata.
7. `docker compose up -d --force-recreate` the stack.
8. Generates the root CA, the server certificate (named after the detected
   host IP) and the admin client certificate inside the `tak` container,
   fixes cert ownership.
9. Creates the admin user, attaches the admin certificate, upgrades the
   database schema.
10. Fetches `admin.p12` back to the controller and prints the credentials.

Using your TAK server
---------------------

Import the fetched `admin.p12` into your browser (default p12 password
`atakatak`) as a client certificate, then open `https://<host-ip>:8443`.
ATAK/iTAK/WinTAK clients consume the cert data packages from
`tak/certs/files` on the server. See the
[wrapper README](https://github.com/Cloud-RF/tak-server#readme) for the
full client onboarding flow (certificate import per browser, user
management, federation).

Testing
-------

- libvirt acceptance matrix (Debian family — the role is apt/dpkg-only):
  `make molecule-libvirt`
- docker scenario (CI parity): `make molecule-docker`

The payload zip is account-gated (see above), so molecule runs in two modes:

- **Stub harness (default)**: without a release zip, molecule synthesizes a
  stub `takserver-docker-*-RELEASE-stub.zip` plus the wrapper's compose and
  CoreConfig files, so every role task — extraction, patching, compose up,
  cert generation, admin user, schema upgrade, p12 fetch — executes
  end-to-end against working stubs. This proves the role's orchestration,
  not the TAK payload.
- **Full stack**: point the scenario at a real release zip (a controller
  path) and the whole TAK stack builds, starts and answers on 8443:

```bash
MOLECULE_TAK_RELEASE=~/Downloads/takserver-docker-5.7-RELEASE-x.zip \
  make molecule-libvirt
```

The role is imperative by design (compose `--force-recreate`, container-side
management commands), so the molecule scenarios deliberately exclude the
idempotence action.

Usage with ansible galaxy workflow
----------------------------------

If you installed the sa_atak role using the command
`ansible-galaxy install softasap.sa_atak`, add the role to your playbook:

    - hosts: servers
      roles:
        - role: softasap.sa_atak

Dependencies
------------

- docker with the compose v2 plugin on the target, connecting user in the
  `docker` group (see prerequisites).
- The tak.gov release zip placed in the install path (see above).

Copyright and license
---------------------

Code licensed under the [BSD 3 clause] (https://opensource.org/licenses/BSD-3-Clause) or the [MIT License] (http://opensource.org/licenses/MIT).

Subscribe for roles updates at [FB] (https://www.facebook.com/SoftAsap/)

Join Gitter channel at [Gitter] (https://gitter.im/softasap/)
