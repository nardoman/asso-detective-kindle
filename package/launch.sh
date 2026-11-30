#!/bin/sh
# Ace Detective KPM launch hook (run by `kpm launch acedetective`, e.g. from the scriptlet).
#
# 1. Copies the app to the Mesquite apps folder.
# 2. Adds the extra case packs: first the ones shipped by KPM pack packages
#    (<packages>/<pkg>/acedetective-pack/<packId>/), then the USB folder
#    (/mnt/us/acedetective/packs/<packId>/). Duplicate pack ids are ignored by the app.
# 3. Writes generated/index.js, the list of language, art and pack files to load.
# 4. Registers the app in appreg.db and starts it through lipc.
#
# Overrides for testing: ACEDET_TARGET, ACEDET_USB_PACKS, ACEDET_KPM_PACKAGES,
# ACEDET_NO_LAUNCH=1 (stop after step 3).

APP_ID="com.nardoman.acedetective"
DB="/var/local/appreg.db"

PKG_DIR=$(cd "$(dirname "$0")" && pwd)
TARGET="${ACEDET_TARGET:-/var/local/mesquite/acedetective}"
USB="${ACEDET_USB_PACKS:-/mnt/us/acedetective/packs}"
KPMP="${ACEDET_KPM_PACKAGES:-/mnt/us/kmc/kpm/packages}"

if [ ! -f "$PKG_DIR/app/index.html" ]; then
    echo "Ace Detective: app not found in $PKG_DIR/app"
    exit 1
fi
case "$TARGET" in
    ""|"/") echo "Ace Detective: refusing target '$TARGET'"; exit 1 ;;
esac

# Stop an Ace Detective instance left running in memory (the Kindle keeps apps
# open in the background). Without this, starting the app after an upgrade
# brings back the old instance with the old code. The game saves after every
# step, so nothing is lost. Only processes started as "mesquite -l <APP_ID>"
# are touched.
acedet_pids() {
    for p in /proc/[0-9]*; do
        cmd=$(tr '\000' ' ' < "$p/cmdline" 2>/dev/null) || continue
        case "$cmd" in
            *mesquite*" -l $APP_ID "*) echo "${p#/proc/}" ;;
        esac
    done
}
stop_running() {
    pids=$(acedet_pids)
    if [ -z "$pids" ]; then
        echo "Ace Detective: no running instance"
        return 0
    fi
    echo "Ace Detective: stopping running instance (pid $pids)"
    lipc-set-prop com.lab126.appmgrd stop "app://$APP_ID" >/dev/null 2>&1
    sleep 1
    pids=$(acedet_pids)
    [ -n "$pids" ] && kill $pids 2>/dev/null && sleep 1
    pids=$(acedet_pids)
    [ -n "$pids" ] && kill -9 $pids 2>/dev/null && sleep 1
    if [ -n "$(acedet_pids)" ]; then
        echo "Ace Detective: could not stop the running instance; restart the Kindle if the old version shows"
    else
        echo "Ace Detective: running instance stopped"
    fi
    return 0
}
if [ "$ACEDET_NO_LAUNCH" != "1" ]; then
    stop_running
fi

# Directory names: letters, digits, _ and - only.
valid_name() {
    case "$1" in
        ""|*[!A-Za-z0-9_-]*) return 1 ;;
    esac
    return 0
}

# File names: letters, digits, ., _ and - only.
valid_file() {
    case "$1" in
        ""|*[!A-Za-z0-9._-]*) return 1 ;;
    esac
    return 0
}

# Art file names (<name>@<scale>.png): letters, digits, ., _, - and @ only.
valid_art() {
    case "$1" in
        ""|*[!A-Za-z0-9._@-]*) return 1 ;;
    esac
    return 0
}

# add_pack <source dir> <destination name>: copies the .js files of a pack dir
# and the valid-named PNGs of its art/ folder.
add_pack() {
    [ -f "$1/pack.js" ] || return 0
    dst="$TARGET/packs-ext/$2"
    mkdir -p "$dst" || return 0
    for f in "$1"/*.js; do
        [ -f "$f" ] || continue
        n=$(basename "$f")
        valid_file "$n" || continue
        cp "$f" "$dst/$n"
    done
    for f in "$1"/art/*.png; do
        [ -f "$f" ] || continue
        n=$(basename "$f")
        valid_art "$n" || continue
        mkdir -p "$dst/art" || return 0
        cp "$f" "$dst/art/$n"
    done
    echo "Ace Detective: added pack $2"
}

rm -rf "$TARGET"
mkdir -p "$TARGET" || exit 1
cp -r "$PKG_DIR/app/." "$TARGET/" || exit 1
mkdir -p "$TARGET/packs-ext" "$TARGET/generated"

# KPM pack packages
for p in "$KPMP"/*/; do
    [ -d "$p" ] || continue
    pkg=$(basename "$p")
    valid_name "$pkg" || continue
    for d in "$p"acedetective-pack/*/; do
        [ -d "$d" ] || continue
        n=$(basename "$d")
        valid_name "$n" || continue
        add_pack "${d%/}" "kpm-$pkg-$n"
    done
done

# USB packs
for d in "$USB"/*/; do
    [ -d "$d" ] || continue
    n=$(basename "$d")
    valid_name "$n" || continue
    add_pack "${d%/}" "usb-$n"
done

# generated/index.js: built-in packs, then KPM packs, then USB packs.
langs=""
for f in "$TARGET"/lang/*.js; do
    [ -f "$f" ] || continue
    n=$(basename "$f")
    valid_file "$n" || continue
    langs="$langs${langs:+, }\"lang/$n\""
done
packs=""
for d in "$TARGET"/packs/*/ "$TARGET"/packs-ext/kpm-*/ "$TARGET"/packs-ext/usb-*/; do
    [ -f "${d}pack.js" ] || continue
    valid_name "$(basename "$d")" || continue
    rel=${d#"$TARGET"/}
    files="\"pack.js\""
    [ -f "${d}art.js" ] && files="$files, \"art.js\""
    for t in "$d"text.*.js; do
        [ -f "$t" ] || continue
        n=$(basename "$t")
        valid_file "$n" || continue
        files="$files, \"$n\""
    done
    case "$rel" in
        packs-ext/kpm-*) kind=kpm ;;
        packs-ext/usb-*) kind=usb ;;
        *) kind=builtin ;;
    esac
    packs="$packs${packs:+, }{\"dir\": \"$rel\", \"files\": [$files], \"kind\": \"$kind\"}"
done
ev_status=none
ev_fresh=0
printf 'window.ACEDET_INDEX = {"langs": [%s], "art": ["art/art.js"], "packs": [%s], "events": {"status": "%s", "fresh": %s}};\n' "$langs" "$packs" "$ev_status" "$ev_fresh" > "$TARGET/generated/index.js" || exit 1
echo "Ace Detective: index written"

if [ "$ACEDET_NO_LAUNCH" = "1" ]; then
    exit 0
fi

TARGET_DIR="$TARGET"

#Redeclare To APPREG.DB
sqlite3 "$DB" <<EOF
INSERT OR IGNORE INTO interfaces(interface) VALUES('application');

INSERT OR IGNORE INTO handlerIds(handlerId) VALUES('$APP_ID');

INSERT OR REPLACE INTO properties(handlerId,name,value)
  VALUES('$APP_ID','lipcId','$APP_ID');
INSERT OR REPLACE INTO properties(handlerId,name,value)
  VALUES('$APP_ID','command','/usr/bin/mesquite -l $APP_ID -c file://$TARGET_DIR/');
INSERT OR REPLACE INTO properties(handlerId,name,value)
  VALUES('$APP_ID','supportedOrientation','U');
EOF

echo "Ace Detective: registered $APP_ID"
sleep 2

#Launch With LIPC
nohup lipc-set-prop com.lab126.appmgrd start app://$APP_ID >/dev/null 2>&1 &
exit 0
