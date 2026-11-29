#!/bin/sh
# Ace Detective KPM uninstall hook. KPM runs it from the unpacked package folder,
# with "upgrade" as $1 when the package is being replaced by a newer version.
# It never deletes ./ (KPM does that), never deletes /mnt/us/acedetective (user
# case packs) and never writes to the root filesystem.
APP_ID="com.nardoman.acedetective"
DB="/var/local/appreg.db"
SCRIPTLET="/mnt/us/documents/acedetective.sh"
if [ "$1" = "upgrade" ]; then
    echo "Ace Detective: upgrade, keeping the scriptlet and the app registration"
    exit 0
fi
# Remove the scriptlet only if it is still the one this package installed.
if [ -f "$SCRIPTLET" ] && [ -f ./scriptlet/acedetective.sh ]; then
    if [ "$(md5sum < "$SCRIPTLET")" = "$(md5sum < ./scriptlet/acedetective.sh)" ]; then
        rm -f "$SCRIPTLET"
    fi
fi
rm -rf /var/local/mesquite/acedetective
if [ -f "$DB" ]; then
    sqlite3 "$DB" "DELETE FROM properties WHERE handlerId='$APP_ID'; DELETE FROM handlerIds WHERE handlerId='$APP_ID';"
fi
echo "Ace Detective: uninstalled (case packs in /mnt/us/acedetective were kept)"
exit 0
