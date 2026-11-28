# Personal deployment infrastructure

`main.py` pulls this repository, runs each Python script in `deployments/`
sequentially, then waits 30 seconds before repeating. When a pull updates the
repository, the runner exits and systemd restarts it with the updated code.

## Install the systemd service

Run these commands on a Linux server with systemd, Git, and `uv` installed.
The service runs `uv run main.py` using `/home/agent/.local/bin/uv`. If `uv` is
installed elsewhere, change `ExecStart` in the service file to its absolute path.
`uv` manages the project's Python version and environment for the `agent` user.
Install any additional tools your deployment scripts require separately.

First, push the runner and service file to the infrastructure repository. On the
server, create the `agent` user and group if they do not already exist, then clone
the repository into `/home/agent/infra`:

```sh
sudo useradd --user-group --create-home --home-dir /home/agent agent
sudo -H -u agent git clone https://github.com/mmilunicmobile/infra.git /home/agent/infra
```

For a private repository, configure Git credentials for the `agent` user before
cloning. For SSH, put its key and verified `known_hosts` entries under
`/home/agent/.ssh`. The service must be able to pull without interactive
prompts. Keep credentials outside Git, and grant the user only the permissions
needed by your deployment scripts.

Install and start the service:

```sh
sudo install -m 644 /home/agent/infra/deploy.service /etc/systemd/system/deploy.service
sudo systemctl daemon-reload
sudo systemctl enable --now deploy.service
```

`enable` starts the service automatically at boot. `Restart=always` restarts it
after both failures and successful self-update exits. The working directory is
`/home/agent/infra`, so Git commands and deployment discovery run in the correct place.
The checkout must remain writable by `agent` for self-updates, and its branch
must have a Git upstream configured (a normal clone sets this up).

If you use a different user, checkout location, or `uv` path, edit
`/etc/systemd/system/deploy.service` accordingly, then run `daemon-reload` and
restart the service.

## Logs and service management

```sh
sudo systemctl status deploy.service
sudo journalctl -u deploy.service -f
sudo systemctl restart deploy.service
sudo systemctl stop deploy.service
```

Stopping the service also stops its running deployment subprocesses. To prevent
startup on boot as well, run `sudo systemctl disable --now deploy.service`.

Changes to Python files are picked up through the runner's Git pull/restart
cycle. Changes to `deploy.service` require reinstalling the unit:

```sh
sudo install -m 644 /home/agent/infra/deploy.service /etc/systemd/system/deploy.service
sudo systemctl daemon-reload
sudo systemctl restart deploy.service
```

## Deployment scripts

Add scripts as `deployments/<app>.py`, commit them, and push. Every `*.py` file in
that directory is executed each cycle, so scripts should check whether work is
needed and handle their own state and failures. With no deployment scripts, the
runner only updates itself.

A failed infrastructure pull exits the runner; systemd retries after five
seconds. A deployment script's nonzero exit does not stop the other scripts.
Script output and errors appear in the journal. Commands have no timeout, so a
hung command blocks the runner until it finishes or the service is stopped.
