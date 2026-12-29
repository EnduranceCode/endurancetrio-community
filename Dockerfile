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
# IMPLIED, INCLUDING WITHOUT LIMITATION WARRANTIES OF FITNESS FOR A PARTICULAR
# PURPOSE, MERCHANTABILITY, TITLE OR NON-INFRINGEMENT.
#
# IN NO EVENT WILL WE HAVE ANY LIABILITY TO YOU ARISING OUT OF OR RELATED TO THE
# SOFTWARE, INCLUDING INDIRECT, SPECIAL, INCIDENTAL OR CONSEQUENTIAL DAMAGES,
# EVEN IF WE HAVE BEEN INFORMED OF THEIR POSSIBILITY IN ADVANCE.
#

FROM eclipse-temurin:25-jre-alpine AS builder
WORKDIR /opt/endurancetrio-community

ARG JAR_FILE=endurancetrio-app/target/*.jar
COPY ${JAR_FILE} application.jar
RUN java -Djarmode=tools -jar application.jar extract --layers --launcher --destination extracted

FROM eclipse-temurin:25-jre-alpine
LABEL org.opencontainers.image.licenses="LicenseRef-FSL-1.1-ALv2"
WORKDIR /opt/endurancetrio-community

# We define a default user 'endurancetrio', but it can be overrided at build time
ARG APP_USER=endurancetrio

ENV APP_USER=${APP_USER}
# We set the APP_HOME value matching the WORKDIR path
ENV APP_HOME=/opt/endurancetrio-community

RUN addgroup -S "${APP_USER}" && adduser -S "${APP_USER}" -G "${APP_USER}" && \
    apk --no-cache add curl shadow su-exec && \
    apk upgrade --no-cache busybox openssl libexpat zlib

COPY --from=builder /opt/endurancetrio-community/extracted/dependencies/ ./
COPY --from=builder /opt/endurancetrio-community/extracted/spring-boot-loader/ ./
COPY --from=builder /opt/endurancetrio-community/extracted/snapshot-dependencies/ ./
COPY --from=builder /opt/endurancetrio-community/extracted/application/ ./

RUN mkdir -p /opt/endurancetrio-community/logs && chown -R "${APP_USER}":"${APP_USER}" /opt/endurancetrio-community

COPY docker/build-assets/entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh

# The container starts as root to run the entrypoint script
# The script will then switch to the user specified by PUID/PGID
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
