# Security

## APT Package Management

```bash
sudo apt install apt-show-versions debsums
```

## SSH

Designate the user to login with and place it in the AllowUsers field.

```ini
PermitRootLogin NO
AllowUsers {user}
MaxAuthTries 3
MaxSessions 3
TCPKeepAlive NO
X11Forwarding NO
UseDNS NO
```

## PostgreSQL

```bash
sudo chmod 600 /etc/postgresql/17/main/pg_ctl.conf
sudo chmod 600 /etc/postgresql/17/main/start.conf
sudo chmod 600 /etc/postgresql/17/main/postgresql.conf
```

## Fail2Ban

- Protect the server from anonymous login attempts.

Install the Fail2Ban package.

```bash
sudo apt install fail2ban
```

Create local fail2ban jail configuration at `/etc/fail2ban/jail.local`. Note: emails are not sent using this configuration.

```bash
[DEFAULT]
ignoreip = 127.0.0.1/8
bantime = 1h
findtime = 10m
maxretry = 5
backend = auto
banaction = ufw
destemail = root@localhost
sender = fail2ban@yourserver
action = %(action_)s
```

Create local SSH jail configuration at `/etc/fail2ban/jail.d/ssh.local`

```bash
[sshd]
enabled = true
port = ssh
logpath = /var/log/auth.log
maxretry = 4
action = %(action_)s
```
  
Make sure UFW firewall has SSH enabled.

```bash
sudo ufw allow ssh
```

Restart the fail2ban service.
  
```bash
sudo systemctl restart fail2ban
```

Confirm the fail2ban service is running.

```bash
sudo systemctl status fail2ban
```

Check the fail2ban logs for banned IPs.

```bash
sudo fail -F /var/log/fail2ban.log
```
