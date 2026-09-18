# Nginx

Nginx is a high performance web server and reverse proxy.

## Installation

Nginx is installed as an APT package.

```bash
sudo apt install nginx
```

Nginx will be running, but we'll verify later.

## Configuration

This document assumes that `pollydub.com` is the deployed domain. Substitute this domain with yours.

1. Update DNS records
2. Configure Nginx
3. Create LetsEncrypt Certificates
4. Final Test

### Update DNS records

1. Add the domain to Cloudflare. Follow their setup instructions.

2. The domain's DNSSEC must be turned off at the domain registrar.

3. The domain you purchased at the domain registrar must point to unique Cloudflare nameservers. The nameservers that Cloudflare provides vary.

Example:

```
harlan.ns.cloudflare.com
ines.ns.cloudflare.com
```

4. Three DNS records are added: A, CNAME, and CAA.

The A record points to the droplet created.

The CNAME is 'www' and points to the A record.

The CAA record is for whitelisting 'letsencrypt.com'. Settings:

```
Hostname = @
Authority Granted For = letsencrypt.org
Tag = issue
Flags = 0
TTL = 3600 or Auto
```

After setting DNS records, check periodically whether they have been updated.

NOTE: TCP ports 80 and 443 must be allowed in Debian's UFW firewall.

```bash
dig pollydub.com
```

The response should look similar to this:

```bash
; <<>> DiG 9.10.6 <<>> pollydub.com
;; global options: +cmd
;; Got answer:
;; ->>HEADER<<- opcode: QUERY, status: NOERROR, id: 16991
;; flags: qr rd ra; QUERY: 1, ANSWER: 1, AUTHORITY: 0, ADDITIONAL: 1

;; OPT PSEUDOSECTION:
; EDNS: version: 0, flags:; udp: 1232
;; QUESTION SECTION:
;pollydub.com.            IN  A

;; ANSWER SECTION:
pollydub.com.     3600    IN  A   45.55.137.34

;; Query time: 123 msec
;; SERVER: 10.1.0.1#53(10.1.0.1)
;; WHEN: Wed May 07 15:14:30 ADT 2025
;; MSG SIZE  rcvd: 59
```

### Configure NGINX

1. Add a new website configuration at `/etc/nginx/nginx.conf`.

Copy the prepared file from `~/pollydub/deploy/pro/nginx/nginx.conf` to `/etc/nginx/nginx.conf`.

```bash
sudo cp ~/pollydub/deploy/pro/nginx/nginx.conf /etc/nginx/nginx.conf
```

Example:

```text
user www-data;
worker_processes auto;
pid /run/nginx.pid;
include /etc/nginx/modules-enabled/*.conf;

events {
        worker_connections 768;
        # multi_accept on;
}

http {

        ##
        # Basic Settings
        ##

        sendfile on;
        tcp_nopush on;
        types_hash_max_size 2048;
        server_tokens off;

        server_names_hash_bucket_size 64;
        # server_name_in_redirect off;

        include /etc/nginx/mime.types;
        default_type application/octet-stream;

        ##
        # SSL Settings
        ##

        ssl_protocols TLSv1.2 TLSv1.3; # Dropping SSLv3, ref: POODLE
        ssl_prefer_server_ciphers on;

        ##
        # Logging Settings
        ##

        access_log /var/log/nginx/access.log;
        error_log /var/log/nginx/error.log;

        ##
        # Gzip Settings
        ##

        gzip on;

        gzip_vary on;
        gzip_proxied any;
        gzip_comp_level 6;
        gzip_buffers 16 8k;
        gzip_http_version 1.1;
        gzip_types text/plain text/css application/json application/javascript text/xml application/xml application/xml+rss text/javascript;

        ##
        # Virtual Host Configs
        ##

        include /etc/nginx/conf.d/*.conf;
        include /etc/nginx/sites-enabled/*;
}
```

2. Copy default server config to pollydub.com, then create the new symlink to make pollydub.com the default.

```bash
sudo cp ~/pollydub/deploy/pro/nginx/pollydub.com /etc/nginx/sites-available/pollydub.com
sudo rm /etc/nginx/sites-enabled/default
sudo ln -s /etc/nginx/sites-available/pollydub.com /etc/nginx/sites-enabled/default
```

3. Configure `/etc/nginx/sites-available/pollydub.com`.

Compare this file with the prepared configuration at `~/pollydub/deploy/pro/nginx/pollydub.com`.

The secure configurations will be missing from the configuration file. The SSL configurations are added by the Certbot installer. Do not manually add the secure configurations shown below.

```text
upstream app_server {
    server unix:/run/pollydub/gunicorn.sock fail_timeout=60;
}

# 1) HTTP → HTTPS redirect (port 80 only)
server {
    listen 80;
    location = /favicon.ico { access_log off; log_not_found off; }
    server_name pollydub.com;
    return 301 https://$host$request_uri;
}

# 2) HTTPS app (port 443 only)
server {
    listen 443 ssl;
    location = /favicon.ico { access_log off; log_not_found off; }
    server_name pollydub.com;

    if ($request_method ~ ^(OPTIONS)$ ) {
        return 403;
    }

    root /usr/share/nginx/html;
    index index.html index.htm;
    client_max_body_size 4G;
    keepalive_timeout 65;

    location /media_files {
        alias /home/django/pollydub/media_files/media;
        expires 7d;
        add_header Cache-Control "public";
        access_log off;
    }

    location /static {
        alias /home/django/pollydub/static_cdn/static;
        expires 30d;
        add_header Cache-Control "public, immutable";
        access_log off;
    }

    location /static/admin {
        alias /home/django/pollydub/static_cdn/static/admin;
        expires 30d;
        add_header Cache-Control "public, immutable";
        access_log off;
    }

    location / {
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header Host $host;
        proxy_redirect off;
        proxy_buffering off;
        proxy_pass http://unix:/run/pollydub/gunicorn.sock;
    }
}
```

The `proxy_pass` line above uses the Gunicorn Unix socket directly. This avoids slow or mismatched upstream connections and is the recommended production setup. The socket path must match Gunicorn's `--bind` in `deploy/pro/gunicorn/pollydub.service` (`unix:/run/pollydub/gunicorn.sock`).

**NOTE:** Remove the entire `server { listen 443 ssl }` section, then run the certbot command. Certbot will add the SSL key information to this file. After the Certbot command is finished, just paste back in the `pollydub.com` configuration file. The `pollydub.com` configuration was prepared from a working production configuration 😎.

```bash
sudo cp ~/pollydub/deploy/pro/nginx/pollydub.com /etc/nginx/sites-available/pollydub.com
```

4. After any Nginx configuration changes:

- Check for valid configuration.

```bash
sudo nginx -t
```

- Restart Nginx.

```bash
sudo systemctl reload nginx
sudo systemctl restart nginx
```

### Create LetsEncrypt Certificates

[Certbot Commands](https://eff-certbot.readthedocs.io/en/stable/using.html#certbot-commands)

Create LetsEncrypt Certificates with Certbot

The **--nginx** parameter installs certificate, key, and configures Nginx configuration files.

If Certbot is not already installed, install these packages:

```bash
sudo apt install certbot python3-certbot-nginx
```

Confirm the Nginx plugin installed.

```bash
root@pollydub:# certbot plugins
- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
* nginx
Description: Nginx Web Server plugin
Interfaces: Installer, Authenticator, Plugin
Entry point: nginx = certbot_nginx._internal.configurator:NginxConfigurator

* standalone
Description: Spin up a temporary webserver
Interfaces: Authenticator, Plugin
Entry point: standalone = certbot._internal.plugins.standalone:Authenticator

* webroot
Description: Place files in webroot directory
Interfaces: Authenticator, Plugin
Entry point: webroot = certbot._internal.plugins.webroot:Authenticator
- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
```

1. Register and create certificates for the domain.

```bash
sudo certbot -v --nginx -d pollydub.com
```

The questions and output appear similar to this:

```bash
Saving debug log to /var/log/letsencrypt/letsencrypt.log
Plugins selected: Authenticator nginx, Installer nginx
Enter email address (used for urgent renewal and security notices)
 (Enter 'c' to cancel): **********@fastmail.com

- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
Please read the Terms of Service at
https://letsencrypt.org/documents/LE-SA-v1.7-June-04-2026.pdf. You must agree in
order to register with the ACME server. Do you agree?
- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
(Y)es/(N)o: Y

- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
Would you be willing, once your first certificate is successfully issued, to
share your email address with the Electronic Frontier Foundation, a founding
partner of the Let's Encrypt project and the non-profit organization that
develops Certbot? We'd like to send you email about our work encrypting the web,
EFF news, campaigns, and ways to support digital freedom.
- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
(Y)es/(N)o: N
Account registered.
Requesting a certificate for pollydub.com
Performing the following challenges:
http-01 challenge for pollydub.com
Waiting for verification...
Cleaning up challenges

Successfully received certificate.
Certificate is saved at: /etc/letsencrypt/live/pollydub.com/fullchain.pem
Key is saved at:         /etc/letsencrypt/live/pollydub.com/privkey.pem
This certificate expires on 2026-10-04.
These files will be updated when the certificate renews.
Certbot has set up a scheduled task to automatically renew this certificate in the background.

Deploying certificate
Deploying Certificate to VirtualHost /etc/nginx/sites-enabled/default
Successfully deployed certificate for pollydub.com to /etc/nginx/sites-enabled/default
Redirecting all traffic on port 80 to ssl in /etc/nginx/sites-enabled/default
Congratulations! You have successfully enabled HTTPS on https://pollydub.com

- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
If you like Certbot, please consider supporting our work by:
 * Donating to ISRG / Let's Encrypt:   https://letsencrypt.org/donate
 * Donating to EFF:                    https://eff.org/donate-le
 ```

2. Certbot adds a few lines to the Nginx configuration. Review the `/etc/nginx/sites-enabled/default` file. 

```text
listen 443 ssl;
...
ssl_certificate /etc/letsencrypt/live/pollydub.com/fullchain.pem;
ssl_certificate_key /etc/letsencrypt/live/pollydub.com/privkey.pem;
include /etc/letsencrypt/options-ssl-nginx.conf;
ssl_dhparam /etc/letsencrypt/ssl-dhparams.pem;

ssl_ciphers 'ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384:ECDHE-ECDSA-CHACHA20-POLY1305:ECDHE-RSA-CHACHA20-POLY1305:ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256';
ssl_prefer_server_ciphers on;
...
```

If the configuration appears okay then reload and restart Nginx.

```bash
sudo nginx -t

sudo systemctl reload nginx
sudo systemctl restart nginx
```

Verify that Nginx is running.

```bash
sudo systemctl status nginx
```

The output should appear similar to this:

```bash
● nginx.service - A high performance web server and a reverse proxy server
     Loaded: loaded (/lib/systemd/system/nginx.service; disabled; vendor preset: enabled)
     Active: active (running) since Mon 2026-06-15 01:20:19 UTC; 4s ago
       Docs: man:nginx(8)
    Process: 161882 ExecStartPre=/usr/sbin/nginx -t -q -g daemon on; master_process on; (code=exited, status=0/SUCCESS)
    Process: 161883 ExecStart=/usr/sbin/nginx -g daemon on; master_process on; (code=exited, status=0/SUCCESS)
   Main PID: 161884 (nginx)
      Tasks: 17 (limit: 19043)
     Memory: 17.7M
        CPU: 65ms
     CGroup: /system.slice/nginx.service
             ├─161884 "nginx: master process /usr/sbin/nginx -g daemon on; master_process on;"
             ├─161885 "nginx: worker process" "" "" "" "" "" "" "" "" "" "" "" "" "" "" "" "" "" "" "" "" "" "" "" "" "" "" ""
...
Jun 15 01:20:19 pollydubdev systemd[1]: Starting A high performance web server and a reverse proxy server...
Jun 15 01:20:19 pollydubdev systemd[1]: Started A high performance web server and a reverse proxy server.
```

### Final Test

Using your browser, navigate to your custom domain `https://pollydub.com`.

The website should appear successfully. Login with the admin user that was created during the Django installation.