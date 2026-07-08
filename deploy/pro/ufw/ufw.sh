#!/usr/bin/env bash

set -euo pipefail

IPV4_FILE="ipv4.txt"
IPV6_FILE="ipv6.txt"
SAFE_FILE="safe.txt"
STATE_DIR="./state"

mkdir -p "$STATE_DIR"

TMPDIR=$(mktemp -d)
trap 'rm -rf "$TMPDIR"' EXIT

NEW_IPV4="$TMPDIR/ipv4.normalized"
NEW_IPV6="$TMPDIR/ipv6.normalized"
NEW_SAFE="$TMPDIR/safe.normalized"

###############################################################################
# Validation
###############################################################################

validate_ipv4() {
    local ip=$1

    python3 - <<EOF
import ipaddress
try:
    ip = ipaddress.ip_network("$ip", strict=False)
    assert ip.version == 4
except:
    raise SystemExit(1)
EOF
}

validate_ipv6() {
    local ip=$1

    python3 - <<EOF
import ipaddress
try:
    ip = ipaddress.ip_network("$ip", strict=False)
    assert ip.version == 6
except:
    raise SystemExit(1)
EOF
}

###############################################################################
# Normalize
###############################################################################

normalize_file() {

    local infile="$1"
    local outfile="$2"
    local version="$3"

    : > "$outfile"

    [[ -f "$infile" ]] || return

    while IFS= read -r line; do

        line="${line%%#*}"
        line="$(echo "$line" | xargs)"

        [[ -z "$line" ]] && continue

        if [[ "$version" == "4" ]]; then
            validate_ipv4 "$line" || {
                echo "Invalid IPv4: $line"
                exit 1
            }
        else
            validate_ipv6 "$line" || {
                echo "Invalid IPv6: $line"
                exit 1
            }
        fi

        echo "$line"

    done < "$infile" | sort -u > "$outfile"
}

###############################################################################
# Normalize both lists
###############################################################################

echo "Validating IP lists..."

normalize_file "$IPV4_FILE" "$NEW_IPV4" 4
normalize_file "$IPV6_FILE" "$NEW_IPV6" 6
normalize_file "$SAFE_FILE" "$NEW_SAFE" 4

###############################################################################
# Detect changes
###############################################################################

OLD_IPV4="$STATE_DIR/ipv4.normalized"
OLD_IPV6="$STATE_DIR/ipv6.normalized"
OLD_SAFE="$STATE_DIR/safe.normalized"

touch "$OLD_IPV4" "$OLD_IPV6" "$OLD_SAFE"

if cmp -s "$OLD_IPV4" "$NEW_IPV4" &&
   cmp -s "$OLD_IPV6" "$NEW_IPV6" &&
   cmp -s "$OLD_SAFE" "$NEW_SAFE"; then

    echo "No whitelist changes detected."
    exit 0
fi

###############################################################################
# Backup UFW rules
###############################################################################

echo "Backing up UFW..."

cp /etc/ufw/user.rules "/etc/ufw/user.rules.$(date +%F-%H%M%S).bak"
cp /etc/ufw/user6.rules "/etc/ufw/user6.rules.$(date +%F-%H%M%S).bak"

###############################################################################
# Remove existing HTTP/HTTPS rules
###############################################################################

echo "Removing existing HTTP/HTTPS rules..."

while true; do

    RULE=$(ufw status numbered |
        grep -E '(80|443)/tcp' |
        head -1 |
        sed -E 's/^\[ *([0-9]+)\].*/\1/')

    [[ -z "$RULE" ]] && break

    yes | ufw delete "$RULE" >/dev/null

done

###############################################################################
# Add IPv4 whitelist
###############################################################################

echo "Installing IPv4 whitelist..."

while read -r ip; do
    [[ -z "$ip" ]] && continue
    ufw allow proto tcp from "$ip" to any port 80
    ufw allow proto tcp from "$ip" to any port 443
done < "$NEW_IPV4"

###############################################################################
# Add IPv6 whitelist
###############################################################################

echo "Installing IPv6 whitelist..."

while read -r ip; do
    [[ -z "$ip" ]] && continue
    ufw allow proto tcp from "$ip" to any port 80
    ufw allow proto tcp from "$ip" to any port 443
done < "$NEW_IPV6"

###############################################################################
# Add safe IP whitelist
###############################################################################

echo "Installing safe IP whitelist..."

while read -r ip; do
    [[ -z "$ip" ]] && continue
    ufw allow proto tcp from "$ip" to any port 80
    ufw allow proto tcp from "$ip" to any port 443
done < "$NEW_SAFE"

###############################################################################
# Final deny rules
###############################################################################

echo "Adding default deny rules..."

ufw deny proto tcp to any port 80
ufw deny proto tcp to any port 443

###############################################################################
# Reload
###############################################################################

echo "Reloading UFW..."

ufw reload

###############################################################################
# Save normalized state
###############################################################################

cp "$NEW_IPV4" "$OLD_IPV4"
cp "$NEW_IPV6" "$OLD_IPV6"
cp "$NEW_SAFE" "$OLD_SAFE"

###############################################################################
# Finished
###############################################################################

echo
echo "Firewall updated successfully."
echo

ufw status numbered