FROM scratch AS yaml-package

ADD --checksum=sha256:7f005cf0b8ee639b4557e0e321dc067c1f2aa0a442d096e03f2ab53353738794 \
    https://registry.npmjs.org/js-yaml/-/js-yaml-3.15.2.tgz /js-yaml.tgz

FROM mongo@sha256:d819ca7f8e564eb253ae6dc9cac330386c56e6919f3570a74c04f04679433117

ENV JSYAML_VERSION=3.15.2 \
    JSYAML_CHECKSUM=7f005cf0b8ee639b4557e0e321dc067c1f2aa0a442d096e03f2ab53353738794
ARG SOURCE_DATE_EPOCH=1795219200

RUN --mount=type=bind,from=yaml-package,source=/js-yaml.tgz,target=/run/js-yaml.tgz,readonly \
    --mount=type=tmpfs,target=/tmp \
    set -eux; \
    touch -d "@$(($(date +%s) - 5))" /tmp/layer-start; \
    echo "$JSYAML_CHECKSUM  /run/js-yaml.tgz" | sha256sum -c -; \
    test -L /js-yaml.js; \
    test "$(readlink /js-yaml.js)" = /opt/js-yaml/dist/js-yaml.js; \
    tar -xzf /run/js-yaml.tgz --no-same-owner --strip-components=1 -C /opt/js-yaml \
        package/dist/js-yaml.js package/package.json package/LICENSE; \
    test "$(jq -r .version /opt/js-yaml/package.json)" = "$JSYAML_VERSION"; \
    rm -- /usr/local/bin/gosu /usr/local/bin/docker-entrypoint.sh; \
    DEBIAN_FRONTEND=noninteractive dpkg --log=/dev/null --purge mongodb-org mongodb-org-tools; \
    DEBIAN_FRONTEND=noninteractive dpkg --log=/dev/null --purge mongodb-database-tools; \
    test -z "$(dpkg --audit)"; \
    apt-get -o Debug::NoLocking=1 -o Dir::Cache::pkgcache="" -o Dir::Cache::srcpkgcache="" check; \
    for pkg in mongodb-org mongodb-org-tools mongodb-database-tools; do \
        status="$(dpkg-query -W -f='${Status}' "$pkg" 2>/dev/null || true)"; \
        test -z "$status" || test "$status" = "unknown ok not-installed"; \
    done; \
    test "$(dpkg-query -W -f='${Status}' mongodb-org-server)" = "install ok installed"; \
    test "$(id -u mongodb)" = 999; \
    test "$(id -g mongodb)" = 999; \
    test -x /usr/bin/mongod; \
    mongod --version | grep -Fq 'db version v8.0.38'; \
    test -x "$(command -v mongosh)"; \
    mkdir -p /tmp/mongosh-check; \
    HOME=/tmp/mongosh-check MONGOSH_DISABLE_TELEMETRY=1 mongosh --version >/dev/null; \
    test ! -e /usr/local/bin/gosu; \
    test ! -e /usr/local/bin/docker-entrypoint.sh; \
    test -z "$(command -v gosu || true)"; \
    test -z "$(command -v docker-entrypoint.sh || true)"; \
    for tool in bsondump mongodump mongoexport mongofiles mongoimport mongorestore mongostat mongotop; do \
        test ! -e "/usr/bin/$tool"; \
        test -z "$(command -v "$tool" || true)"; \
    done; \
    touch -d "@$SOURCE_DATE_EPOCH" /opt/js-yaml /opt/js-yaml/dist; \
    find /opt/js-yaml /usr/local/bin /usr/bin /usr/share /var/lib/dpkg /etc \
        ! -path /etc/hosts ! -path /etc/hostname ! -path /etc/resolv.conf \
        -newer /tmp/layer-start \
        -exec touch -h -d "@$SOURCE_DATE_EPOCH" {} +

# Dedicated non-root mongod runtime; the default command fails closed on TLS until
# the staging stack provides explicit auth, replica-set, and TLS secret arguments.
USER 999:999
ENTRYPOINT ["/usr/bin/mongod"]
CMD ["--bind_ip", "127.0.0.1", "--dbpath", "/data/db", "--auth", "--tlsMode", "requireTLS"]
