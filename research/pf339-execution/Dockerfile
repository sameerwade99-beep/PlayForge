FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl gnupg \
    && install -d -m 0755 /usr/share/keyrings \
    && curl --fail --location --retry 3 https://dl.winehq.org/wine-builds/winehq.key -o /tmp/winehq.key \
    && test "$(gpg --show-keys --with-colons --fingerprint /tmp/winehq.key | awk -F: '$1 == "fpr" { print $10; exit }')" = "D43F640145369C51D786DDEA76F1A20FF987672F" \
    && gpg --dearmor --output /usr/share/keyrings/winehq-archive.gpg /tmp/winehq.key \
    && dpkg --add-architecture i386 \
    && printf '%s\n' 'deb [arch=amd64,i386 signed-by=/usr/share/keyrings/winehq-archive.gpg] https://dl.winehq.org/wine-builds/ubuntu/ noble main' > /etc/apt/sources.list.d/winehq.list \
    && apt-get update \
    && apt-get install -y --install-recommends winehq-stable \
        gcc-mingw-w64-x86-64 xvfb x11-apps x11-utils xdotool libxtst6 python3 \
    && test "$(wine --version)" = "wine-11.0" \
    && rm -rf /var/lib/apt/lists/* /tmp/winehq.key

WORKDIR /tests
ENTRYPOINT ["python3", "/tests/run.py"]
