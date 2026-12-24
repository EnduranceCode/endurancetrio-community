#!/bin/bash
#
# Copyright (c) 2011-2026 Ricardo do Canto
#
# This file is part of the EnduranceTrio project.
#
# Licensed under the Functional Software License (FSL), Version 1.1, ALv2 Future License
# (the "License");
#
# You may not use this file except in compliance with the License. You may obtain a copy
# of the License at https://fsl.software/
#
# THE SOFTWARE IS PROVIDED "AS IS" AND WITHOUT WARRANTIES OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING WITHOUT LIMITATION WARRANTIES OF MERCHANTABILITY, FITNESS FOR A
# PARTICULAR PURPOSE, MERCHANTABILITY, TITLE OR NON-INFRINGEMENT.
#
# IN NO EVENT WILL WE HAVE ANY LIABILITY TO YOU ARISING OUT OF OR RELATED TO THE
# SOFTWARE, INCLUDING INDIRECT, SPECIAL, INCIDENTAL OR CONSEQUENTIAL DAMAGES,
# EVEN IF WE HAVE BEEN INFORMED OF THEIR POSSIBILITY IN ADVANCE.
#

set -euo pipefail

# Project-specific configuration.
# Keep project-specific values in this block so a downstream repository (for
# example, EnduranceTrio Extended) can adapt the script with minimal merge
# conflicts while the remaining logic stays shared with the Tracker repository.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_NAME="EnduranceTrio"
COMPOSE_PROJECT="endurancetrio-community"
COMPOSE_FILE="$SCRIPT_DIR/docker-compose.yaml"

print_usage() {
    cat <<EOF
Usage: $0 [--help]

Deploys $APP_NAME with Docker Compose and follows the container logs in lnav.
The deployment command is:
docker compose -p $COMPOSE_PROJECT -f $COMPOSE_FILE up -d prd-endurancetrio-community

Options:
  -h, --help
      Show this help message and exit.

After a successful deployment, logs stream from:
docker compose -p $COMPOSE_PROJECT -f $COMPOSE_FILE logs prd-endurancetrio-community -f | lnav

Press q in lnav to leave the log view; the containers keep running detached.
EOF
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        -h|--help)
            print_usage
            exit 0
            ;;
        *)
            echo "Error: unknown argument: $1" >&2
            print_usage >&2
            exit 2
            ;;
    esac
done

if ! command -v lnav >/dev/null 2>&1; then
    echo "Error: lnav is not installed. Install it with: sudo apt update && sudo apt install lnav" >&2
    exit 1
fi

if ! command -v docker >/dev/null 2>&1; then
    echo "Error: docker is not installed or not in PATH." >&2
    exit 1
fi

if ! docker compose version >/dev/null 2>&1; then
    echo "Error: the docker compose plugin is not available. Install it with: sudo apt install docker-compose-plugin" >&2
    exit 1
fi

docker compose -p "$COMPOSE_PROJECT" -f "$COMPOSE_FILE" up -d prd-endurancetrio-community

set +o pipefail
docker compose -p "$COMPOSE_PROJECT" -f "$COMPOSE_FILE" logs prd-endurancetrio-community -f | lnav
exit "${PIPESTATUS[1]}"
