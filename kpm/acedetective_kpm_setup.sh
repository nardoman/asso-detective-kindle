#!/bin/sh
# Name: Ace Detective - KPM setup
# Author: nardoman
#
# Adds the Ace Detective KPM repository and installs Ace Detective from it,
# without typing the long URL in the search bar. Needs Wi-Fi. Everything is
# shown on screen and written to /mnt/us/acedetective/kpm-setup.log.
KPM=/var/local/kmc/bin/kpm
URL=https://raw.githubusercontent.com/nardoman/asso-detective-kindle/main/kpm/manifest.json
LOG=/mnt/us/acedetective/kpm-setup.log
mkdir -p /mnt/us/acedetective
{
    echo "=== Ace Detective KPM setup $(date) ==="
    echo "user: $(id)"
    echo "--- kpm version"
    "$KPM" version
    echo "--- repositories before"
    "$KPM" -y list-repo
    echo "--- add-repo"
    "$KPM" -y -d add-repo "$URL"
    echo "add-repo exit code: $?"
    echo "--- update"
    "$KPM" -y update
    echo "update exit code: $?"
    echo "--- install acedetective"
    "$KPM" -y -d install acedetective
    echo "install exit code: $?"
    echo "--- repositories after"
    "$KPM" -y list-repo
    echo "=== done ==="
} 2>&1 | tee "$LOG"
