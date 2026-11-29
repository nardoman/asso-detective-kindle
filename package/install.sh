#!/bin/sh
# Ace Detective KPM install hook. KPM runs it from the unpacked package folder,
# with "upgrade" as $1 when this install is part of an upgrade.
if [ "$1" = "upgrade" ]; then
    echo "Ace Detective: upgrading"
fi
# The scriptlet makes Ace Detective appear in the Kindle library.
cp scriptlet/acedetective.sh /mnt/us/documents/acedetective.sh || exit 1
# Folder for user case packs (USB storage root, not indexed by the Kindle).
mkdir -p /mnt/us/acedetective/packs
# Ask the library to scan documents/ again, so the item shows up at once (it
# may otherwise appear late, or not at all if an item with the same name was
# removed from the library before). Not available on every firmware: a
# failure is reported and ignored; restarting the Kindle has the same effect.
if lipc-set-prop com.lab126.scanner doFullScan 1 >/dev/null 2>&1; then
    echo "Ace Detective: library rescan requested"
else
    echo "Ace Detective: library rescan not available; restart the Kindle if \"Detective Asso - Ace Detective\" does not appear"
fi
echo "Ace Detective: installed. Open \"Detective Asso - Ace Detective\" from the library to play."
exit 0
