# SSH Tunnels During Development

These tunnels connect from a local development virtual machine to the development server. This allows the PostgreSQL database and Redis services to be hosted online instead of consuming resources locally.

## SSH Keys

Prepare SSH keys specifically for SSH tunnel use. The same key will be used for both for PostgreSQL and Redis tunnels.

```bash
ssh-keygen -t ed25519 -f ~/.ssh/tunnel -C "tunnel"
ssh-copy-id -i ~/.ssh/tunnel.pub ubuntu@remote-server-ip
```

## Setup Systemd for PostgreSQL Tunnel

Create systemd service file.

```bash
[Unit]
Description=Persistent SSH tunnel for remote PostgreSQL
After=network.target

[Service]
User=ubuntu
Group=ubuntu
ExecStartPre=/bin/sleep 10
ExecStart=/usr/bin/ssh -i /home/ubuntu/.ssh/tunnel -N -L 5432:localhost:5432 ubuntu@remote-server-ip -o ExitOnForwardFailure=yes -o ServerAliveInterval=60 -o ServerAliveCountMax=3
Restart=always
RestartSec=10
# Make sure your known_hosts file doesn’t cause interactive prompts
Environment=SSH_AUTH_SOCK=/run/ubuntu/%U/keyring/ssh

[Install]
WantedBy=default.target
```

Enable and start the service.

```bash
sudo systemctl daemon-reload
sudo systemctl enable postgres-tunnel.service
sudo systemctl start postgres-tunnel.service
```

Verify service is running.


```bash
sudo systemctl status postgres-tunnel
```

```bash
● postgres-tunnel.service - Persistent SSH tunnel for remote PostgreSQL
     Loaded: loaded (/etc/systemd/system/postgres-tunnel.service; enabled; vendor preset: enabled)
     Active: active (running) since Mon 2025-10-27 19:22:18 UTC; 12min ago
     Process: 5817 ExecStartPre=/bin/sleep 10 (code=exited, status=0/SUCCESS)
   Main PID: 5818 (ssh)
      Tasks: 1 (limit: 2220)
     Memory: 1.8M
        CPU: 71ms
     CGroup: /system.slice/postgres-tunnel.service
             └─5398 /usr/bin/ssh -i /home/ubuntu/.ssh/tunnel -N -L 5432:localhost:5432 ubuntu@remote-server-ip -o ExitOnForwardF>
```

Verify PostgreSQL port.

```bash
sudo ss -tuln | grep 5432
```

Output:

```bash
tcp   LISTEN 0      128              127.0.0.1:5432      0.0.0.0:*
tcp   LISTEN 0      128                  [::1]:5432         [::]:*
```

## Setup Systemd for Redis Tunnel

Create systemd service file.

### Redis

```bash
[Unit]
Description=Persistent SSH tunnel for remote Redis
After=network.target

[Service]
User=ubuntu
Group=ubuntu
ExecStartPre=/bin/sleep 10
ExecStart=/usr/bin/ssh -i /home/ubuntu/.ssh/tunnel -N -L 6379:localhost:6379 ubuntu@remote-server-ip -o ExitOnForwardFailure=yes -o ServerAliveInterval=60 -o ServerAliveCountMax=3
Restart=always
RestartSec=10
# Make sure your known_hosts file doesn’t cause interactive prompts
Environment=SSH_AUTH_SOCK=/run/ubuntu/%U/keyring/ssh

[Install]
WantedBy=default.target
```

Enable and start these services.

```bash
sudo systemctl daemon-reload
sudo systemctl enable redis-tunnel.service
sudo systemctl start redis-tunnel.service
```

Verify service is running.

```bash
sudo systemctl status redis-tunnel
```

```bash
● redis-tunnel.service - Persistent SSH tunnel for remote Redis
     Loaded: loaded (/etc/systemd/system/redis-tunnel.service; enabled; vendor preset: enabled)
     Active: active (running) since Mon 2025-10-27 19:22:18 UTC; 12min ago
	 Process: 5440 ExecStartPre=/bin/sleep 10 (code=exited, status=0/SUCCESS)
   Main PID: 5441 (ssh)
      Tasks: 1 (limit: 2220)
     Memory: 1.8M
        CPU: 71ms
     CGroup: /system.slice/redis-tunnel.service
             └─5398 /usr/bin/ssh -i /home/ubuntu/.ssh/tunnel -N -L 6379:localhost:6379 ubuntu@remote-server-ip -o ExitOnForwardF>
```

Verify Redis port.

```bash
sudo ss -tuln | grep 6379
```

Output:

```bash
tcp   LISTEN 0      128              127.0.0.1:6379      0.0.0.0:*
tcp   LISTEN 0      128                  [::1]:6379         [::]:*
```
