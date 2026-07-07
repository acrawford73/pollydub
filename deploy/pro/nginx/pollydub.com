upstream app_server {
    server unix:/var/run/pollydub/gunicorn.sock fail_timeout=60;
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
    
    ssl_certificate /etc/letsencrypt/live/pollydub.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/pollydub.com/privkey.pem;
    include /etc/letsencrypt/options-ssl-nginx.conf;
    ssl_dhparam /etc/letsencrypt/ssl-dhparams.pem;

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
        proxy_pass http://unix:/var/run/pollydub/gunicorn.sock;
    }
}