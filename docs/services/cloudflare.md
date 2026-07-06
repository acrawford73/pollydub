# Cloudflare DNS

Cloudflare handles all DNS requests to the platform.

Cloudflare is the only third-party service that sits outside this project infrastructure. They offer exceptional DNS routing, security, and DDOS protection features.



## Cloudflare Setup

1. Add domain.

2. Add DNS `A` and `CAA` records.

3. Replace the domain's current nameservers with Cloudflare nameservers. Something similar: 

- `harlan.ns.cloudflare.com`
- `ines.ns.cloudflare.com`

4. At the domain registrar, make sure DNSSEC is `disabled` for the domain.

https://developers.cloudflare.com/dns/dnssec/?preferred-color-scheme=light#disable-dnssec

5. Only allow Cloudflare IP addresses at the origin.

https://developers.cloudflare.com/fundamentals/concepts/cloudflare-ip-addresses/?preferred-color-scheme=light

Copy the files in `deploy/pro/ufw/` and run the `ufw.sh` script. It will update the firewall with the Cloudflare IPs.

6. Additional steps to secure the origin.

https://developers.cloudflare.com/fundamentals/security/protect-your-origin-server/
