# Deployment Guide

This document covers the deployment workflow for the **EnduranceTrio** project. It describes how
to set up and run the application on a Linux server using Docker Compose and an Apache reverse
proxy, with both a **staging** and a **production** environment on the same server.

Source code is maintained in the personal repository
`https://github.com/EnduranceCode/endurancetrio-community`. Public releases and Docker image
publishing are executed from the organization repository
`https://github.com/endurancetrio/endurancetrio-community`.

For an overview of the project, see the [main README.md](../README.md).

## Table of Contents

1. [Server Requirements](#server-requirements)
2. [Container Architecture](#container-architecture)
3. [Prerequisites](#prerequisites)
4. [Server Setup](#server-setup)
5. [PostgreSQL Setup](#postgresql-setup)
6. [Application Deployment](#application-deployment)
7. [Reverse Proxy Setup](#reverse-proxy-setup)
8. [SSL Certificate](#ssl-certificate)
9. [JavaDoc Deployment](#javadoc-deployment)
10. [Monitoring](#monitoring)

## Server Requirements

The application is deployed on a single Linux server running Docker, Docker Compose, and Apache.

### Minimum (2 vCPU / 4 GB memory)

| Component      | Estimated memory |
|----------------|------------------|
| Alpine OS      | ~100 MB          |
| PostgreSQL     | ~300 MB          |
| Staging JVM    | ~1 GB            |
| Production JVM | ~1.5 GB          |
| **Total**      | **~2.9 GB**      |

This configuration is viable for low traffic. The staging container can be stopped when not in
use to free resources (see [Taking staging offline](#taking-staging-offline)).

### Recommended (4 vCPU / 8 GB memory)

| Component      | Estimated memory |
|----------------|------------------|
| Alpine OS      | ~100 MB          |
| PostgreSQL     | ~400 MB          |
| Staging JVM    | ~1.5 GB          |
| Production JVM | ~2.5 GB          |
| **Total**      | **~4.5 GB**      |

Provides comfortable headroom for concurrent environments, higher traffic, and GC spikes. The
larger heap also improves application performance under load.

> **Upgrade path:** When moving to a 4 vCPU / 8 GB server, increase the `STG_JAVA_XMS`, `STG_JAVA_XMX`,
> `PRD_JAVA_XMS`, and `PRD_JAVA_XMX` values in the `.env` file
> (e.g., production: 1024m/2048m, staging: 768m/1024m).

## Container Architecture

The deployment uses three Docker containers:

| Service                | Container name                | Spring profile | Internal port |
|------------------------|-------------------------------|----------------|---------------|
| PostgreSQL 18          | `endurancetrio-postgres`      | —              | 5432          |
| Staging application    | `stg-endurancetrio-community` | `dev`          | 8080          |
| Production application | `prd-endurancetrio-community` | `prod`         | 8080          |

Both application containers use the same internal port (8080). This is safe because each Docker
container has its own network namespace — `localhost:8080` inside the production container reaches
the production application, and `localhost:8080` inside the staging container reaches the staging
application. The external ports on the host are differentiated by the Apache reverse proxy
configuration.

Key design points:

- The PostgreSQL container hosts two databases: `stg_endurancetrio_community` (staging)
  and `prd_endurancetrio_community` (production).
- Both application containers connect to the same PostgreSQL instance using different credentials
  and different database URLs.
- The database files are stored on a bind mount at `/opt/endurancetrio-community/db/` so data
  persists across container redeployments.
- Logs are stored on the host filesystem under `/opt/endurancetrio-community/logs/stg/` and
  `/opt/endurancetrio-community/logs/prd/`.

## Prerequisites

### On the server

- [Docker](https://docs.docker.com/engine/install/) and
  [Docker Compose](https://docs.docker.com/compose/install/)
- [Apache HTTP Server](https://httpd.apache.org/) with `proxy`, `proxy_http`, `headers`, `rewrite`,
  and `alias` modules enabled
- This guide assumes that the Apache Server web root folder is configured as described
  [here](https://github.com/EnduranceCode/server-setup-guide/blob/master/02-01-apache-server-installation.md)
- A registered domain with DNS records pointing to the server's IP address for each subdomain

### On the development machine

- [Maven](https://maven.apache.org/) or the Maven Wrapper (`./mvnw`) for building the JavaDoc site
- [rsync](https://rsync.samba.org/) for uploading the JavaDoc to the server

## Server Setup

To create the necessary folders for the app installation, execute the following command
in the deployment server:

```shell
sudo mkdir -p /opt/endurancetrio-community/db
sudo mkdir -p /opt/endurancetrio-community/logs/prd
sudo mkdir -p /opt/endurancetrio-community/logs/stg
sudo mkdir -p /opt/endurancetrio-community/scripts
```

We will create a user to manage the **EnduranceTrio** application and set it as the owner
of the folder `/opt/endurancetrio-community/`. This will be achieved with the execution of the
following commands:

```shell
sudo useradd -r -s /usr/sbin/nologin endurancetrio
sudo chown -R endurancetrio:endurancetrio /opt/endurancetrio-community/
```

To confirm that the folder `/opt/endurancetrio-community/` has the correct ownership,
check the output of the following command:

```shell
ls -lag /opt/endurancetrio-community/
```

The folder `/opt/endurancetrio-community` will store the files necessary to deploy the application
with Docker Compose. To download, from this repository to the server, the `docker-compose.yaml` file
and the template for the `.env` file, as well as the PostgreSQL container initialization script,
execute the following commands:

```shell
cd /opt/endurancetrio-community/
sudo wget https://raw.githubusercontent.com/EnduranceCode/endurancetrio-community/refs/heads/master/docker/deployment/docker-compose.yaml
sudo wget https://raw.githubusercontent.com/EnduranceCode/endurancetrio-community/refs/heads/master/docker/deployment/.env-template
sudo wget -P scripts/ https://raw.githubusercontent.com/EnduranceCode/endurancetrio-community/refs/heads/master/docker/deployment/scripts/init-db.sh
```

To confirm that the files were downloaded, check the output of the following command:

```shell
ls -lag && ls -lag scripts/
```

Check the content of the `docker-compose.yaml` file with the below command, and if necessary, use
the [nano text editor](https://www.nano-editor.org/) to introduce the necessary adaptations.

```shell
cat docker-compose.yaml
```

Create a `.env` file in the deployment folder, based on the provided `.env-template`, using
the following command:

```shell
sudo mv .env-template .env
```

The `.env` file manages environment-specific configurations and secrets.

**Key Environment Variables:**

| Variable                     | Description                                                                          | Required    |
|------------------------------|--------------------------------------------------------------------------------------|-------------|
| `STG_VERSION`                | The Docker image tag to deploy for staging (e.g., `sha-abc1234-staging-fix-login`)   | Yes         |
| `PRD_VERSION`                | The Docker image tag to deploy for production (e.g., `1.0.0`)                        | Yes         |
| `PUID`                       | User ID under which the container process runs                                       | Yes         |
| `PGID`                       | Group ID under which the container process runs                                      | Yes         |
| `STG_ENDURANCETRIO_EXT_PORT` | Host port for staging app (e.g., `8081`)                                             | Yes         |
| `PRD_ENDURANCETRIO_EXT_PORT` | Host port for production app (e.g., `8080`)                                          | Yes         |
| `STG_JAVA_XMS`               | Initial JVM heap size for staging (e.g., `512m`)                                     | Optional    |
| `STG_JAVA_XMX`               | Maximum JVM heap size for staging (e.g., `768m`)                                     | Optional    |
| `PRD_JAVA_XMS`               | Initial JVM heap size for production (e.g., `768m`)                                  | Optional    |
| `PRD_JAVA_XMX`               | Maximum JVM heap size for production (e.g., `1024m`)                                 | Optional    |
| `POSTGRES_EXT_PORT`          | Host loopback port mapped to PostgreSQL for SSH-tunneled admin access (e.g., `5432`) | Optional    |
| `DB_ROOT_PASSWORD`           | Password for the `postgres` superuser (temporary environment variable export)        | Conditional |
| `STG_DB_URL`                 | Staging datasource URL                                                               | Yes         |
| `STG_DB_USERNAME`            | Staging database user name                                                           | Yes         |
| `STG_DB_SECRET`              | Staging database password                                                            | Yes         |
| `PRD_DB_URL`                 | Production datasource URL                                                            | Yes         |
| `PRD_DB_USERNAME`            | Production database user name                                                        | Yes         |
| `PRD_DB_SECRET`              | Production database password                                                         | Yes         |
| `STG_CORS_ALLOWED_ORIGINS`   | Allowed CORS origins for staging (e.g., `https://stg.example.com`)                   | Yes         |
| `PRD_CORS_ALLOWED_ORIGINS`   | Allowed CORS origins for production (e.g., `https://example.com`)                    | Yes         |
| `KOFI_USER_ID`               | Ko-fi user ID for the donation button                                                | Optional    |
| `FACEBOOK_PAGE_ID`           | Facebook Page ID for Open Graph meta tags                                            | Optional    |
| `TWITTER_SITE`               | Twitter/X site handle for Twitter Card meta tags                                     | Optional    |
| `GOOGLE_ADSENSE_ID`          | Google AdSense publisher ID for site verification                                    | Optional    |
| `KIT_API_KEY`                | Kit.com API key. Obtain from Kit.com → Settings → Developer Settings                 | Optional    |
| `KIT_FORM_ID_EN`             | Kit.com form ID for the English newsletter subscription form                         | Optional    |
| `KIT_FORM_ID_PT`             | Kit.com form ID for the Portuguese newsletter subscription form                      | Optional    |
| `FIRST_OWNER`                | Name for the initial account initialization                                          | Conditional |
| `FIRST_HASH`                 | Bcrypt hash for the initial account initialization (temporary export)                | Conditional |

`Conditional` means the variable is required only for specific workflows:

- `DB_ROOT_PASSWORD`: required when PostgreSQL initializes from an empty data directory
  (first deployment or volume recreation)
- `FIRST_OWNER` and `FIRST_HASH`: required only when bootstrapping the first tracker account

The user ID of the created `endurancetrio` user is obtained with the following command:

```shell
id -u endurancetrio
```

The group ID of the created `endurancetrio` user is obtained with the following command:

```shell
id -g endurancetrio
```

Open the `.env` file with the [nano text editor](https://www.nano-editor.org/)
and set the values for required and persistent environment variables. For variables documented as
temporary environment variable exports, provide them only during the relevant initialization flow.
After setting the persistent values, save the file with the command `CTRL + O` and then close the
editor with the command `CTRL + X`.

Given the sensitive nature of the variable `FIRST_HASH`, its value should be provided as a temporary
environment variable rather than persisted in the `.env` file to reduce attack surface.

For the same reason, `DB_ROOT_PASSWORD` can also be provided as a temporary environment variable
instead of being persisted in the `.env` file. This is safe as long as the value is stored in a
password manager and can be provided again whenever PostgreSQL is initialized from an empty data
directory (first deployment or volume recreation).

> **Security Note**
>
> Refer to the [API Key Management](./development.md#api-key-management) section for details
> on generating the `FIRST_HASH`.

## PostgreSQL Setup

The PostgreSQL container is automatically initialized on first startup by the `init-db.sh`
script mounted at `/docker-entrypoint-initdb.d/`. This script:

1. Creates the `prd_endurancetrio_community` database
2. Creates the `stg_endurancetrio_community` database
3. Creates the staging and production database users with their respective passwords
4. Grants all privileges on each database to its corresponding user
5. Creates the `endurancetrio_hub` schema in each database
6. Installs the PostgreSQL `pg_trgm` extension in the `endurancetrio_hub` schema

The `init-db.sh` script reads the `STG_DB_USERNAME`, `STG_DB_SECRET`, `PRD_DB_USERNAME`
and `PRD_DB_SECRET` variables from the container environment (passed via docker-compose).

> **Note:** Re-initialisation only happens if the PostgreSQL data directory inside the container is
> empty. The bind mount at `/opt/endurancetrio-community/db/` is mounted at `/var/lib/postgresql`
> inside the container. PostgreSQL 18+ stores data in a major-version-specific subdirectory
> (e.g., `/var/lib/postgresql/data/18/`). The init script is not executed again once data exists.

### Enabling `pg_trgm` on an existing deployment

The athlete directory migration uses PostgreSQL's `pg_trgm` extension for accent-folded search
indexes. Fresh databases receive the extension automatically from `init-db.sh`. Existing databases
must be prepared once because PostgreSQL initialization scripts are not rerun when the data directory
already exists.

Run the following commands as the PostgreSQL administrator before deploying the application version
that contains the athlete directory search migration:

```shell
docker compose -p endurancetrio-community exec postgres psql \
  --username postgres \
  --dbname stg_endurancetrio_community \
  --command 'CREATE EXTENSION IF NOT EXISTS pg_trgm WITH SCHEMA endurancetrio_hub;'

docker compose -p endurancetrio-community exec postgres psql \
  --username postgres \
  --dbname prd_endurancetrio_community \
  --command 'CREATE EXTENSION IF NOT EXISTS pg_trgm WITH SCHEMA endurancetrio_hub;'
```

Verify either database with:

```shell
docker compose -p endurancetrio-community exec postgres psql \
  --username postgres \
  --dbname stg_endurancetrio_community \
  --command "SELECT extname, extnamespace::regnamespace FROM pg_extension WHERE extname = 'pg_trgm';"
```

The result should show `pg_trgm` in `endurancetrio_hub`. Repeat the verification for the production
database when applicable.

If an application container has already failed to start with `permission denied to create extension
\"pg_trgm\"`, run the commands above and restart the affected service. Flyway rolled back the failed
migration and will retry it on startup. Granting database-level `CREATE` to the application user is
an alternative:

```sql
GRANT CREATE ON DATABASE {DATABASE_NAME} TO {APPLICATION_USERNAME};
```

### Upgrading from a previous PostgreSQL deployment

If the PostgreSQL container fails to start with an error about incompatible data directory format
(PostgreSQL 18+ image with data from an older deployment), migrate the existing data to the new
directory layout:

```shell
docker compose -p endurancetrio-community down postgres

# Move existing data into a version-specific subdirectory
cd /opt/endurancetrio-community/db
sudo mkdir -p data/18
sudo mv $(ls -A | grep -v data) data/18/
```

Then restart the container with the updated configuration:

```shell
docker compose -p endurancetrio-community up -d postgres
```

> **Note:** For a fresh deployment (no data to preserve), clear the `db/` directory before starting:
>
> ```shell
> sudo rm -rf /opt/endurancetrio-community/db/*
> ```

The PostgreSQL service is mapped to the host loopback interface only (`127.0.0.1`) using
`POSTGRES_EXT_PORT` (default `5432`). This allows local tools on the server, and remote tools via
SSH tunnel, to connect without exposing PostgreSQL to the public internet.

### DBeaver access via SSH tunnel

The deployment server must allow SSH TCP forwarding for tunneling to work. Verify that
`AllowTcpForwarding` is set to `yes` in `/etc/ssh/sshd_config` on the server. If it is set to `no`,
update the setting and restart the SSH service:

```shell
sudo sed -i 's/^AllowTcpForwarding no/AllowTcpForwarding yes/' /etc/ssh/sshd_config
sudo systemctl restart sshd
```

When using DBeaver from your local machine, configure an SSH tunnel to the server and connect
through loopback:

- **SSH Host**: your deployment server
- **SSH User**: your server user
- **Database Host**: `127.0.0.1`
- **Database Port**: value configured in `POSTGRES_EXT_PORT` (or `5432` if unset)
- **Database Name**: `stg_endurancetrio_community` or `prd_endurancetrio_community`
- **Username/Password**: the corresponding database user credentials from `.env`

## Application Deployment

### 1. Start the database first

```shell
docker compose -p endurancetrio-community up -d postgres
```

The output of the above command should show that PostgreSQL container was deployed with success.
For a second confirmation, check the output of the following command:

```shell
docker ps
```

Check the PostgreSQL logs to confirm that the health check has passed:

```shell
docker logs endurancetrio-postgres
```

### 2. Deploy the staging application

After confirming that the database is up and healthy, deploy the staging application
with the following command:

```shell
docker compose -p endurancetrio-community up -d stg-endurancetrio-community
```

The output of the above command should show that the staging **EnduranceTrio** application was
deployed with success. For a second confirmation, follow the instructions presented in the below
[verification](#verification) section.

### 3. Deploy the production application

After confirming that the database is up and healthy, deploy the production application
with the following command:

```shell
docker compose -p endurancetrio-community up -d prd-endurancetrio-community
```

The output of the above command should show that the **production** EnduranceTrio application was
deployed with success. For a second confirmation, follow the instructions presented in the below
[verification](#verification) section.

### 4. Deploy both at once

After confirming that the database is up and healthy, deploy the staging and the production
application with the following command:

```shell
docker compose -p endurancetrio-community up -d
```

The output of the above command should show that the staging and production **EnduranceTrio**
applications were deployed with success. For a second confirmation, follow the instructions
presented in the below [verification](#verification) section.

### Updating a specific environment

To deploy a new version, update the relevant variable in `.env` and restart the service:

When deploying the athlete directory search migration to an existing database, first follow
[Enabling `pg_trgm` on an existing deployment](#enabling-pg_trgm-on-an-existing-deployment).

**Staging:**

```shell
# Edit .env, update STG_VERSION
docker compose -p endurancetrio-community up -d stg-endurancetrio-community
```

**Production:**

```shell
# Edit .env, update PRD_VERSION
docker compose -p endurancetrio-community up -d prd-endurancetrio-community
```

### Verification

After deployment, verify that the containers are running:

```shell
docker ps
```

Check the application logs:

```shell
docker logs stg-endurancetrio-community
docker logs prd-endurancetrio-community
```

Test the health endpoints:

```shell
curl -f http://localhost:<STG_ENDURANCETRIO_EXT_PORT>/
curl -f http://localhost:<PRD_ENDURANCETRIO_EXT_PORT>/
```

### Accessing a container shell

The application images are based on Alpine Linux, so an interactive shell is available as
`/bin/sh` (Bash is not installed). Run the commands from the deployment directory
(`/opt/endurancetrio-community/`), where `docker-compose.yaml` lives.

**Staging:**

```shell
docker exec -it stg-endurancetrio-community /bin/sh
```

**Production:**

```shell
docker exec -it prd-endurancetrio-community /bin/sh
```

The PostgreSQL container can be accessed the same way:

```shell
docker exec -it endurancetrio-postgres /bin/sh
```

Or directly with `psql`:

```shell
docker exec -it endurancetrio-postgres psql --username <DB_USERNAME> --dbname <DB_NAME>
```

### Taking staging offline

When the staging environment is not needed, stop its container. Users visiting the staging
subdomain will see a static "offline" page served by Apache (see
[Staging offline fallback](#staging-offline-fallback)).

```shell
docker compose -p endurancetrio-community stop stg-endurancetrio-community
```

To bring it back:

```shell
docker compose -p endurancetrio-community up -d stg-endurancetrio-community
```

### Helper script

To copy the deployment helper script from the GitHub repository to the deployment server, execute
the following commands on the server:

```shell
sudo wget -O /opt/endurancetrio-community/run-deployment.sh \
  https://raw.githubusercontent.com/EnduranceCode/endurancetrio-community/refs/heads/master/docker/deployment/run-deployment.sh
sudo chmod +x /opt/endurancetrio-community/run-deployment.sh
```

The script requires `lnav`; see [Log analysis with lnav](#log-analysis-with-lnav) for
installation instructions. It requires `--env` with `STG`, `PRD` or `all` (there is no default).
It runs `docker compose -p endurancetrio-community -f /opt/endurancetrio-community/docker-compose.yaml up -d`
for the selected environment and then follows its container logs in `lnav`. Run it from any
working directory:

```shell
/opt/endurancetrio-community/run-deployment.sh --env STG
/opt/endurancetrio-community/run-deployment.sh --env PRD
/opt/endurancetrio-community/run-deployment.sh --env all
```

`--env STG` deploys `stg-endurancetrio-community`, `--env PRD` deploys
`prd-endurancetrio-community`, and `--env all` deploys all services. The matching container logs
are followed in `lnav`. After a successful deployment, logs stream in `lnav`. Press `q` to leave
the log view; the containers keep running detached. Use `--help` to see the script options.

## Reverse Proxy Setup

### Enable Apache modules

To ensure that the necessary [Apache Server](https://httpd.apache.org/) modules for reverse
proxying are enabled, execute the following commands:

```shell
sudo a2enmod proxy
sudo a2enmod proxy_http
sudo a2enmod headers
sudo a2enmod rewrite
sudo a2enmod alias

# Optional: only if using ModSecurity/OWASP CRS (JavaDocs exception and FCCDCF exception)
sudo a2enmod security2

sudo systemctl reload apache2
```

### Create DNS records

After creating the necessary [DNS Records](https://docs.digitalocean.com/products/networking/dns/),
create an Apache Virtual Host configuration file. This repository includes a template that sets
the following redirects:

| Domain and Subdomains                                      | Target                                                         | Purpose                    |
|------------------------------------------------------------|----------------------------------------------------------------|----------------------------|
| `www.{SECOND_LEVEL_DOMAIN_SLD}.{TOP_LEVEL_DOMAIN_TLD}`     | `localhost:<PRD_ENDURANCETRIO_EXT_PORT>/`                      | Redirects to naked domain  |
| `{SECOND_LEVEL_DOMAIN_SLD}.{TOP_LEVEL_DOMAIN_TLD}`         | `localhost:<PRD_ENDURANCETRIO_EXT_PORT>/`                      | Production web application |
| `api.{SECOND_LEVEL_DOMAIN_SLD}.{TOP_LEVEL_DOMAIN_TLD}`     | `localhost:<PRD_ENDURANCETRIO_EXT_PORT>/api/`                  | Production API             |
| `docs.{SECOND_LEVEL_DOMAIN_SLD}.{TOP_LEVEL_DOMAIN_TLD}`    | `/srv/www/endurancetrio-docs`                                  | JavaDoc static website     |
| `openapi.{SECOND_LEVEL_DOMAIN_SLD}.{TOP_LEVEL_DOMAIN_TLD}` | `localhost:<PRD_ENDURANCETRIO_EXT_PORT>/swagger-ui/index.html` | Swagger UI                 |
| `stg.{SECOND_LEVEL_DOMAIN_SLD}.{TOP_LEVEL_DOMAIN_TLD}`     | `localhost:<STG_ENDURANCETRIO_EXT_PORT>/`                      | Staging environment        |

The template also applies security response headers on every virtual host
(`X-Content-Type-Options: nosniff`, `Content-Security-Policy: frame-ancestors 'self'`) and sets
the `X-Robots-Tag` header (`index, follow` for the main domain and `noindex, nofollow` for the
`api` and `openapi` subdomains).

### Configure Apache virtual hosts

To use the [provided template](../apache/vhost-template.conf), execute the following command:

```shell
sudo wget -P /etc/apache2/sites-available/ \
  https://raw.githubusercontent.com/EnduranceCode/endurancetrio-community/refs/heads/master/apache/vhost-template.conf
```

Then, replace the placeholder in the below command as appropriate and execute it to rename the file.

```shell
sudo mv /etc/apache2/sites-available/vhost-template.conf \
        /etc/apache2/sites-available/{SECOND_LEVEL_DOMAIN_SLD}.conf
```

> **Placeholder Definition**
>
> + **{SECOND_LEVEL_DOMAIN_SLD}** : The [Second-level domain](https://en.wikipedia.org/wiki/Second-level_domain) (e.g., 'example' in example.com)

Customize the Virtual Host configuration file downloaded with the previous command, using
[nano text editor](https://www.nano-editor.org/), and replace the included placeholders
as described in the following table:

| Placeholder                  | Description                                                |
|------------------------------|------------------------------------------------------------|
| <SECOND_LEVEL_DOMAIN_SLD>    | Domain name (e.g., 'example' in example.com)               |
| <TOP_LEVEL_DOMAIN_TLD>       | Top-level domain (e.g., 'com', 'org', 'net')               |
| <SERVER_ADMIN_EMAIL>         | Administrator email for server notifications               |
| <STG_ENDURANCETRIO_EXT_PORT> | External port where the staging app runs (e.g., 8081)      |
| <PRD_ENDURANCETRIO_EXT_PORT> | External port where the production app runs (e.g., 8080)   |

#### Staging Basic Authentication

The staging environment is protected with Apache HTTP Basic Authentication. Credentials are stored
in `/etc/apache2/.htpasswd-staging` and managed with the `htpasswd` utility.

If `htpasswd` is not available on the server, install it with the following command:

```shell
sudo apt update && sudo apt install apache2-utils
```

Create the first user with the following command. The `-c` flag creates the file and should be
used only when the file does not exist yet. The command will prompt you to enter and confirm the
password.

```shell
sudo htpasswd -c /etc/apache2/.htpasswd-staging {USERNAME}
```

> **Placeholder Definition**
>
> + **{USERNAME}** : The username to be granted access to the staging environment

To add additional users without overwriting the file, execute the following command (without `-c`):

```shell
sudo htpasswd /etc/apache2/.htpasswd-staging {USERNAME}
```

To update the password of an existing user, execute the same command with the existing username:

```shell
sudo htpasswd /etc/apache2/.htpasswd-staging {USERNAME}
```

To remove a user and revoke access:

```shell
sudo htpasswd -D /etc/apache2/.htpasswd-staging {USERNAME}
```

Secure the file:

```shell
sudo chown www-data:www-data /etc/apache2/.htpasswd-staging
sudo chmod 640 /etc/apache2/.htpasswd-staging
```

> **Security Note**
>
> Use strong, unique passwords for all staging users and keep them in a password manager. Since
> Basic Authentication sends credentials in every request, ensure SSL/TLS is enabled as described
> in the [SSL Certificate](#ssl-certificate) section.

#### Staging offline fallback

Create the static page that will be shown when the staging container is stopped:

```shell
sudo mkdir -p /srv/www/endurancetrio
sudo wget -P /srv/www/endurancetrio \
  https://raw.githubusercontent.com/EnduranceCode/endurancetrio-community/refs/heads/master/apache/index.html
```

To take staging offline:

```shell
docker compose -p endurancetrio-community stop stg-endurancetrio-community
```

Apache will automatically serve the static offline page (502 Bad Gateway when the container
is stopped, 503 Service Unavailable during a restart, 504 Gateway Timeout if the container
takes too long to respond). To bring it back:

```shell
docker compose -p endurancetrio-community up -d stg-endurancetrio-community
```

#### ModSecurity false positive: `FCCDCF` consent cookie

When ModSecurity and the OWASP Core Rule Set (CRS) are enabled, the Google Funding Choices consent
cookie `FCCDCF` (written by AdSense consent management) can be blocked with `403 Forbidden` by
Apache before the request reaches the application. Its JSON-shaped value matches CRS rule `942550`
(JSON-based SQL injection, CRITICAL, 5 points), which reaches the default inbound anomaly threshold
and triggers rule `949110`.

The [provided template](../apache/vhost-template.conf) contains the exception in two HTTP
VirtualHost blocks: the main domain and the staging subdomain. Each block excludes only the `FCCDCF`
cookie from rule `942550`; every other cookie, query parameter, header and body field remains
inspected, and no rule is removed:

| Host                                                             | VirtualHost          | Rule ID   |
|------------------------------------------------------------------|----------------------|-----------|
| `{SECOND_LEVEL_DOMAIN_SLD}.{TOP_LEVEL_DOMAIN_TLD}` (main domain) | `<VirtualHost *:80>` | `1000001` |
| `stg.{SECOND_LEVEL_DOMAIN_SLD}.{TOP_LEVEL_DOMAIN_TLD}` (staging) | `<VirtualHost *:80>` | `1000002` |

```apache
<IfModule mod_security2.c>
    SecRule REQUEST_COOKIES:FCCDCF "@rx ." \
        "id:1000001,phase:1,pass,nolog,\
        ctl:ruleRemoveTargetById=942550;REQUEST_COOKIES:FCCDCF"
</IfModule>
```

The staging block is the same except for the rule ID (`1000002`). Each ID must be unique across the
whole Apache configuration; a duplicate ID makes `apachectl configtest` fail.

The exception uses a runtime `ctl` action instead of `SecRuleUpdateTargetById` because ModSecurity 2
applies `SecRuleUpdateTargetById` before the virtual host contexts are merged, which can make
`apachectl configtest` fail when the rule is not loaded in the same context. The `ctl` form is
evaluated per request, so it works inside a virtual host and does not depend on CRS being loaded at
configuration time. Both IDs are in the local range (`1000000`–`1999999`).

Certbot copies each HTTP VirtualHost block into `{SECOND_LEVEL_DOMAIN_SLD}-le-ssl.conf`, so both
exceptions are active on HTTPS. Verify them as described in
[Post-Certbot verification](#post-certbot-verification).

Staging is protected by Basic Authentication. Verify the staging exception with valid credentials;
without them Apache returns a `401` challenge and the result says nothing about the WAF.

Servers deployed before this exception was added to the template must add both blocks manually to
their HTTPS VirtualHosts, as described in [Post-Certbot verification](#post-certbot-verification).

#### JavaDoc document root

Prepare the directory for the JavaDoc static site (content uploaded later):

```shell
sudo mkdir -p /srv/www/endurancetrio-docs
```

### Activate the configuration

```shell
sudo a2ensite {SECOND_LEVEL_DOMAIN_SLD}.conf
sudo apachectl configtest
sudo systemctl reload apache2
```

> **Placeholder Definition**
>
> + **{SECOND_LEVEL_DOMAIN_SLD}** : The [*Second-level domain*](https://en.wikipedia.org/wiki/Second-level_domain) (e.g., 'example' in example.com)

If the domain of the Virtual Host created with the previous procedure has already its DNS Records
pointing to the server's IP address, enter the below URL into a browser’s address bar to test
the new local Virtual Host.

```text
http://{SECOND_LEVEL_DOMAIN_SLD}.{TOP_LEVEL_DOMAIN_TLD}
```

> **Placeholder Definition**
>
> + **{SECOND_LEVEL_DOMAIN_SLD}** : The [*Second-level domain*](https://en.wikipedia.org/wiki/Second-level_domain) (e.g., 'example' in example.com)
> + **{TOP_LEVEL_DOMAIN_TLD}**    : The [TLD](https://en.wikipedia.org/wiki/Top-level_domain) (e.g., 'com', 'org', 'net')

## SSL Certificate

If [Certbot](https://certbot.eff.org/instructions?ws=apache&os=ubuntufocal) isn't yet installed
on you server, install it and set the SSL certificate for the **EnduranceTrio** application
instance domain (or a subdomain) following the [instructions available here](https://github.com/EnduranceCode/server-setup-guide/blob/master/03-01-apache-server-management.md#312-apache--secure-apache-with-lets-encrypt).
If you already have SSL Certificates installed on your server with
[Certbot](https://certbot.eff.org/instructions?ws=apache&os=ubuntufocal), you can expand it
to include the new domain, or you can create a separate certificate for the new domain.

Before expanding an existing certificate, check which domains/subdomains are already covered by
the certificate lineage:

```shell
sudo certbot certificates
```

In the output, locate the certificate name that matches `{EXISTING_DOMAIN}` and review the
`Domains:` list.

Then, execute the expand command:

```shell
sudo certbot --apache --cert-name {EXISTING_DOMAIN} \
  --expand \
  -d {EXISTING_DOMAIN} \
  -d {SECOND_LEVEL_DOMAIN_SLD}.{TOP_LEVEL_DOMAIN_TLD} \
  -d www.{SECOND_LEVEL_DOMAIN_SLD}.{TOP_LEVEL_DOMAIN_TLD} \
  -d api.{SECOND_LEVEL_DOMAIN_SLD}.{TOP_LEVEL_DOMAIN_TLD} \
  -d openapi.{SECOND_LEVEL_DOMAIN_SLD}.{TOP_LEVEL_DOMAIN_TLD} \
  -d docs.{SECOND_LEVEL_DOMAIN_SLD}.{TOP_LEVEL_DOMAIN_TLD} \
  -d stg.{SECOND_LEVEL_DOMAIN_SLD}.{TOP_LEVEL_DOMAIN_TLD}
```

**Important:** The `--expand` flag **replaces** the entire domain list on the certificate. You
MUST include ALL domains and subdomains (both existing and new) in the command. It is not
possible to expand the certificate by providing only the new subdomains.

> **Placeholder Definition**
>
> + **{EXISTING_DOMAIN}** : The existing domain (or subdomain) that already has a SSL certificate
> + **{SECOND_LEVEL_DOMAIN_SLD}** : The [Second-level domain](https://en.wikipedia.org/wiki/Second-level_domain) (e.g., 'example' in example.com)
> + **{TOP_LEVEL_DOMAIN_TLD}**    : The [TLD](https://en.wikipedia.org/wiki/Top-level_domain) (e.g., 'com', 'org', 'net')

> **Warning — Certbot ServerAlias behavior**
>
> Certbot's `--apache` plugin may add new subdomains as `ServerAlias` to an existing SSL
> VirtualHost instead of creating a dedicated `<VirtualHost *:443>` block. This happens because
> Certbot reuses existing SSL VirtualHosts when it finds a new subdomain that wasn't there
> before. If the subdomain needs its own configuration (e.g., staging with Basic Auth and
> reverse proxy), it MUST have a dedicated VirtualHost block. The
> [Post-Certbot verification](#post-certbot-verification) section covers how to detect and
> fix this.

Otherwise, to create a separate certificate for the new domain (or subdomain), execute the following
command:

```shell
sudo certbot --apache -d {DOMAIN} -d www.{DOMAIN} -d api.{DOMAIN} -d openapi.{DOMAIN} -d docs.{DOMAIN} -d stg.{DOMAIN}
```

> **Placeholder Definition**
>
> + **{DOMAIN}** : The domain (or subdomain) of the new SSL certificate

### Post-Certbot verification

[Certbot](https://certbot.eff.org/instructions?ws=apache&os=ubuntufocal) will modify the HTTP
configuration file (`{SECOND_LEVEL_DOMAIN_SLD}.conf`) and create/update the SSL configuration file
(`{SECOND_LEVEL_DOMAIN_SLD}-le-ssl.conf`). A thorough verification is required to ensure the SSL
VirtualHosts are correctly set up.

#### 1. Check the VirtualHost structure

Run the following command to list all VirtualHosts and their ServerName/ServerAlias assignments:

```shell
sudo apachectl -S
```

In the output, verify that each subdomain has its **own** entry on port 443 with the correct
`ServerName`. If a subdomain appears only as a `ServerAlias` of another VirtualHost (e.g.,
`stg.example.com` listed under `example.com:443` instead of having its own line),
it needs a dedicated VirtualHost block (see step 2).

> **Why this matters:** When a subdomain is only a `ServerAlias`, it inherits the entire
> configuration of the parent VirtualHost. For example, `stg.example.com` would serve the same
> content as `example.com` instead of being proxied to the staging application.

#### 2. Verify and fix the SSL configuration

Open the SSL configuration file:

```shell
sudo nano {SECOND_LEVEL_DOMAIN_SLD}-le-ssl.conf
```

Ensure that the VirtualHost blocks are properly separated and in the same order as in the
`{SECOND_LEVEL_DOMAIN_SLD}.conf` file.

**For each VirtualHost block, verify the following:**

##### VirtualHost port

Check that each `<VirtualHost>` directive uses port **443**, not port 80:

```apache
<VirtualHost *:443>        # correct
# <VirtualHost *:80>       # wrong — port 80 requests are handled by {SECOND_LEVEL_DOMAIN_SLD}.conf
```

Certbot may copy the HTTP VirtualHost template and leave the port unchanged, or you may be working
from a block that was pasted from the HTTP config without updating the port.

##### WWW redirect

Ensure the WWW to non-WWW redirect uses HTTPS instead of HTTP:

```text
Redirect permanent / https://{SECOND_LEVEL_DOMAIN_SLD}.{TOP_LEVEL_DOMAIN_TLD}/
```

##### All proxied subdomains (main domain, API, OpenAPI, staging)

Check that `ProxyPass` and `ProxyPassReverse` are present and point to the correct port
(refer to the [DNS records table](#create-dns-records) for target port and path):

```text
ProxyPass / http://localhost:<PORT>/
ProxyPassReverse / http://localhost:<PORT>/
```

Check that the `RequestHeader` directives use HTTPS values:

```text
RequestHeader set X-Forwarded-Proto "https"
RequestHeader set X-Forwarded-Port "443"
```

##### Staging subdomain specifically

In addition to the items above, verify that the following configuration is present:

- Basic Authentication (`AuthType Basic`, `AuthName`, `AuthUserFile`, `Require valid-user`)
- `X-Robots-Tag "noindex, nofollow"`
- Offline fallback (`ErrorDocument`, `Alias /index.html`)
- The `ProxyPass /index.html !` exclusion rule

##### ModSecurity exception (main domain and staging)

If ModSecurity is enabled, the main domain and staging SSL VirtualHosts must each contain the
`FCCDCF` exception described in
[ModSecurity false positive:
`FCCDCF` consent cookie](#modsecurity-false-positive-fccdcf-consent-cookie).
Check that both rule IDs are present, exactly once each:

```shell
sudo grep -n "id:1000001\|id:1000002" /etc/apache2/sites-available/{SECOND_LEVEL_DOMAIN_SLD}-le-ssl.conf
```

The output should show one line for `1000001` (main domain) and one for `1000002` (staging). Two
lines with the same ID mean the block was added twice, which makes `apachectl configtest` fail.

##### VirtualHost structure

A correctly configured SSL VirtualHost block for the `stg` subdomain looks like this:

```apache
<IfModule mod_ssl.c>
<VirtualHost *:443>
    ServerName stg.<SECOND_LEVEL_DOMAIN_SLD>.<TOP_LEVEL_DOMAIN_TLD>

    ServerAdmin <SERVER_ADMIN_EMAIL>

    ProxyRequests Off
    ProxyPreserveHost On

    # Connection Settings
    KeepAlive On
    KeepAliveTimeout 5
    MaxKeepAliveRequests 100
    Timeout 300

    # Apache HTTP Basic Authentication
    <Location />
        AuthType Basic
        AuthName "Staging Environment — Authorised Access Only"
        AuthUserFile /etc/apache2/.htpasswd-staging
        Require valid-user
    </Location>

    <Location /index.html>
        Require all granted
    </Location>

    # Disallow search engine crawling
    <IfModule mod_headers.c>
        Header always set X-Robots-Tag "noindex, nofollow"
    </IfModule>

    # Offline fallback page
    ErrorDocument 502 /index.html
    ErrorDocument 503 /index.html
    ErrorDocument 504 /index.html
    Alias /index.html /srv/www/endurancetrio/index.html
    <Directory /srv/www/endurancetrio>
        Require all granted
    </Directory>

    ProxyPass /index.html !
    ProxyPass / http://localhost:<STG_ENDURANCETRIO_EXT_PORT>/
    ProxyPassReverse / http://localhost:<STG_ENDURANCETRIO_EXT_PORT>/

    RequestHeader set X-Forwarded-Proto "https"
    RequestHeader set X-Forwarded-Port "443"

    # Optional: only if using ModSecurity/OWASP CRS
    <IfModule mod_security2.c>
        SecRule REQUEST_COOKIES:FCCDCF "@rx ." \
            "id:1000002,phase:1,pass,nolog,\
            ctl:ruleRemoveTargetById=942550;REQUEST_COOKIES:FCCDCF"
    </IfModule>

    ErrorLog ${APACHE_LOG_DIR}/stg_<SECOND_LEVEL_DOMAIN_SLD>_error.log
    CustomLog ${APACHE_LOG_DIR}/stg_<SECOND_LEVEL_DOMAIN_SLD>_access.log combined

    SSLCertificateFile /etc/letsencrypt/live/{SECOND_LEVEL_DOMAIN_SLD}.{TOP_LEVEL_DOMAIN_TLD}/fullchain.pem
    SSLCertificateKeyFile /etc/letsencrypt/live/{SECOND_LEVEL_DOMAIN_SLD}.{TOP_LEVEL_DOMAIN_TLD}/privkey.pem
    Include /etc/letsencrypt/options-ssl-apache.conf
</VirtualHost>
</IfModule>
```

##### If a subdomain was added as ServerAlias

If step 1 revealed that a subdomain is listed as `ServerAlias` instead of having its own
`<VirtualHost *:443>` block:

1. Copy the entire main VirtualHost block and paste it as a new VirtualHost
2. Change the `ServerName` to the subdomain (e.g., `stg.example.com`)
3. Remove the `ServerAlias` line from the original VirtualHost
4. Adjust the configuration inside the new VirtualHost for the subdomain's purpose (e.g., add proxy
   configuration for staging)
5. Ensure `RequestHeader` values are set to `https`/`443`
6. Ensure the `SSLCertificateFile` and `SSLCertificateKeyFile` paths are correct

#### 3. Check the HTTP configuration

After Certbot modifies the HTTP config file (`{SECOND_LEVEL_DOMAIN_SLD}.conf`), open it:

```shell
sudo nano {SECOND_LEVEL_DOMAIN_SLD}.conf
```

Within the file, to improve the readability, start by setting a proper indentation on the lines
added by **Certbot**.

For each static VirtualHost that now has an HTTPS redirect, delete the following sections/lines:

```apache
DocumentRoot /srv/www/<EVENTUAL_PREFIX>.{SECOND_LEVEL_DOMAIN_SLD}

# Directory configuration
<Directory /srv/www/<EVENTUAL_PREFIX>.{SECOND_LEVEL_DOMAIN_SLD}>
    Options -Indexes -MultiViews
    AllowOverride None
    Require all granted
</Directory>

<IfModule mod_security2.c>
    <Location "/">
        SecRuleRemoveById 952110
    </Location>
</IfModule>

<IfModule mod_headers.c>
    Header always set X-Content-Type-Options "nosniff"
    Header always set X-Frame-Options "SAMEORIGIN"
    Header always set X-Robots-Tag "index, follow"
</IfModule>

CustomLog ${APACHE_LOG_DIR}/<EVENTUAL_PREFIX>.{SECOND_LEVEL_DOMAIN_SLD}_access.log combined
```

Also, within the same file, and on the Reverse Proxy section of the Virtual Host, delete the
following sections/lines:

```apache
ProxyRequests Off

# Connection Settings
KeepAlive On
KeepAliveTimeout 5
MaxKeepAliveRequests 100
Timeout 300

# Forwarding configuration
ProxyPreserveHost On
ProxyPass / http://localhost:{APP_PORT}/
ProxyPassReverse / http://localhost:{APP_PORT}/

# Headers configuration
RequestHeader set X-Forwarded-Proto "http"
RequestHeader set X-Forwarded-Port "80"

<IfModule mod_headers.c>
    Header always set X-Robots-Tag "index, follow"
</IfModule>

CustomLog ${APACHE_LOG_DIR}/<EVENTUAL_PREFIX>._access.log combined
```

The `<IfModule mod_security2.c>` block with the `FCCDCF` exception
(`SecRule REQUEST_COOKIES:FCCDCF`) is not part of the lists above. Keep it in the main domain block:
it only affects requests that carry the `FCCDCF` cookie, and it is harmless in the HTTP block after
the HTTPS redirect is in place.

Example of a **clean** redirect:

```apache
RewriteEngine on
RewriteCond %{SERVER_NAME} =stg.<SECOND_LEVEL_DOMAIN_SLD>.<TOP_LEVEL_DOMAIN_TLD>
RewriteRule ^ https://%{SERVER_NAME}%{REQUEST_URI} [END,NE,R=permanent]
```

Example of a **broken** redirect (remove the `[OR]` line):

```apache
RewriteEngine on
RewriteCond %{SERVER_NAME} =stg.<SECOND_LEVEL_DOMAIN_SLD>.<TOP_LEVEL_DOMAIN_TLD> [OR]
RewriteCond %{SERVER_NAME} =<SECOND_LEVEL_DOMAIN_SLD>.<TOP_LEVEL_DOMAIN_TLD>
RewriteRule ^ https://%{SERVER_NAME}%{REQUEST_URI} [END,NE,R=permanent]
```

After cleanup, all HTTP VirtualHosts with SSL redirects should look like this:

```apache
<VirtualHost *:80>
    ServerName stg.<SECOND_LEVEL_DOMAIN_SLD>.<TOP_LEVEL_DOMAIN_TLD>

    ServerAdmin <SERVER_ADMIN_EMAIL>

    RewriteEngine on
    RewriteCond %{SERVER_NAME} =stg.<SECOND_LEVEL_DOMAIN_SLD>.<TOP_LEVEL_DOMAIN_TLD>
    RewriteRule ^ https://%{SERVER_NAME}%{REQUEST_URI} [END,NE,R=permanent]

    ErrorLog ${APACHE_LOG_DIR}/stg_<SECOND_LEVEL_DOMAIN_SLD>_error.log
</VirtualHost>
```

All proxy, auth, and security configuration has moved to the SSL VirtualHost.

#### 4. Validate and reload

```shell
sudo apachectl configtest
sudo systemctl restart apache2
```

[SSL Labs Server Test](https://www.ssllabs.com/ssltest/) can be used to verify the certificate's
grade and obtain detailed information about it, from the perspective of an external service.

To test if the [Certbot](https://certbot.eff.org/instructions?ws=apache&os=ubuntufocal) renewal
script includes the new domain (or subdomain), execute the following command:

```shell
sudo certbot renew --dry-run
```

### Adding a new subdomain to an existing deployment

When adding a new subdomain (e.g., `stg.example.com`) to a server that already has working
Apache VirtualHosts and an SSL certificate:

1. Add the new `<VirtualHost *:80>` block to `{SECOND_LEVEL_DOMAIN_SLD}.conf` (the HTTP config)
   by copying the relevant block from the [provided template](../apache/vhost-template.conf)
   and replacing the placeholders

2. Run Certbot to expand the existing certificate to include the new subdomain.
   **Important:** The `--expand` flag replaces the entire domain list — you MUST include ALL
   domains (existing and new):

   ```shell
   sudo certbot --apache --cert-name {EXISTING_DOMAIN} \
     --expand \
     -d {EXISTING_DOMAIN} \
     -d www.{SECOND_LEVEL_DOMAIN_SLD}.{TOP_LEVEL_DOMAIN_TLD} \
     -d api.{SECOND_LEVEL_DOMAIN_SLD}.{TOP_LEVEL_DOMAIN_TLD} \
     -d openapi.{SECOND_LEVEL_DOMAIN_SLD}.{TOP_LEVEL_DOMAIN_TLD} \
     -d docs.{SECOND_LEVEL_DOMAIN_SLD}.{TOP_LEVEL_DOMAIN_TLD} \
     -d stg.{SECOND_LEVEL_DOMAIN_SLD}.{TOP_LEVEL_DOMAIN_TLD}
   ```

3. Follow the [Post-Certbot verification](#post-certbot-verification) checklist to:
   - Verify the subdomain has its own `<VirtualHost *:443>` block (not just a `ServerAlias`)
   - Verify `ProxyPass`/`ProxyPassReverse` are present in the SSL VirtualHost
   - Verify custom configuration (Basic Auth, offline fallback, etc.) is present
   - Remove any stale `[OR]` conditions from redirect rules in the HTTP config

### Troubleshooting

#### Subdomain shows content from a different domain on HTTPS

**Symptom:** Visiting `https://stg.{SECOND_LEVEL_DOMAIN_SLD}.{TOP_LEVEL_DOMAIN_TLD}`
shows the content from `https://{SECOND_LEVEL_DOMAIN_SLD}.{TOP_LEVEL_DOMAIN_TLD}` instead of
the expected staging page. The browser URL still shows the staging subdomain.

**Diagnosis:** Run `sudo apachectl -S` and check the output. If the subdomain appears on port 443
only as a `ServerAlias` of another VirtualHost (e.g., `stg.example.com` listed under
`example.com:443`), there is no dedicated VirtualHost handling requests for it. Apache falls back
to the first matching VirtualHost, which serves the wrong content.

**Cause:** During `certbot --expand`, Certbot's `--apache` plugin added the new subdomain as a
`ServerAlias` to an existing SSL VirtualHost instead of creating a dedicated one.

**Fix:**
1. Open the SSL config file: `sudo nano {SECOND_LEVEL_DOMAIN_SLD}-le-ssl.conf`
2. Create a new `<VirtualHost *:443>` block for the subdomain (see the reference template in
   the [Post-Certbot verification](#2-verify-and-fix-the-ssl-configuration) section)
3. Remove the `ServerAlias` line from the original VirtualHost
4. Run `sudo apachectl configtest && sudo systemctl restart apache2`

#### Staging shows the Apache offline page when the container is running

**Symptom:** The staging offline fallback page is displayed even though the staging container is up.

**Diagnosis:** Verify the container is running (`docker ps`), then check if
`ProxyPass / http://localhost:<STG_ENDURANCETRIO_EXT_PORT>/` exists in the staging SSL VirtualHost.
If missing, Certbot may have stripped it during the expand process.

**Fix:** Add the missing `ProxyPass` and `ProxyPassReverse` directives to the staging
`<VirtualHost *:443>` block in the SSL config file.

#### Main domain returns a plain Apache 403 for one browser only

**Symptom:** One browser profile gets an Apache `403 Forbidden` page on every page of the main
domain, while other browsers, incognito windows, or other devices work. The application logs show no
entry for the blocked requests.

**Diagnosis:** The block comes from ModSecurity, not the application. Check the ModSecurity audit
log
while reproducing the request:

```shell
sudo tail -f /var/log/apache2/modsec_audit.log
```

If the audit log shows rule `942550` matching `REQUEST_COOKIES:FCCDCF` followed by rule `949110`,
the consent cookie is the cause. Clearing cookies is only a temporary workaround because the consent
platform can issue a matching value again.

**Fix:** Confirm the exception from
the [ModSecurity false positive section](#modsecurity-false-positive-fccdcf-consent-cookie)
is present in the main domain SSL VirtualHost, then validate and reload:

```shell
sudo apachectl configtest
sudo systemctl reload apache2
```

Do not remove rule `942550`, disable ModSecurity, or set `SecRuleEngine DetectionOnly` in production
to fix this symptom.

## JavaDoc Deployment

### Generate the JavaDoc site

On your development machine, from the project root:

```shell
./mvnw javadoc:aggregate
```

The static HTML site is generated at `target/reports/apidocs/`.

### Upload to the server

```shell
rsync -avz --delete target/reports/apidocs/ <user>@<server>:/tmp/apidocs/
```

The above command copies the files to the `/tmp/apidocs/` folder on the server and the `--delete`
flag ensures removed classes are reflected in the server.

To actually deploy the JavaDoc site, log into the server and use the
[`deploy-endurancetrio-javadoc-to-prod.sh`](../apache/scripts/deploy-endurancetrio-javadoc-to-prod.sh)
script, which automates the deployment of the JavaDoc website to the production environment.

Log into the server and if the script is not available on the server, download it, as well as its
companion
[`.env-prod-endurancetrio-javadoc`](../apache/scripts/.env-prod-endurancetrio-javadoc)
environment file, and make it executable:

```shell
wget -P ~/ https://raw.githubusercontent.com/EnduranceCode/endurancetrio-community/refs/heads/master/apache/scripts/.env-prod-endurancetrio-javadoc
wget -P ~/ https://raw.githubusercontent.com/EnduranceCode/endurancetrio-community/refs/heads/master/apache/scripts/deploy-endurancetrio-javadoc-to-prod.sh
chmod +x ~/deploy-endurancetrio-javadoc-to-prod.sh
```

Ensure that the values of the variables on `.env-prod-endurancetrio-javadoc` are correct and then
execute the script to deploy the JavaDoc site:

```shell
./deploy-endurancetrio-javadoc-to-prod.sh
```

The script performs the following steps:

1. Loads environment variables from the `.env-prod-endurancetrio-javadoc` file.
2. Validates the presence of required environment variables.
3. Creates a timestamped backup of the current production files.
4. Deploys files from the staging folder to the production folder.
5. Cleans up the staging folder after deployment.
6. Logs progress and errors for traceability.

### Update an existing deployment

Repeat both steps:

```shell
./mvnw javadoc:aggregate
rsync -avz --delete target/reports/apidocs/ <user>@<server>:/tmp/apidocs/
```

Then, on the server, execute the script to deploy the JavaDoc site:

```shell
./deploy-endurancetrio-javadoc-to-prod.sh
```

The docs are now accessible at `https://docs.{SECOND_LEVEL_DOMAIN_SLD}.{TOP_LEVEL_DOMAIN_TLD}/`.

## Monitoring

### JVM GC logs

GC logging is enabled by default in the entrypoint script. Logs are written to:

- Staging: `/opt/endurancetrio-community/logs/stg/gc.log`
- Production: `/opt/endurancetrio-community/logs/prd/gc.log`

The file is rotated automatically: up to 5 files of 10 MB each. Use these logs to investigate
GC pauses and memory pressure. For overall system CPU and memory usage, use `htop`.

### Real-time monitoring with htop

Use `htop` to check system CPU and memory usage in real time:

```shell
htop
```

This shows overall resource consumption but does not provide JVM-specific insight (heap breakdown,
GC pauses, etc.). For that, examine the GC logs.

### Optional: health monitoring

Because `/actuator` is restricted to internal access, external cron-based metrics collection
is not available. Use the root page for simple liveness checks instead:

```shell
*/5 * * * * endurancetrio \
  curl -s -o /dev/null -w "%{http_code}" http://localhost:<PRD_ENDURANCETRIO_EXT_PORT>/ \
  >> /opt/endurancetrio-community/logs/prd/health.log
```

Repeat for the staging port with a different output file.

### Log analysis with lnav

[lnav](https://lnav.org/) (The Logfile Navigator) is a terminal log viewer. It opens multiple files
and merges them into a single chronological view, follows files as they grow, searches and filters
across the loaded logs, and navigates by timestamp. On an Ubuntu/Debian server, install it with:

```shell
sudo apt update
sudo apt install lnav
```

Confirm the installation with:

```shell
lnav --version
```

#### Log sources

The following logs are available on the deployment server:

| Source                 | Location on the server                                                                                                            | Notes                                                                                                              |
|------------------------|-----------------------------------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------|
| Application file log   | `/opt/endurancetrio-community/logs/{prd,stg}/endurancetrio-community.log`                                                        | Primary historical log written by the prod/dev profiles. Rotated with `max-file-size: 5MB`, `max-history: 20`.     |
| JVM GC log             | `/opt/endurancetrio-community/logs/{prd,stg}/gc.log`                                                                             | Written by the container entrypoint; rotated up to 5 files of 10 MB. See [JVM GC logs](#jvm-gc-logs).              |
| Container console      | `docker logs prd-endurancetrio-community` or `docker logs stg-endurancetrio-community`                                            | Container stdout/stderr (use `-f` to follow). Secondary live view; its format is not guaranteed to match the file. |
| Apache `docs` vhost    | `${APACHE_LOG_DIR}/docs_<SECOND_LEVEL_DOMAIN_SLD>_access.log`, `${APACHE_LOG_DIR}/docs_<SECOND_LEVEL_DOMAIN_SLD>_error.log`       | Access and error logs for the `docs` subdomain (JavaDoc site).                                                     |
| Apache main vhost      | `${APACHE_LOG_DIR}/<SECOND_LEVEL_DOMAIN_SLD>_access.log`, `${APACHE_LOG_DIR}/<SECOND_LEVEL_DOMAIN_SLD>_error.log`                 | Access and error logs for the main domain.                                                                         |
| Apache `api` vhost     | `${APACHE_LOG_DIR}/api_<SECOND_LEVEL_DOMAIN_SLD>_access.log`, `${APACHE_LOG_DIR}/api_<SECOND_LEVEL_DOMAIN_SLD>_error.log`         | Access and error logs for the `api` subdomain.                                                                     |
| Apache `openapi` vhost | `${APACHE_LOG_DIR}/openapi_<SECOND_LEVEL_DOMAIN_SLD>_access.log`, `${APACHE_LOG_DIR}/openapi_<SECOND_LEVEL_DOMAIN_SLD>_error.log` | Access and error logs for the `openapi` subdomain.                                                                 |
| Apache `stg` vhost     | `${APACHE_LOG_DIR}/stg_<SECOND_LEVEL_DOMAIN_SLD>_access.log`, `${APACHE_LOG_DIR}/stg_<SECOND_LEVEL_DOMAIN_SLD>_error.log`         | Access and error logs for the `stg` subdomain (staging).                                                           |

On Ubuntu/Debian, `${APACHE_LOG_DIR}` defaults to `/var/log/apache2`, and
`<SECOND_LEVEL_DOMAIN_SLD>` is the second-level domain configured in
[the vhost template](../apache/vhost-template.conf) (for example, `example` for `example.com`).
The Apache log filenames are the ones defined by that template. The `www` vhost only redirects to
the main domain and writes no logs of its own.

#### Helper script

To copy the helper script from the GitHub repository to the deployment server, execute the
following commands on the server:

```shell
sudo wget -O /opt/endurancetrio-community/lnav-app-logs.sh \
  https://raw.githubusercontent.com/EnduranceCode/endurancetrio-community/refs/heads/master/docker/deployment/lnav-app-logs.sh
sudo chmod +x /opt/endurancetrio-community/lnav-app-logs.sh
```

`/opt/endurancetrio-community/lnav-app-logs.sh` starts `lnav` with the EnduranceTrio log paths,
so the commands below do not have to be typed manually. With no arguments it opens the production
(`prd`) EnduranceTrio log directory (application log, GC log and rotated files):

```shell
/opt/endurancetrio-community/lnav-app-logs.sh
```

Use `--env stg` to read the staging environment logs instead. `--env` accepts `stg` or `prd`, and
the default is `prd`:

```shell
/opt/endurancetrio-community/lnav-app-logs.sh --env stg
```

To also include the six Apache vhost logs for a domain, pass `--apache` with the
`<SECOND_LEVEL_DOMAIN_SLD>` value:

```shell
/opt/endurancetrio-community/lnav-app-logs.sh --apache <SECOND_LEVEL_DOMAIN_SLD>
/opt/endurancetrio-community/lnav-app-logs.sh --env stg --apache <SECOND_LEVEL_DOMAIN_SLD>
```

If the Apache logs are not readable, the script exits with a hint to rerun it with `sudo` (or as a
user in the `adm` group):

```shell
sudo /opt/endurancetrio-community/lnav-app-logs.sh --apache <SECOND_LEVEL_DOMAIN_SLD>
sudo /opt/endurancetrio-community/lnav-app-logs.sh --env stg --apache <SECOND_LEVEL_DOMAIN_SLD>
```

To follow the Docker console logs instead of opening log files, use `--console`. It runs
`docker logs -f prd-endurancetrio-community | lnav` by default, or
`docker logs -f stg-endurancetrio-community | lnav` with `--env stg`:

```shell
/opt/endurancetrio-community/lnav-app-logs.sh --console
/opt/endurancetrio-community/lnav-app-logs.sh --env stg --console
```

Use `--help` to see all options and the optional environment overrides (`APP_LOG_DIR`,
`APACHE_LOG_DIR` and `APP_CONTAINER`). `APP_LOG_DIR` and `APP_CONTAINER` default to the paths and
container for the selected `--env` environment.

#### Open and follow logs

`lnav` is an ordinary log reader and does not require root privileges. Run it as a user that can
read the target files. The application and GC logs live in the mounted `logs` directory owned by
the container's `PUID`/`PGID` mapping and are normally readable by regular users; if the server
uses stricter permissions, grant read access or run `lnav` with `sudo`. The Apache logs under
`/var/log/apache2` are usually readable only by `root` and the `adm` group, so opening them
typically requires `sudo` or membership in `adm`.

Open the application file log, which is the primary source for historical troubleshooting:

```shell
lnav /opt/endurancetrio-community/logs/prd/endurancetrio-community.log
```

Open several logs together — for example the application log and all Apache vhost logs — to view
them merged into one time-ordered timeline (prefix with `sudo` if your user cannot read the Apache
logs):

```shell
sudo lnav \
  /opt/endurancetrio-community/logs/prd/endurancetrio-community.log \
  /var/log/apache2/<SECOND_LEVEL_DOMAIN_SLD>_access.log \
  /var/log/apache2/<SECOND_LEVEL_DOMAIN_SLD>_error.log \
  /var/log/apache2/api_<SECOND_LEVEL_DOMAIN_SLD>_access.log \
  /var/log/apache2/api_<SECOND_LEVEL_DOMAIN_SLD>_error.log \
  /var/log/apache2/openapi_<SECOND_LEVEL_DOMAIN_SLD>_access.log \
  /var/log/apache2/openapi_<SECOND_LEVEL_DOMAIN_SLD>_error.log
```

Use `:open <path>` inside lnav to add more files to the current session without restarting it.

lnav tails files by default and follows renames and new files found through directories and glob
patterns, so it keeps up with the active log as Logback rotates it. To include rotated application
logs, pass the quoted glob (or the logs directory):

```shell
lnav '/opt/endurancetrio-community/logs/prd/endurancetrio-community*'
```

To include the GC log in the same session, open the directory or list both paths:

```shell
lnav /opt/endurancetrio-community/logs/prd/
```

Press `=` to pause or resume incoming updates while following live logs.

#### Docker console logs

To inspect the container console output, pipe `docker logs` into lnav. Treat this as a secondary,
live console workflow: do not assume that the console output matches the application file log.
Access to `docker logs` depends on the Docker daemon permissions (typically membership in the
`docker` group or `sudo`).

```shell
docker logs prd-endurancetrio-community | lnav
```

Pipe `docker logs -f` to follow the console output as it is produced:

```shell
docker logs -f prd-endurancetrio-community | lnav
```

Piped content is captured as text, so lnav can still search and filter it even if it cannot detect
a structured log format.

#### Filtering, searching and navigating

The following lnav shortcuts and commands are useful with the EnduranceTrio and Apache logs. Press `:` to
open the command prompt and `?` to open the built-in help.

| Action                           | Key or command                                                       |
|----------------------------------|----------------------------------------------------------------------|
| Open built-in help               | `?`                                                                  |
| Search with a regular expression | `/`, then `n` / `N` for next/previous hit                            |
| Jump to next/previous error      | `e` / `E`                                                            |
| Jump to next/previous warning    | `w` / `W`                                                            |
| Show only matching lines         | `:filter-in <regex>`                                                 |
| Hide matching lines              | `:filter-out <regex>`                                                |
| Hide messages below a log level  | `:set-min-log-level warning` (or `error`)                            |
| Limit to a time window           | `:hide-lines-before <timestamp>` and `:hide-lines-after <timestamp>` |
| Jump to a time, line or percent  | `:goto <timestamp\|line#\|N%>`                                       |
| Move forward/backward 24 hours   | `d` / `D`                                                            |
| Next/previous file in view       | `f` / `F`                                                            |
| Add another file to the session  | `:open <path>`                                                       |
| Quit                             | `q` or `:quit`                                                       |

> **Log pattern note**
>
> The EnduranceTrio app uses the Spring Boot default Logback pattern (ISO-8601 timestamp
> `yyyy-MM-dd'T'HH:mm:ss.SSSXXX` with milliseconds and timezone offset, level, PID, thread,
> logger, and message). Console and file output use the same structure (console is colorized;
> file output is plain), which makes the logs suitable for `lnav` structural parsing and time
> navigation. No custom lnav format file is shipped or installed by this repository, and no
> application or Apache logging configuration change is required to use lnav.

For further reference, see the [lnav documentation](https://docs.lnav.org/). Optional external
reading: [Stop Drowning in Log Files: A Complete lnav Mini-Course for Sysadmins and DevOps Engineers](https://joaolealdasilva.medium.com/stop-drowning-in-log-files-a-complete-lnav-mini-course-for-sysadmins-and-devops-engineers-b018d540f7b0).
