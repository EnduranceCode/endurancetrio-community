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

APACHE_LOG_DIR="${APACHE_LOG_DIR:-/var/log/apache2}"

APP_ENV="prd"
APACHE_DOMAIN=""
CONSOLE_MODE=false

print_usage() {
    cat <<EOF
Usage: $0 [--env <stg|prd>] [--apache <SECOND_LEVEL_DOMAIN_SLD>] [--console]

Starts lnav for the application logs. By default, opens the production (prd)
application log directory (application log, GC log and rotated files).

Options:
  --env <stg|prd>
      Select the environment whose logs are read (default: prd).
  --apache <SECOND_LEVEL_DOMAIN_SLD>
      Also open the Apache access and error logs for the main, api and openapi
      vhosts. Rerun with sudo (or as a user in the adm group) if the Apache logs
      are not readable.
  --console
      Follow the Docker container console logs
      (docker logs -f <container> | lnav) instead of opening log files.
  -h, --help
      Show this help message and exit.

Environment variables:
  APP_LOG_DIR        Application log directory (default: /opt/endurancetrio-community/logs/<env>)
  APACHE_LOG_DIR     Apache log directory (default: /var/log/apache2)
  APP_CONTAINER      Container name for --console (default: <env>-endurancetrio-community)

Examples:
  $0
  $0 --env stg
  $0 --apache example
  sudo $0 --apache example
  $0 --console
  $0 --env stg --console
EOF
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --env)
            if [[ $# -lt 2 || -z "${2:-}" || "$2" == --* ]]; then
                echo "Error: --env requires a value (stg or prd)." >&2
                print_usage >&2
                exit 2
            fi
            case "$2" in
                stg|prd)
                    APP_ENV="$2"
                    ;;
                *)
                    echo "Error: invalid environment: $2 (expected stg or prd)." >&2
                    print_usage >&2
                    exit 2
                    ;;
            esac
            shift 2
            ;;
        --apache)
            if [[ $# -lt 2 || -z "${2:-}" || "$2" == --* ]]; then
                echo "Error: --apache requires a domain value." >&2
                print_usage >&2
                exit 2
            fi
            APACHE_DOMAIN="$2"
            shift 2
            ;;
        --console)
            CONSOLE_MODE=true
            shift
            ;;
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

APP_LOG_DIR="${APP_LOG_DIR:-/opt/endurancetrio-community/logs/$APP_ENV}"
APP_CONTAINER="${APP_CONTAINER:-${APP_ENV}-endurancetrio-community}"

if [[ "$CONSOLE_MODE" == "true" && -n "$APACHE_DOMAIN" ]]; then
    echo "Error: --console cannot be combined with --apache." >&2
    exit 2
fi

if ! command -v lnav >/dev/null 2>&1; then
    echo "Error: lnav is not installed. Install it with: sudo apt update && sudo apt install lnav" >&2
    exit 1
fi

if [[ "$CONSOLE_MODE" == "true" ]]; then
    if ! command -v docker >/dev/null 2>&1; then
        echo "Error: docker is not installed or not in PATH." >&2
        exit 1
    fi

    set +o pipefail
    docker logs -f "$APP_CONTAINER" | lnav
    exit "${PIPESTATUS[1]}"
fi

if [[ ! -d "$APP_LOG_DIR" ]]; then
    echo "Error: application log directory not found: $APP_LOG_DIR" >&2
    exit 1
fi

if [[ ! -r "$APP_LOG_DIR" || ! -x "$APP_LOG_DIR" ]]; then
    echo "Error: cannot access application log directory: $APP_LOG_DIR" >&2
    echo "Check permissions or rerun with sudo." >&2
    exit 1
fi

LOG_PATHS=("$APP_LOG_DIR")

if [[ -n "$APACHE_DOMAIN" ]]; then
    if [[ ! -d "$APACHE_LOG_DIR" ]]; then
        echo "Error: Apache log directory not found: $APACHE_LOG_DIR" >&2
        exit 1
    fi

    if [[ ! -r "$APACHE_LOG_DIR" || ! -x "$APACHE_LOG_DIR" ]]; then
        echo "Error: cannot access Apache log directory: $APACHE_LOG_DIR" >&2
        echo "Rerun with sudo (for example: sudo $0 --apache $APACHE_DOMAIN) or as a user in the adm group." >&2
        exit 1
    fi

    apache_logs=(
        "$APACHE_LOG_DIR/${APACHE_DOMAIN}_access.log"
        "$APACHE_LOG_DIR/${APACHE_DOMAIN}_error.log"
        "$APACHE_LOG_DIR/api_${APACHE_DOMAIN}_access.log"
        "$APACHE_LOG_DIR/api_${APACHE_DOMAIN}_error.log"
        "$APACHE_LOG_DIR/openapi_${APACHE_DOMAIN}_access.log"
        "$APACHE_LOG_DIR/openapi_${APACHE_DOMAIN}_error.log"
    )

    existing_apache_logs=()
    for log_file in "${apache_logs[@]}"; do
        if [[ ! -e "$log_file" ]]; then
            echo "Warning: skipping missing Apache log: $log_file" >&2
        elif [[ ! -r "$log_file" ]]; then
            echo "Error: cannot read Apache log: $log_file" >&2
            echo "Rerun with sudo (for example: sudo $0 --apache $APACHE_DOMAIN) or as a user in the adm group." >&2
            exit 1
        else
            existing_apache_logs+=("$log_file")
        fi
    done

    if [[ ${#existing_apache_logs[@]} -eq 0 ]]; then
        echo "Error: no Apache logs found in $APACHE_LOG_DIR for domain '$APACHE_DOMAIN'." >&2
        exit 1
    fi

    LOG_PATHS+=("${existing_apache_logs[@]}")
fi

exec lnav "${LOG_PATHS[@]}"
