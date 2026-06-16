# Nginx

Nginx is a high performance web server and a reverse proxy server.

## Installation

Nginx is installed as a Ubuntu / Debian package.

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

1. The domain you purchased at the domain registrar must point to Digital Ocean nameservers.

```
ns1.digitalocean.com
ns2.digitalocean.com
ns3.digitalocean.com
```

2. In the Network section of your Digital Ocean account, add the domain `pollydub.com`.

3. Three DNS records are added: A, CNAME, and CAA.

The A record points to the droplet created.

The CNAME is 'www' and points to the A record.

The CAA record is for whitelisting 'letsencrypt.com'. Settings:

```
Hostname = @
Authority Granted For = letsencrypt.org
Tag = issue
Flags = 0
TTL = 3600 (default)
```

After setting DNS records, check periodically whether they have been updated.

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

        # gzip_vary on;
        # gzip_proxied any;
        # gzip_comp_level 6;
        # gzip_buffers 16 8k;
        # gzip_http_version 1.1;
        # gzip_types text/plain text/css application/json application/javascript text/xml application/xml application/xml+rss text/javascript;

        ##
        # Virtual Host Configs
        ##

        include /etc/nginx/conf.d/*.conf;
        include /etc/nginx/sites-enabled/*;
}
```

2. Copy default server config to pollydub.com, then create symlink.

```bash
sudo cp /etc/nginx/sites-available/default /etc/nginx/sites-available/pollydub.com
ln -s /etc/nginx/sites-available/pollydub.com /etc/nginx/sites-enabled/pollydub.com
```

3. Configure `/etc/nginx/sites-available/pollydub.com`.

Compare this file with the prepared configuration at `~/pollydub/deploy/pro/nginx/pollydub.com`.

The secure configurations will be missing from the configuration file. The SSL configurations are added by the Certbot installer.

Do not manually add the secure configurations mentioned here.

```text
upstream app_server {
    server unix:/home/django/gunicorn.socket fail_timeout=0;
}

server {
    listen 80;
    #listen [::]:80;
    server_name pollydub.com;
    return 302 https://$server_name$request_uri;
}

server {
    if ($request_method ~ ^(OPTIONS)$ ) {
        return 403;
    }

    listen 443 ssl;
    #listen [::]:80 ipv6only=on;

    root /usr/share/nginx/html;
    index index.html index.htm;

    client_max_body_size 4G;

    server_name pollydub.com;

    keepalive_timeout 5;

    # Your Django project's media files - amend as required
    location /media  {
        alias /home/django/pollydub.com/media;
    }

    # your Django project's static files - amend as required
    location /static {
        alias /home/django/pollydub.com/static_cdn/static;
    }

    # Proxy the static assests for the Django Admin panel
    location /static/admin {
       #alias /usr/lib/python3/dist-packages/django/contrib/admin/static/admin/;
       alias /home/django/pollydub.com/static_cdn/static/admin;
    }

    location / {
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            proxy_set_header Host $host;
            proxy_redirect off;
            proxy_buffering off;
            proxy_pass http://app_server;
    }

}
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

2. Certbot adds a few lines to the Nginx configuration. Review the sites-enabled/pollydub.com file. 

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