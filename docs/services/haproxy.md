# Haproxy Installation

Haproxy is used as the load balancer for the Django web servers. 

[Haproxy.com](https://www.haproxy.com/solutions/load-balancing)

## Download Haproxy

Download the community edition, Haproxy 3.4 LTS.

[Haproxy.org](https://www.haproxy.org/)

Direct

[Download haproxy-3.4.0.tar.gz](https://www.haproxy.org/download/3.4/src/haproxy-3.4.0.tar.gz)

## Configuration

Copy the configuration template [haproxy.conf](../deploy/pro/haproxy/haproxy.conf) to `/etc/haproxy/haproxy.conf`.

Adjust the configuration based on the number of web servers.

Final configuration TBD.