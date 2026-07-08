# Cloudflare DNS

Cloudflare handles all DNS requests to the platform.

Cloudflare is the only third-party service that sits outside this project infrastructure. They offer exceptional DNS routing, security, and DDOS protection features.

## Cloudflare Setup

### Add Domain and Configure DNS

1. Add domain.

2. Add DNS `A` and `CAA` records.

3. Replace the domain's current nameservers with Cloudflare nameservers. Something similar: 

- `harlan.ns.cloudflare.com`
- `ines.ns.cloudflare.com`

4. At the domain registrar, make sure DNSSEC is `disabled` for the domain.

https://developers.cloudflare.com/dns/dnssec/?preferred-color-scheme=light#disable-dnssec

### Greenlight Cloudflare IPs

Only allow Cloudflare IP addresses at the origin.

https://developers.cloudflare.com/fundamentals/concepts/cloudflare-ip-addresses/?preferred-color-scheme=light

Copy the files in `deploy/pro/ufw/` and run the `ufw.sh` script. 

To avoid getting locked out, configure the safe IPs in the `safe.txt` file. These IPs are known hosts that can connect to the server. 

It would be a great idea to buy one reserved IP specifically for a jumpserver.

The script will update the firewall with the Cloudflare IPs, as well as safe IPs so that you are not locked out.

### Additional steps to secure the origin (Optional)

https://developers.cloudflare.com/fundamentals/security/protect-your-origin-server/

### Security Rules

Configure additional security rules as needed. 

Create a new custom security rule and call it `Custom-1`. Add these block conditions, as logic OR:

- URI: `/*.php`
- URI: `/*.xml`
- URI Path: `/cgi-bin/*`
- URI Path: `/wp-admin/*`
- URI Path: `/wp-content/*`
- URI Path: `/SDK/*`
- URI Path: `/wiki/*`

### Block Crawlers

Navigate to `AI Crawl Control`, then `Security`. Block all crawlers.

A few more crawlers will show up gradually over the next few days. Check back and block them too.