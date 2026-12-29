#!/bin/sh
# despliegue.md, «Respaldos»: the receiver asks the server of a product for its backup, and
# keeps it in <folder>. Then it forgets what passed its retention and checks its copy, with the
# password of the repository in <password file>: the server only adds.
#
#     ./backup.sh <app> <host> <folder> <password file> [<private key> [<port>]]
#
# Without a key, or with an empty one, ssh takes its own; the port is the one of its sshd, 22
# without it. It asks nothing: a server that is not in known_hosts, or a key with a passphrase and
# no agent, fails.
#
# rest-server 0.15.0, from its release on GitHub, restic 0.18.0, ssh and curl are on the PATH.
# From canone: plataformas/despliegue.md.
set -eu
product=$1 host=$2 repos=$3 password=$4 key=${5:-} port=${6:-22}
version=0.15.0
case "$(restic version)" in
    "restic 0.18.0 "*) ;;
    *) echo "restic is not 0.18.0" >&2; exit 1 ;;
esac
if ! server=$(command -v rest-server); then
    echo "rest-server is not installed" >&2
    exit 1
fi
case "$("$server" --version)" in
    *" rest-server $version "*) ;;
    *) echo "rest-server is not $version" >&2; exit 1 ;;
esac
# Whatever else listens there would take the backup instead.
if curl --silent --output /dev/null http://127.0.0.1:8001/; then
    echo "another program listens on 127.0.0.1:8001" >&2
    exit 1
fi
# The server adds backups, but cannot delete or rewrite them.
"$server" --path "$repos" --listen 127.0.0.1:8001 --append-only --no-auth &
rest=$!
trap 'kill "$rest"' EXIT
tries=50
until curl --silent --output /dev/null http://127.0.0.1:8001/; do
    tries=$((tries - 1))
    if [ "$tries" -eq 0 ] || ! kill -0 "$rest" 2>/dev/null; then
        echo "rest-server does not listen on 127.0.0.1:8001" >&2
        exit 1
    fi
    sleep 0.2
done
set -- -T -o BatchMode=yes -o ExitOnForwardFailure=yes -p "$port"
# Only that key: sshd counts each one of the agent as an attempt.
if [ -n "$key" ]; then set -- "$@" -o IdentitiesOnly=yes -i "$key"; fi
# Without the tunnel, ssh ends instead of asking for the backup.
ssh "$@" -R 127.0.0.1:8001:127.0.0.1:8001 "$product-receiver@$host"
repository="$repos/$product"
# The server is done, and a backup cut short leaves its lock.
restic --repo "$repository" --password-file "$password" unlock --remove-all
restic --repo "$repository" --password-file "$password" forget --group-by= --keep-within-daily 7d --keep-within-weekly 1m --keep-within-monthly 1y --prune
restic --repo "$repository" --password-file "$password" check --read-data-subset 5%
