# Development Guide

This document covers the deployment workflow for the **EnduranceTrio Tracker** project. For
an overview of the project, see the [main README.md](../README.md).

## Table of Contents

1. [Container Architecture](#container-architecture)
2. [Server Setup](#server-setup)
3. [Reverse Proxy Setup](#reverse-proxy-setup)
4. [SSL Certificate](#ssl-certificate)
5. [Monitoring](#monitoring)

The **EnduranceTrio Tracker** REST API is optimized for containerized deployments using
[Docker](https://www.docker.com/). The project includes a robust CI/CD pipeline
that automatically builds and publishes OCI-compliant images to the GitHub
Container Registry ([GHCR](https://github.com/orgs/endurancetrio/packages)).

## Container Architecture

The deployment uses a lightweight Alpine-based image (`eclipse-temurin:25-jre-alpine`) optimized
for security and performance.

Key features of the container setup include:
- **Multi-stage Build**: Minimizes image size by separating the build environment from the runtime.
- **Non-root Execution**: Runs as a dedicated non-root user for security.
- **PUID/PGID Mapping**: A custom entrypoint script allows mapping the internal container user
  to a host user, ensuring seamless volume permission management for logs and data.
- **Health Checks**: Built-in integration with Spring Boot Actuator for orchestration health
  monitoring.

Official images are available at:

`ghcr.io/endurancetrio/endurancetrio-tracker`

| Tag Format    | Description                                      | Use Case        |
|---------------|--------------------------------------------------|-----------------|
| `X.Y.Z`       | Semantic version release (e.g., `1.0.0`)         | **Production**  |
| `sha-XXXXXXX` | Short Git SHA commit hash                        | Testing/Staging |

## Server Setup

The recommended way to deploy the application is using Docker Compose. To create the necessary
folders for the app installation, execute the following command in the deployment server:

```shell
sudo mkdir -p /opt/endurancetrio-tracker/logs
```

We will create a user to manage the **EnduranceTrio Tracker** application and set it as the owner
of the folder `/opt/endurancetrio-tracker/logs/`. This will be achieved with the execution of the
following commands:

```shell
sudo useradd -r -s /usr/sbin/nologin endurancetrio
sudo chown -R endurancetrio:endurancetrio /opt/endurancetrio-tracker/logs/
```

To confirm that the folder `/opt/endurancetrio-tracker/logs/` has the correct ownership,
check the output of the following command:

```shell
ls -lag /opt/endurancetrio-tracker/logs/
```

The folder `/opt/endurancetrio-tracker` will store the files necessary to deploy the application
with Docker Compose. To download, from this repository to the server, the `docker-compose.yaml` file
and the template for the `.env` file, execute the following commands:

```shell
cd /opt/endurancetrio-tracker/
sudo wget https://raw.githubusercontent.com/EnduranceCode/endurancetrio-tracker/refs/heads/master/docker/deployment/docker-compose.yaml
sudo wget https://raw.githubusercontent.com/EnduranceCode/endurancetrio-tracker/refs/heads/master/docker/deployment/.env-template
```

To confirm that the files were downloaded, check the output of the following command:

```shell
ls -lag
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

| Variable                 | Description                                        | Required |
|--------------------------|----------------------------------------------------|----------|
| `VERSION`                | The image tag to deploy (e.g., `v1.0.0`)           | Yes      |
| `PUID`                   | User ID under which the container process runs     | Yes      |
| `PGID`                   | Group ID under which the container process runs    | Yes      |
| `TRACKER_EXT_PORT`       | The host port mapped to the API (e.g., `8080`)     | Yes      |
| `TRACKER_INT_PORT`       | The container port the application listens on (default `8081`) | Optional |
| `JAVA_XMS`               | Initial JVM heap size (default `512m`)             | Optional |
| `JAVA_XMX`               | Maximum JVM heap size (default `1024m`)            | Optional |
| `SPRING_PROFILES_ACTIVE` | Spring profile (e.g., `dev` or `prod`)             | Yes      |
| `DB_URL`                 | Datasource URL                                     | Yes      |
| `DB_USERNAME`            | Database username                                  | Yes      |
| `DB_SECRET`              | Database password                                  | Yes      |
| `FIRST_OWNER`            | Name for the initial account initialization        | Optional |
| `FIRST_HASH`             | Bcrypt hash for the initial account initialization | Optional |

The user ID of the created `endurancetrio` user is obtained with the following command:

```shell
id -u endurancetrio
```

The group ID of the created `endurancetrio` user is obtained with the following command:

```shell
id -g endurancetrio
```

Open the `.env` file with the [nano text editor](https://www.nano-editor.org/)
and set the environment variables values. After setting the values for all variables,
save the file with the command `CTRL + O` and then close the editor with the command `CTRL + X`.

Given the sensitive nature of the variable `FIRST_HASH`, its value should be provided as a temporary
environment variable rather than persisted in the `.env` file to reduce attack surface.

> **Security Note**
>
> Refer to the [API Key Management](./development.md#api-key-management) section for details
> on generating the `FIRST_HASH`.

Prepare the database for the application by following the instructions available
in the [Development Guide](../docs/development.md#database).

To complete deployment of **EnduranceTrio Tracker** REST API, execute the following command:

```shell
docker compose -p endurancetrio-tracker up -d
```

The output of the above command should show that **EnduranceTrio Tracker** REST API was deployed
with success. For a second confirmation, replace the placeholders in the below commands as
appropriate, and check its output.

```shell
docker ps
docker logs endurancetrio-tracker
curl -f http://localhost:{TRACKER_EXT_PORT}/v3/api-docs
```

The API documentation endpoint is public and is also used by the container healthcheck. Actuator
endpoints, including `/actuator/health`, are intentionally denied by the application security
chain and are not reachable from outside the container.

> **Placeholder Definition**
>
> + **{TRACKER_EXT_PORT}** : The external port on the Docker host for accessing the application

### Helper script

To copy the deployment helper script from the GitHub repository to the deployment server, execute
the following commands on the server:

```shell
sudo wget -O /opt/endurancetrio-tracker/run-deployment.sh \
  https://raw.githubusercontent.com/EnduranceCode/endurancetrio-tracker/refs/heads/master/docker/deployment/run-deployment.sh
sudo chmod +x /opt/endurancetrio-tracker/run-deployment.sh
```

The script requires `lnav`; see [Log analysis with lnav](#log-analysis-with-lnav) for
installation instructions. It runs
`docker compose -p endurancetrio-tracker -f /opt/endurancetrio-tracker/docker-compose.yaml up -d`
and then follows the container logs in `lnav`. Run it from any working directory:

```shell
/opt/endurancetrio-tracker/run-deployment.sh
```

After a successful deployment, logs stream in `lnav`. Press `q` to leave the log view; the
containers keep running detached. Use `--help` to see the script options.

## Reverse Proxy Setup

To ensure that the necessary [Apache Server](https://httpd.apache.org/) modules for reverse
proxying are enabled, execute the following commands:

```shell
sudo a2enmod proxy
sudo a2enmod proxy_http
sudo a2enmod headers
sudo a2enmod rewrite
sudo systemctl reload apache2
```

To have a domain (or a subdomain) pointing to your **EnduranceTrio Tracker** REST API instance,
you need to start by [creating the DNS records](https://docs.digitalocean.com/products/networking/dns/how-to/manage-records/)
of the desired domain (or subdomain) redirecting to your server's IP address.

After creating the necessary [DNS Records](https://docs.digitalocean.com/products/networking/dns/),
create an Apache Virtual Host configuration file. This repository includes a template that sets
the following redirects:

- `domain` -> `localhost:<PORT>/`
- `api subdomain` -> `localhost:<PORT>/api/`
- `openapi subdomain` -> `localhost:<PORT>/swagger-ui/index.html`

The template also applies security response headers on every virtual host
(`X-Content-Type-Options: nosniff`, `Content-Security-Policy: frame-ancestors 'self'`) and sets
the `X-Robots-Tag` header (`index, follow` for the main domain and `noindex, nofollow` for the
`api` and `openapi` subdomains).

To use the [provided template](../apache/vhost-template.conf), execute the following command:

```shell
sudo wget -P /etc/apache2/sites-available/ https://raw.githubusercontent.com/EnduranceCode/endurancetrio-tracker/refs/heads/master/apache/vhost-template.conf
```

Then, replace the placeholder in the below command as appropriate and execute it to rename the file.

```shell
sudo mv /etc/apache2/sites-available/vhost-template.conf /etc/apache2/sites-available/{SECOND_LEVEL_DOMAIN_SLD}.conf
```

> **Placeholder Definition**
>
> + **{SECOND_LEVEL_DOMAIN_SLD}** : The [Second-level domain](https://en.wikipedia.org/wiki/Second-level_domain) (e.g., 'example' in example.com)

Customize the Virtual Host configuration file downloaded with the previous command, using
[nano text editor](https://www.nano-editor.org/), and replace the included placeholders
as described in the following table:

| Placeholder               | Description                                                  |
|---------------------------|--------------------------------------------------------------|
| <SECOND_LEVEL_DOMAIN_SLD> | Domain name (e.g., 'example' in example.com)                 |
| <TOP_LEVEL_DOMAIN_TLD>    | Top-level domain (e.g., 'com', 'org', 'net')                 |
| <SERVER_ADMIN_EMAIL>      | Administrator email for server notifications                 |
| <TRACKER_EXT_PORT>        | External port where your tracker app runs (e.g., 8080, 8081) |

Check if it's necessary any further modifications, implement it if necessary and when finished,
save the file with the command `CTRL + O` and then exit the text editor with the command `CTRL + X`.

Validate the Apache Server configuration with the following command:

```shell
sudo apachectl configtest
```

To activate the new Virtual Host, replace the placeholder in the below commands as appropriate
and then execute it.

```shell
sudo a2ensite {SECOND_LEVEL_DOMAIN_SLD}.conf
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
on you server, install it and set the SSL certificate for the **EnduranceTrio Tracker** REST API
instance domain (or a subdomain) following the [instructions available here](https://github.com/EnduranceCode/server-setup-guide/blob/master/03-01-apache-server-management.md#312-apache--secure-apache-with-lets-encrypt).
If you already have SSL Certificates installed on your server with
[Certbot](https://certbot.eff.org/instructions?ws=apache&os=ubuntufocal), you can expand it
to include the new domain, or you can create a separate certificate for the new domain.

To expand an existing certificate, execute the following command:

```shell
sudo certbot --apache --cert-name {EXISTING_DOMAIN} --expand -d {EXISTING_DOMAIN} -d {NEW_DOMAIN}
```

> **Placeholder Definition**
>
> + **{EXISTING_DOMAIN}** : The existing domain (or subdomain) that already has a SSL certificate
> + **{NEW_DOMAIN}**      : The new domain (or subdomain) to be included in the existing SSL certificate

Otherwise, to create a separate certificate for the new domain (or subdomain), execute the following
command:

```shell
sudo certbot --apache -d {DOMAIN}
```

> **Placeholder Definition**
>
> + **{DOMAIN}** : The domain (or subdomain) of the new SSL certificate

[Certbot](https://certbot.eff.org/instructions?ws=apache&os=ubuntufocal) will create a file,
at `/etc/apache2/sites-available/` named `{SECOND_LEVEL_DOMAIN_SLD}-le-ssl.conf` and it's necessary
to check if the `RequestHeader` directives are set correctly. Execute the below command to be able
to edit the referred file with the [nano text editor](https://www.nano-editor.org/).

```shell
sudo nano {SECOND_LEVEL_DOMAIN_SLD}-le-ssl.conf
```

Ensure that the `RequestHeader` directives matches the content of the following snippet:

```text
RequestHeader set X-Forwarded-Proto "https"
RequestHeader set X-Forwarded-Port "443"
```

Ensure that the WWW to non-WWW redirection is set using https instead of http, as shown
in the following snippet:

```text
Redirect permanent / https://<SECOND_LEVEL_DOMAIN_SLD>.<TOP_LEVEL_DOMAIN_TLD>/
```

Check if it's necessary any further modifications, implement it if required and when finished, save
the file with the command `CTRL + O` and then exit the text editor  with the command `CTRL + X`.

Validate the Apache Server configuration and, if everything is correct, restart the
[Apache Server](https://httpd.apache.org/) to apply the updated configuration, executing the below
commands:

```shell
sudo apachectl configtest
sudo systemctl restart apache2
```

[SSL Labs Server Test](https://www.ssllabs.com/ssltest/) can be used to verify the certificate’s
grade and obtain detailed information about it, from the perspective of an external service.

To test if the [Certbot](https://certbot.eff.org/instructions?ws=apache&os=ubuntufocal) renewal
script includes the new domain (or subdomain), execute the following command:

```shell
sudo certbot renew --dry-run
```

## Monitoring

### JVM GC logs

GC logging is enabled by default in the container entrypoint script. Logs are written to:

- `/opt/endurancetrio-tracker/logs/gc.log`

The JVM heap size defaults to `512m` initial (`JAVA_XMS`) and `1024m` maximum (`JAVA_XMX`).
Override either variable in the `.env` file to match the host's available memory. The log file
is rotated automatically: up to 5 files of 10 MB each, so the log directory will not grow
unbounded. The container GC log lands in the host directory mounted at `./logs` by the
provided Docker Compose configuration.

The file is rotated automatically: up to 5 files of 10 MB each. Use these logs to investigate
GC pauses and memory pressure. For overall system CPU and memory usage, use `htop`.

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
| Application file log   | `/opt/endurancetrio-tracker/logs/endurancetrio-tracker.log`                                                                       | Primary historical log written by the prod/dev profiles. Rotated with `max-file-size: 5MB`, `max-history: 20`.     |
| JVM GC log             | `/opt/endurancetrio-tracker/logs/gc.log`                                                                                          | Written by the container entrypoint; rotated up to 5 files of 10 MB. See [JVM GC logs](#jvm-gc-logs).              |
| Container console      | `docker logs endurancetrio-tracker`                                                                                               | Container stdout/stderr (use `-f` to follow). Secondary live view; its format is not guaranteed to match the file. |
| Apache main vhost      | `${APACHE_LOG_DIR}/<SECOND_LEVEL_DOMAIN_SLD>_access.log`, `${APACHE_LOG_DIR}/<SECOND_LEVEL_DOMAIN_SLD>_error.log`                 | Access and error logs for the main domain.                                                                         |
| Apache `api` vhost     | `${APACHE_LOG_DIR}/api_<SECOND_LEVEL_DOMAIN_SLD>_access.log`, `${APACHE_LOG_DIR}/api_<SECOND_LEVEL_DOMAIN_SLD>_error.log`         | Access and error logs for the `api` subdomain.                                                                     |
| Apache `openapi` vhost | `${APACHE_LOG_DIR}/openapi_<SECOND_LEVEL_DOMAIN_SLD>_access.log`, `${APACHE_LOG_DIR}/openapi_<SECOND_LEVEL_DOMAIN_SLD>_error.log` | Access and error logs for the `openapi` subdomain.                                                                 |

On Ubuntu/Debian, `${APACHE_LOG_DIR}` defaults to `/var/log/apache2`, and
`<SECOND_LEVEL_DOMAIN_SLD>` is the second-level domain configured in
[the vhost template](../apache/vhost-template.conf) (for example, `example` for `example.com`).
The Apache log filenames are the ones defined by that template.

#### Helper script

To copy the helper script from the GitHub repository to the deployment server, execute the
following commands on the server:

```shell
sudo wget -O /opt/endurancetrio-tracker/lnav-app-logs.sh \
  https://raw.githubusercontent.com/EnduranceCode/endurancetrio-tracker/refs/heads/master/docker/deployment/lnav-app-logs.sh
sudo chmod +x /opt/endurancetrio-tracker/lnav-app-logs.sh
```

`/opt/endurancetrio-tracker/lnav-app-logs.sh` starts `lnav` with the tracker log paths, so the
commands below do not have to be typed manually. With no arguments it opens the tracker log
directory (application log, GC log and rotated files):

```shell
/opt/endurancetrio-tracker/lnav-app-logs.sh
```

To also include the six Apache vhost logs for a domain, pass `--apache` with the
`<SECOND_LEVEL_DOMAIN_SLD>` value:

```shell
/opt/endurancetrio-tracker/lnav-app-logs.sh --apache <SECOND_LEVEL_DOMAIN_SLD>
```

If the Apache logs are not readable, the script exits with a hint to rerun it with `sudo` (or as a
user in the `adm` group):

```shell
sudo /opt/endurancetrio-tracker/lnav-app-logs.sh --apache <SECOND_LEVEL_DOMAIN_SLD>
```

To follow the Docker console logs instead of opening log files, use `--console` (runs
`docker logs -f endurancetrio-tracker | lnav`):

```shell
/opt/endurancetrio-tracker/lnav-app-logs.sh --console
```

Use `--help` to see all options and the optional environment overrides (`APP_LOG_DIR`,
`APACHE_LOG_DIR` and `APP_CONTAINER`).

#### Open and follow logs

`lnav` is an ordinary log reader and does not require root privileges. Run it as a user that can
read the target files. The application and GC logs live in the mounted `logs` directory owned by
the container's `PUID`/`PGID` mapping and are normally readable by regular users; if the server
uses stricter permissions, grant read access or run `lnav` with `sudo`. The Apache logs under
`/var/log/apache2` are usually readable only by `root` and the `adm` group, so opening them
typically requires `sudo` or membership in `adm`.

Open the application file log, which is the primary source for historical troubleshooting:

```shell
lnav /opt/endurancetrio-tracker/logs/endurancetrio-tracker.log
```

Open several logs together — for example the application log and all Apache vhost logs — to view
them merged into one time-ordered timeline (prefix with `sudo` if your user cannot read the Apache
logs):

```shell
sudo lnav \
  /opt/endurancetrio-tracker/logs/endurancetrio-tracker.log \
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
lnav '/opt/endurancetrio-tracker/logs/endurancetrio-tracker*'
```

To include the GC log in the same session, open the directory or list both paths:

```shell
lnav /opt/endurancetrio-tracker/logs/
```

Press `=` to pause or resume incoming updates while following live logs.

#### Docker console logs

To inspect the container console output, pipe `docker logs` into lnav. Treat this as a secondary,
live console workflow: do not assume that the console output matches the application file log.
Access to `docker logs` depends on the Docker daemon permissions (typically membership in the
`docker` group or `sudo`).

```shell
docker logs endurancetrio-tracker | lnav
```

Pipe `docker logs -f` to follow the console output as it is produced:

```shell
docker logs -f endurancetrio-tracker | lnav
```

Piped content is captured as text, so lnav can still search and filter it even if it cannot detect
a structured log format.

#### Filtering, searching and navigating

The following lnav shortcuts and commands are useful with the tracker and Apache logs. Press `:` to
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
> The EnduranceTrio Tracker uses the Spring Boot default Logback pattern (ISO-8601 timestamp
> `yyyy-MM-dd'T'HH:mm:ss.SSSXXX` with milliseconds and timezone offset, level, PID, thread,
> logger, and message). Console and file output use the same structure (console is colorized;
> file output is plain), which makes the logs suitable for `lnav` structural parsing and time
> navigation. No custom lnav format file is shipped or installed by this repository, and no
> application or Apache logging configuration change is required to use lnav.

For further reference, see the [lnav documentation](https://docs.lnav.org/). Optional external
reading: [Stop Drowning in Log Files: A Complete lnav Mini-Course for Sysadmins and DevOps Engineers](https://joaolealdasilva.medium.com/stop-drowning-in-log-files-a-complete-lnav-mini-course-for-sysadmins-and-devops-engineers-b018d540f7b0).
