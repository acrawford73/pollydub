# Networking

The standalone single server instance can run all services on localhost (127.0.0.1). However, it is recommended to setup a local network on the Proxmox or use the internal network of the cloud provider.

## Internal Network (10.0.0.0/24)

For multiple instances of PollyDub hosts, the platform needs an internal network for locally accessible service hosts.

The following services should be accessible to the local network only:

1. PostgreSQL
2. Redis
3. Celery
4. Ollama

## Public Network

The single Django host install may be publicly accessible.

For redundant Django install, only the Haproxy load balancer is publicly accesssible.

The Django webservers will be on an internal network and serve HTTPS requests on a different port than 443.

If geo-redundancy is implemented, Cloudflare DNS points to the load balancer IPs.

## Cloudflare DNS

Cloudflare will be used for DNS request handling and security protections.