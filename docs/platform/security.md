# Security

Add these configurations for increased securitay.

## SSH

Designate the SSH user(s) and place them in the AllowUsers field. Tunneling is enabled in order to access Flower UI at localhost:5555.

```bash
AllowAgentForwarding no
AllowTcpForwarding no
X11Forwarding no
PermitRootLogin no
AllowUsers django
MaxAuthTries 5
MaxSessions 5
TCPKeepAlive no
X11Forwarding no
PermitTunnel yes
UseDNS no
```

## PostgreSQL

```bash
sudo chmod 600 /etc/postgresql/15/main/pg_ctl.conf
sudo chmod 600 /etc/postgresql/15/main/start.conf
sudo chmod 600 /etc/postgresql/15/main/postgresql.conf
```

## UFW Firewall

Install UFW Firewall.

```bash
sudo apt install ufw
```

Make sure UFW firewall is active and has SSH enabled. 

Always open the SSH port prior to enabling the firewall, otherwise you may be permanently locked out, unless server console access is available.

```bash
sudo systemctl enable ufw
sudo systemctl restart ufw
sudo systemctl status ufw

sudo ufw allow ssh

sudo ufw enable

Command may disrupt existing ssh connections. Proceed with operation (y|n)? y
Firewall is active and enabled on system startup
```

## Fail2Ban

Protect the server from repeated anonymous login attempts.

Install Rsyslog, in order for /var/log/auth.log to be available.

```bash
sudo apt install rsyslog
```

Install the Fail2Ban package.

```bash
sudo apt install fail2ban
```

Create local fail2ban jail configuration at `/etc/fail2ban/jail.local`. Note: emails are not sent using this configuration.

```bash
[DEFAULT]
ignoreip = 127.0.0.1/8
allowipv6 = true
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
sudo tail -F /var/log/fail2ban.log
```
