# A small Linux with the usual network tools, for running a book's network commands away from the real machine.
# Debian, because its messages are the ones readers on Debian, Ubuntu and Fedora will see.
FROM debian:12-slim
RUN apt-get update && apt-get install -y --no-install-recommends iproute2 iputils-ping iputils-arping traceroute tcpdump dnsutils nftables dnsmasq-base ethtool iperf3 nmap curl ipcalc python3 procps bridge-utils && rm -rf /var/lib/apt/lists/*
WORKDIR /lab
