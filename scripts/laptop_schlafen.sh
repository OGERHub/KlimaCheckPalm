#!/usr/bin/env bash
# Den lokalen Linux-Rechenlaptop für den Transport in den Energiesparmodus versetzen.
set -u

if [[ $# == 1 && ( $1 == --hilfe || $1 == --help || $1 == -h ) ]]; then
    printf '%s\n' 'Aufruf am Laptop: bash scripts/laptop_schlafen.sh' \
        'Lokale Simulationen und Batches pausieren bis zum Aufwachen.'
    exit 0
fi
if (( $# != 0 )); then
    printf '%s\n' 'Aufruf: bash scripts/laptop_schlafen.sh [--hilfe]' >&2
    exit 2
fi
if [[ -n ${SSH_CONNECTION:-}${SSH_CLIENT:-}${SSH_TTY:-} ]] || (( EUID == 0 )); then
    printf '%s\n' 'Bitte direkt am Laptop aus der eigenen Benutzersitzung aufrufen.' >&2
    exit 1
fi

if ! sitzung=$(loginctl show-session auto --property=Active --property=Remote); then
    printf '%s\n' 'Die lokale Benutzersitzung konnte nicht festgestellt werden.' >&2
    exit 1
fi
sitzung=$'\n'"$sitzung"$'\n'
if [[ $sitzung != *$'\nActive=yes\n'* || $sitzung != *$'\nRemote=no\n'* ]]; then
    printf '%s\n' 'Der Energiesparmodus setzt eine aktive lokale Sitzung voraus.' >&2
    exit 1
fi

printf '%s\n' 'Energiesparmodus wird angefordert. Vor dem Einpacken warten, bis der Laptop schläft.'
exec systemctl --no-ask-password --check-inhibitors=yes suspend
