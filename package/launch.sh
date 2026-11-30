#!/bin/sh
# Ace Detective KPM launch hook (run by `kpm launch acedetective`, e.g. from the scriptlet).
#
# 1. Copies the app to the Mesquite apps folder.
# 2. Adds the extra case packs: first the ones shipped by KPM pack packages
#    (<packages>/<pkg>/acedetective-pack/<packId>/), then the downloadable events
#    (fetched when Wi-Fi is on, cached in /mnt/us/acedetective/events/<id>/), then
#    the USB folder (/mnt/us/acedetective/packs/<packId>/). Duplicate pack ids are
#    ignored by the app.
# 3. Writes generated/index.js, the list of language, art and pack files to load.
# 4. Registers the app in appreg.db and starts it through lipc.
#
# Events: the index URL comes from ACEDET_EVENTS_URL, else the first url= line of
# /mnt/us/acedetective/events.conf (url=off turns events off), else the default
# below. The whole download step is limited to 12 seconds.
#
# Overrides for testing: ACEDET_TARGET, ACEDET_USB_PACKS, ACEDET_KPM_PACKAGES,
# ACEDET_NO_LAUNCH=1 (stop after step 3), ACEDET_EVENTS_URL, ACEDET_EVENTS_CONF,
# ACEDET_EVENTS_CACHE, ACEDET_EVENTS_BUDGET (seconds), ACEDET_WIFI (on/off),
# ACEDET_SCRATCH (temporary folder, default /tmp).

APP_ID="com.nardoman.acedetective"
DB="/var/local/appreg.db"

PKG_DIR=$(cd "$(dirname "$0")" && pwd)
TARGET="${ACEDET_TARGET:-/var/local/mesquite/acedetective}"
USB="${ACEDET_USB_PACKS:-/mnt/us/acedetective/packs}"
KPMP="${ACEDET_KPM_PACKAGES:-/mnt/us/kmc/kpm/packages}"
EV_DEFAULT_URL="https://raw.githubusercontent.com/nardoman/asso-detective-kindle/main/events/index.txt"
EV_CONF="${ACEDET_EVENTS_CONF:-/mnt/us/acedetective/events.conf}"
EV_CACHE="${ACEDET_EVENTS_CACHE:-/mnt/us/acedetective/events}"
EV_BUDGET="${ACEDET_EVENTS_BUDGET:-12}"
EV_TMP="${ACEDET_SCRATCH:-/tmp}/acedet-events.$$"
case "$EV_BUDGET" in
    ""|*[!0-9]*) EV_BUDGET=12 ;;
esac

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

# Downloadable events. ev_status: none, ok, cached, offline, off, timeout,
# error or notools; ev_fresh: events downloaded at this launch.
ev_status=none
ev_fresh=0
CR=$(printf '\r')

# valid_url <url>: http(s), allowed characters only, at most 300 characters.
valid_url() {
    case "$1" in
        https://?*|http://?*) ;;
        *) return 1 ;;
    esac
    case "$1" in
        *[!A-Za-z0-9:/._~%?=\&+-]*) return 1 ;;
    esac
    [ ${#1} -le 300 ] || return 1
    return 0
}

# ev_left: seconds left of the events budget.
ev_left() {
    echo $((EV_BUDGET - ($(date +%s) - ev_t0)))
}

# ev_fetch <url> <out> <maxsecs>: 0 ok, 1 timeout, 2 server unreachable,
# 3 other failure (ev_rc holds the tool's exit code).
ev_fetch() {
    ev_rc=0
    if [ "$ev_tool" = curl ]; then
        curl -fsSL --connect-timeout 3 --max-time "$3" -o "$2" "$1" </dev/null
        ev_rc=$?
        case $ev_rc in
            0) return 0 ;;
            28) return 1 ;;
            6|7) return 2 ;;
        esac
        return 3
    fi
    wget -q -T "$3" -O "$2" "$1" </dev/null &
    wpid=$!
    i=0
    while kill -0 "$wpid" 2>/dev/null; do
        if [ "$i" -ge "$3" ]; then
            kill "$wpid" 2>/dev/null
            wait "$wpid" 2>/dev/null
            ev_rc=watchdog
            return 1
        fi
        sleep 1
        i=$((i + 1))
    done
    wait "$wpid"
    ev_rc=$?
    [ "$ev_rc" -eq 0 ] && return 0
    return 3
}

# ev_entry_ok <id> <entry>: archive entries allowed in an event.
ev_entry_ok() {
    case "$2" in
        "$1/pack.js"|"$1/art.js") return 0 ;;
        "$1"/text.*.js)
            l=${2#"$1"/text.}
            l=${l%.js}
            case "$l" in
                [a-z][a-z]|[a-z][a-z][a-z]) return 0 ;;
            esac
            return 1 ;;
        "$1"/art/*.png)
            n=${2#"$1"/art/}
            case "$n" in
                */*) return 1 ;;
            esac
            valid_art "$n" && return 0
            return 1 ;;
    esac
    return 1
}

# ev_get <id> <version> <sha256> <file> <base url>: downloads, checks and caches
# one event. Returns 0 when the event was cached.
ev_get() {
    left=$(ev_left)
    if [ "$left" -le 0 ]; then
        echo "Ace Detective: events: $1 skipped: time budget exhausted"
        return 1
    fi
    [ "$left" -gt 8 ] && left=8
    tf="$EV_TMP/$1.tar"
    ev_fetch "$5$4" "$tf" "$left"
    case $? in
        0) ;;
        1) echo "Ace Detective: events: $1 rejected: download timed out"; return 1 ;;
        *) echo "Ace Detective: events: $1 rejected: download failed (exit $ev_rc)"; return 1 ;;
    esac
    sz=$(wc -c < "$tf")
    if [ ${sz:-0} -gt 5242880 ]; then
        echo "Ace Detective: events: $1 rejected: archive larger than 5 MB"
        return 1
    fi
    if command -v sha256sum >/dev/null 2>&1; then
        dg=$(sha256sum "$tf" | cut -d ' ' -f 1)
        if [ "$dg" != "$3" ]; then
            echo "Ace Detective: events: $1 rejected: sha256 mismatch"
            return 1
        fi
    fi
    lst="$EV_TMP/$1.lst"
    if ! tar -tf "$tf" > "$lst" 2>/dev/null; then
        echo "Ace Detective: events: $1 rejected: unreadable archive"
        return 1
    fi
    cnt=$(wc -l < "$lst")
    if [ ${cnt:-0} -gt 400 ]; then
        echo "Ace Detective: events: $1 rejected: more than 400 entries"
        return 1
    fi
    while IFS= read -r e; do
        if ! ev_entry_ok "$1" "$e"; then
            echo "Ace Detective: events: $1 rejected: bad entry $e"
            return 1
        fi
    done < "$lst"
    xd="$EV_TMP/x.$1"
    rm -rf "$xd"
    mkdir -p "$xd" || return 1
    if ! tar -xf "$tf" -C "$xd" 2>/dev/null; then
        echo "Ace Detective: events: $1 rejected: extraction failed"
        return 1
    fi
    while IFS= read -r e; do
        if [ -L "$xd/$e" ] || [ ! -f "$xd/$e" ]; then
            echo "Ace Detective: events: $1 rejected: $e is not a plain file"
            return 1
        fi
    done < "$lst"
    if [ ! -f "$xd/$1/pack.js" ]; then
        echo "Ace Detective: events: $1 rejected: no pack.js"
        return 1
    fi
    rm -rf "$EV_CACHE/$1.new"
    if ! mv "$xd/$1" "$EV_CACHE/$1.new" || ! printf '%s\n' "$2" > "$EV_CACHE/$1.new/.version"; then
        rm -rf "$EV_CACHE/$1.new"
        echo "Ace Detective: events: $1 rejected: cannot write the cache"
        return 1
    fi
    rm -rf "$EV_CACHE/$1"
    mv "$EV_CACHE/$1.new" "$EV_CACHE/$1" || return 1
    echo "Ace Detective: events: $1 $2 downloaded"
    return 0
}

# fetch_events: sets ev_status and ev_fresh; never fails the launch.
fetch_events() {
    url="$ACEDET_EVENTS_URL"
    if [ -z "$url" ] && [ -f "$EV_CONF" ]; then
        url=$(sed -n 's/^url=//p' "$EV_CONF" 2>/dev/null | head -n 1 | tr -d '\r')
    fi
    [ -n "$url" ] || url="$EV_DEFAULT_URL"
    if [ "$url" = off ]; then
        ev_status=off
        echo "Ace Detective: events off"
        return 0
    fi
    if ! valid_url "$url"; then
        ev_status=error
        echo "Ace Detective: events error: invalid URL in the configuration"
        return 0
    fi
    wifi="$ACEDET_WIFI"
    if [ -z "$wifi" ]; then
        if command -v lipc-get-prop >/dev/null 2>&1; then
            if st=$(lipc-get-prop com.lab126.wifid cmState 2>/dev/null); then
                st=$(printf '%s' "$st" | tr -d ' \r\n')
                if [ "$st" = CONNECTED ]; then wifi=on; else wifi=off; fi
            else
                wifi=on
            fi
        else
            wifi=on
        fi
    fi
    if [ "$wifi" = off ]; then
        ev_status=offline
        echo "Ace Detective: events offline (Wi-Fi not connected)"
        return 0
    fi
    if command -v curl >/dev/null 2>&1; then
        ev_tool=curl
    elif command -v wget >/dev/null 2>&1; then
        ev_tool=wget
    else
        ev_status=notools
        echo "Ace Detective: events skipped: no curl or wget"
        return 0
    fi
    if ! mkdir -p "$EV_CACHE" 2>/dev/null || [ ! -w "$EV_CACHE" ]; then
        ev_status=error
        echo "Ace Detective: events error: cannot write $EV_CACHE"
        return 0
    fi
    if ! mkdir -p "$EV_TMP" 2>/dev/null; then
        ev_status=error
        echo "Ace Detective: events error: cannot create $EV_TMP"
        return 0
    fi
    ev_t0=$(date +%s)
    left=$(ev_left)
    [ "$left" -gt 4 ] && left=4
    if [ "$left" -le 0 ]; then
        ev_status=timeout
        echo "Ace Detective: events timeout: no time budget"
        return 0
    fi
    idx="$EV_TMP/index.txt"
    ev_fetch "$url" "$idx" "$left"
    case $? in
        0) ;;
        1) ev_status=timeout; echo "Ace Detective: events timeout (index, exit $ev_rc)"; return 0 ;;
        2) ev_status=cached; echo "Ace Detective: events cached: server unreachable (exit $ev_rc)"; return 0 ;;
        *) ev_status=error; echo "Ace Detective: events error: index download failed (exit $ev_rc)"; return 0 ;;
    esac
    base="${url%/*}/"
    lines=0
    {
        IFS= read -r hdr
        hdr=${hdr%"$CR"}
        if [ "$hdr" != "acedet-events 1" ]; then
            ev_status=error
            echo "Ace Detective: events error: bad index header"
            return 0
        fi
        ev_status=ok
        while IFS= read -r line || [ -n "$line" ]; do
            line=${line%"$CR"}
            case "$line" in
                ""|"#"*) continue ;;
            esac
            lines=$((lines + 1))
            if [ "$lines" -gt 20 ]; then
                echo "Ace Detective: events: more than 20 events listed, the rest is ignored"
                break
            fi
            set -f
            set -- $line
            set +f
            if [ $# -ne 4 ]; then
                echo "Ace Detective: events: bad index line skipped"
                continue
            fi
            if ! valid_name "$1" \
                || ! printf '%s\n' "$2" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+$' \
                || ! printf '%s\n' "$3" | grep -Eq '^[0-9a-f]{64}$' \
                || ! valid_file "$4"; then
                echo "Ace Detective: events: bad index line for '$1' skipped"
                continue
            fi
            case "$4" in
                *.tar) ;;
                *) echo "Ace Detective: events: $1 skipped: not a .tar file"; continue ;;
            esac
            cur=$(cat "$EV_CACHE/$1/.version" 2>/dev/null)
            if [ "$cur" = "$2" ] && [ -f "$EV_CACHE/$1/pack.js" ]; then
                continue
            fi
            if ev_get "$1" "$2" "$3" "$4" "$base"; then
                ev_fresh=$((ev_fresh + 1))
            fi
        done
    } < "$idx"
    echo "Ace Detective: events ok, $ev_fresh new"
    return 0
}

fetch_events
rm -rf "$EV_TMP"

# Install every cached event, whatever the download status.
for d in "$EV_CACHE"/*/; do
    [ -d "$d" ] || continue
    n=$(basename "$d")
    valid_name "$n" || continue
    add_pack "${d%/}" "evt-$n"
done

# USB packs
for d in "$USB"/*/; do
    [ -d "$d" ] || continue
    n=$(basename "$d")
    valid_name "$n" || continue
    add_pack "${d%/}" "usb-$n"
done

# generated/index.js: built-in packs, then KPM packs, then events, then USB packs.
langs=""
for f in "$TARGET"/lang/*.js; do
    [ -f "$f" ] || continue
    n=$(basename "$f")
    valid_file "$n" || continue
    langs="$langs${langs:+, }\"lang/$n\""
done
packs=""
for d in "$TARGET"/packs/*/ "$TARGET"/packs-ext/kpm-*/ "$TARGET"/packs-ext/evt-*/ "$TARGET"/packs-ext/usb-*/; do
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
        packs-ext/evt-*) kind=event ;;
        packs-ext/usb-*) kind=usb ;;
        *) kind=builtin ;;
    esac
    packs="$packs${packs:+, }{\"dir\": \"$rel\", \"files\": [$files], \"kind\": \"$kind\"}"
done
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
