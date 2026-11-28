# linux-server-administration: owning the Linux servers your services run on
kind: tool
aliases: server administration, sysadmin, linux administration, running a server, taking over a server
needs: linux-command-line
status: reviewed 2026-11-28 by independent agent, every Show rerun
sources: kernel include/linux/sched/loadavg.h (EXP_1), man7.org proc_loadavg(5) (load counts states R and D), vmstat(8) (columns), systemd.resource-control(5)
  (MemoryHigh, MemoryMax, CPUQuota), journald.conf(5) (SystemMaxUse, Storage), logrotate(8) (create,
  copytruncate, postrotate), usermod(8) (-L, -e); manpages.ubuntu.com ufw(8) (enabling over ssh), apt(8)
  (pkg=version), apt-mark(8) (hold); docs.docker.com engine/network/packet-filtering-firewalls (published ports
  skip ufw); nginx.org ngx_http_proxy_module and docs.nginx.com reverse-proxy (Host, X-Forwarded-For,
  proxy_read_timeout); the rest run in /tmp as root on Ubuntu 24.04 in a container without systemd
unverified: steps 6 (logrotate, journald), 8 (nginx), the `systemd-run` line (3) and key login after
  `usermod -L` (11) rest on man pages and docs, not run here; step 2's load figures are the kernel's arithmetic
  (the test machine was shared); step order and hours are judgement

## Promise
Keep a Linux server that runs your services healthy and recoverable: say why it is slow or full, set its limits, rotate its logs, expose only what must be public behind a proxy, upgrade with a way back, restore from backup, audit who can get in, and take over one nobody documented.

## The one idea
Every resource on a server (CPU time, memory, disk, open files, ports, logins) is counted somewhere you can read and has a limit where something acts on its own: a queue grows, the kernel kills, a call fails, a disk fills. Picture: a meter room, a gauge and a breaker per circuit. Where it breaks: many breakers are yours to set (ulimits, cgroups, journal size, firewall), and an unset one trips at the worst moment.

## In production
- One developer often owns a few servers beside the code; what was changed by hand is known to nobody.
- Most incidents are one resource at its limit, found from numbers: a disk full of logs, an OOM kill, a file limit.
- A server is owned when a runbook and a restore exist that someone else has followed.

## Teaching order
1. A survey before touching anything: `uptime`, `nproc`, `free -h`, `df -h`, PID 1, `systemctl --failed`, `journalctl -p err -b`, `ss -ltnp`, saved as a dated baseline.
2. Why it is slow: load average (states R and D) against `nproc`; `vmstat 1` (`r`, `b`, `us sy id wa st`); `top`; I/O wait told from CPU.
3. Memory: why "available" is not "free" (page cache), swap (`si`, `so`); the OOM killer, exit 137, `journalctl -k`.
4. Limits: `ulimit -n`, `/proc/PID/limits`, "Too many open files"; cgroups through units: `LimitNOFILE=`, `MemoryHigh=`, `MemoryMax=`, `CPUQuota=`.
5. Disks and mounts filling: `lsblk`, `findmnt`, `df` per filesystem, `du -xh -d1 / | sort -h`; files hidden under a mount point; "No space left on device".
6. Logs that fill the disk: logrotate `create` plus a `postrotate` reopen against `copytruncate`; `journalctl --disk-usage`, `SystemMaxUse=`, `--vacuum-size`.
7. What listens and the firewall: bind address `0.0.0.0` against `127.0.0.1`; `nft list ruleset`, `ufw default deny incoming`, `ufw allow 22` before `enable`; drop against reject; published container ports.
8. A reverse proxy in front: the app on `127.0.0.1`, nginx or Caddy on 80 and 443, `proxy_pass`, `Host`, `X-Forwarded-For`, `proxy_read_timeout`; failures read in the proxy's error log.
9. Upgrades and rollback: `apt list --upgradable` (`dnf check-update`), `/var/log/apt/history.log`, `apt-mark hold`, `apt install pkg=version`; processes still mapping deleted libraries; a snapshot first.
10. Backups with a tested restore: the database's own dump, `/etc`, units, off the machine; a timed restore into a scratch place with a count checked.
11. Users, keys and access audit: `getent passwd` with login shells, `sudo -l -U`, `/etc/sudoers.d`, every `authorized_keys`, `last`, `lastlog`; removing a person: keys, `usermod -L`, `-e 1`.
12. Taking over an undocumented server: `dpkg -V` (`rpm -Va`), install history, services, timers, crontabs, ports, data paths; then a runbook another person follows.

## State and danger
- [5,6,12] Data under `/var/lib`, logs in `/var/log` and the journal, configuration in `/etc`; a hand edit shows only in `dpkg -V` or a backup.
- [7] Enabling a firewall over ssh before allowing ssh cuts you off (ufw(8): it "may drop existing connections (eg ssh)"). Safe: allow the ssh port first, keep a second session, know the console.
- [5] `mount` on a non-empty directory hides its files and their space. Safe: `findmnt`, `ls` the directory first.
- [9] An upgrade with no way back. Safe: a snapshot or backup first, `apt-mark hold` on the app's runtime, the rollback written before.
- [10] `cp` of a live database's files. Safe: its own dump or backup command, then a restore.
- [11] `usermod -L` alone leaves keys working. Safe: remove the keys and expire the account.

## Step notes
### 1
Need: I've been given root on the company's server and nobody knows what is on it; where do I start?
Show: `uptime; nproc; free -h; df -h; ps -p 1 -o comm; systemctl --failed; journalctl -p err -b` into
`survey-$(date +%F).txt`: 0.04 s here, and it found what nobody guessed: 2 CPUs, swap 0B, `/` at 69% but a
mounted disk at 94%, PID 1 not systemd ("System has not been booted with systemd"): a container, not a VM. An
ordinary user's `ss -ltnp` hides others' processes and `journalctl` shows only their own unless in group `adm`
or `systemd-journal`: `sudo`.
Explain: Each command reads a counter the kernel already keeps; one dated file of them is the baseline every
later "is this normal?" is checked against.
Try: predict: CPUs, memory, swap and disk use, written before running, then scored; build: their server's
survey file, each line annotated with the limit it shows.
### 2
Need: The site is slow and `top` says load 4; is that bad?
Show: four busy loops on 2 CPUs: `vmstat 1` at once said `r` 5, `us` 92, `id` 0, but the 1-minute load only
creeps: the kernel moves it 8% of the way every 5 s (include/linux/sched/loadavg.h, `EXP_1`), so from idle it is
about 0.3 after 5 s, 1.6 after 30 s, 2.5 after 60 s, on top of any load already there.
proc_loadavg(5): load counts tasks running or waiting to run (R) and "waiting for disk I/O (state D)": load 4
with `wa` high and `us` low is a disk problem.
Explain: Load is a slowly moving average of the queue for CPU plus disk; divide by `nproc`, then let `us sy wa
st` say what the queue waits for (`st`: time a VM's host took, vmstat(8)).
Try: predict: their machine's 1-minute load after 60 s of two busy loops, then run; decide: from `vmstat 1`
with `b` 6 and `wa` 40, the next command (done when `ps -eo state,pid,cmd | grep '^D'` names the process).
### 3
Need: The app died in the night with nothing in its own log; what killed it?
Show: a Python program taking 10 MB at a time in a memory cgroup capped at 100 MB: last line "held 90 MB", no
traceback, exit 137; kernel log: "Memory cgroup out of memory: Killed process 4649 (python3)" (here a cgroup
v1 directory made as root; on a systemd VM: `sudo systemd-run --scope -p MemoryMax=100M python3 eat.py`). `free -h`: "free" fell from 6.9 to 2.1 Gi after file writes, "available" stayed
7.3 to 7.2 Gi: page cache.
Explain: When no memory can be reclaimed (cache, swap), the kernel SIGKILLs a process; the victim cannot log
it, so the evidence is in `journalctl -k`, and the exit is 128 + 9.
Try: fix: their service's last OOM kill, by `journalctl -k | grep -i "killed process"` (`dmesg` may need
`sudo`); predict: "free" and "available" after `cat` of a large file to `/dev/null`, then check.
### 4
Need: Why does my service say "Too many open files" when the server has memory to spare?
Show: `ulimit -n 64`, then Python opening `/dev/null` in a loop: 61 opened (3 already: stdin, stdout,
stderr), then "[Errno 24] Too many open files". `ulimit -v 200000` with step 3's program: "MemoryError after
160 MB", exit 1: a refusal it could catch, where the cgroup killed.
Explain: A ulimit makes one process's system call fail with an error it sees; a cgroup caps a group (a
service), for memory by the OOM killer. A service takes both from its unit, not your shell.
Try: apply: their service's `/proc/PID/limits` against their shell's `ulimit -n` (done when the unit explains
the difference); decide: `MemoryHigh=` (throttles) and `MemoryMax=` (kills; systemd.resource-control(5)) from
its measured peak.
### 5
Need: `df` says the disk is full but `du` adds up to far less; where is the space?
Show: 300 MB written into `data/`, then a 20 MB tmpfs mounted on `data/`: `df` of `/` still counted the 300 MB,
`du -sh` of the parent said 16K; inside the mount, `dd`: "No space left on device" (mounting needs root). The
other cause, a deleted file held open, is linux-command-line 11.
Explain: `du` adds up the names it can reach; `df` asks each filesystem for its used blocks; a mount hides the
directory beneath it, so that space is in `df` and in no `du`. Full is per filesystem: read `df` line by line.
Try: apply: `du -xh -d1 / | sort -h` on their server, then down the biggest branch (done when the top consumer
is named); fix: space hidden under a mount, found by `mount --bind / /mnt/root` and `du` there.
### 6
Need: We rotate logs nightly; why is the new log empty while the disk keeps filling?
Show: a writer holds `app.log`; `mv app.log app.log.1`: no new `app.log`, the next line goes to `app.log.1`.
`cp`, then `: > app.log`, under a writer opened without append (Python mode `"w"`): 315 bytes, the first 300
zero; with append (`"a"`): 15. A 100 MB log so truncated: `ls -l` 100 MB, `ls -s` 4 KB, a sparse hole.
logrotate(8): `create` needs a `postrotate` reopen; `copytruncate` may lose "some logging data". The journal: `journalctl --disk-usage`, capped by `SystemMaxUse=` (journald.conf(5)).
Explain: A program writes to its open file, not a name: renamed, it writes on until told to reopen; truncated,
a writer without append keeps its offset, leaving a hole.
Try: build: their app's logrotate rule with `create` and a `postrotate` reload (done when `logrotate -f` leaves
a new, growing file); predict: what `grep -c x` and `less` make of the holed file, then check.
### 7
Need: The firewall denies everything; why can people still reach my database container?
Show: in a network namespace (`sudo unshare -n`, `lo` up), `curl` to 127.0.0.2, another address of the same
machine: a server on `0.0.0.0:8000` answered 200; one on `127.0.0.1:8001`: exit 7 (refused) at once; an nftables `drop` on 8000: exit 28 at curl's 5 s limit;
`reject with tcp reset`: 7 at once. Docker's docs: published ports are diverted "before it goes through the
ufw firewall settings".
Explain: The bind address decides where a program answers, the firewall which packets reach it; a drop makes
clients wait out a timeout, no listener or a reset refuses at once.
Try: apply: each line of `sudo ss -ltnp` judged public or not, the rest bound or blocked (done when an outside
`curl` reaches only the public ones); fix: ufw enabled over ssh, ssh allowed first, a second session open.
### 8
Need: I put nginx in front of my app; why does every request in my log come from 127.0.0.1?
Show: (no nginx here; nginx.org proxy module, docs.nginx.com) `proxy_pass http://127.0.0.1:8001;`: nginx
connects itself, so the app sees 127.0.0.1, and "By default, NGINX modifies two header fields": `Host` becomes
`$proxy_host`, so links built from `Host` send browsers to `127.0.0.1:8001`. Fix: `proxy_set_header Host $host;`, `X-Forwarded-For $proxy_add_x_forwarded_for`.
Explain: The proxy is the app's only client: the real client reaches it only in headers the proxy sets
(networking-basics 9); a failure to reach the app is logged by the proxy.
Try: build: their app behind nginx or Caddy on 443, bound to 127.0.0.1 (done when it logs real clients and
redirects keep the public name); fix: the app stopped, the proxy's error-log line found.
### 9
Need: Last night's upgrade broke the app; how do I go back, and why did yesterday's fix not take?
Show: a program loads `libdemo.so`, replaced as a package does (new file, `mv` over): `/proc/PID/maps` says
`/tmp/n1/libdemo.so (deleted)`: old code runs until a restart. `/var/log/apt/history.log` lists each run's
`Commandline:` and versions. apt-mark(8): `hold` stops "automatically installed, upgraded or removed";
apt(8): `pkg=version`, if a source still offers it (`apt-cache policy`).
Explain: An upgrade replaces files on disk, not code in memory; going back needs a version still offered or a
snapshot, so the rollback is planned first.
Try: apply: after an upgrade, restart what maps deleted `.so` files (`grep -l 'so.*(deleted)' /proc/*/maps`);
decide: what to hold and snapshot, the rollback written first.
### 10
Need: The backup job has said "ok" every night for a year; is my data safe?
Show: SQLite in WAL mode, 1,000 rows committed, the file copied by `cp` as a script would: 4,096 bytes, "no
such table: orders", the rows still in `app.db-wal`. Its own backup (`Connection.backup`; PostgreSQL:
`pg_dump`): 1,000 rows. Only the restore showed it.
Explain: A live database keeps committed data across files and memory; only its own backup command makes a
consistent copy, and only a restore with a check proves the copy holds anything.
Try: build: their database (its own tool), `/etc` and units copied off the machine nightly, a weekly restore
into scratch that counts rows (done when the count is logged, a failure loud); predict: hours of data lost by
restoring last night's copy, then time the restore.
### 11
Need: A contractor left last month; can they still get in?
Show: user `ana` made in a copy of `/etc` (`useradd --prefix /tmp/n1/root`); `usermod -L ana` only put `!` before
the hash; usermod(8): it disables "the password", and to lock the account "also set the EXPIRE_DATE to 1";
`usermod -e 1`: the expiry field reads 1. A key in `authorized_keys` never asks for that password.
Explain: Access is the union of passwords, keys, sudo rules and shared accounts; removing a person removes each,
and an audit lists each for every account.
Try: build: an audit listing per account with a login shell its keys (with comments), `sudo -l -U` and
`lastlog` (done when every key has a named owner); fix: remove a departed person fully, proved by that list.
### 12
Need: The last admin left nothing written; what does this server do before I change anything?
Show: `dpkg -V` listed hand-edited configuration: `??5?????? c /etc/sudoers`, `/etc/bash.bashrc`,
`/etc/fuse.conf` (`5`: checksum differs; `c`: a configuration file); `/var/log/apt/history.log` dated each
install. Without `sudo`, unreadable files show `?????????` and hide edits. Then services, timers, every
`crontab -l`, `/etc/cron.*`, ports, data paths.
Explain: Each hand change leaves a trace (a file unlike its package, an install log, a schedule, a port); the
survey reads them, and a runbook turns them into steps a stranger can follow.
Try: build: their server's runbook (what runs; start, stop, check, deploy, restore), each command tested (done
when someone else restores the database from it alone); decide: which hand edits to keep, put under version control.

## Go deep, leave for later
- Deep steps: 2, 3, 10, 12 (which queue a slow server has, what the kernel kills, whether a backup holds
  anything, and what an undocumented server really does).
- Later: `perf` and eBPF tracing, LVM and RAID, SELinux and AppArmor, configuration management
  (configuration-management-with-ansible), central logs and metrics (reliability-and-observability).

## Never omit
- Held first, never retaught: linux-command-line 5, 6, 9-12 (permissions and `sudo`, signals, ssh, units and the
  journal, `df`, `du` and deleted open files, `ss`).
- A machine the learner may break (a VM), as an ordinary user with `sudo`, with console access before any
  firewall change.
- Look up when planned: distribution, package tool, firewall front end (ufw, firewalld, nftables), proxy (nginx,
  Caddy), cgroup version, journald and logrotate defaults.

## Wrong beliefs
- [2] "Load 4 means the CPUs are 400% busy" (it counts tasks running, waiting to run or in disk sleep; read it
  against `nproc` and `vmstat`).
- [3] "Almost no free memory: we need more RAM" (page cache counts as used and is given back; read "available").
- [3] "A program that is killed logs why" (SIGKILL leaves the program nothing; the kernel log has the OOM kill).
- [4] "`ulimit -n` in my shell applies to my service" (a service takes its limits from its unit).
- [6] "Renaming the log starts a new one" (the writer keeps the renamed file open until told to reopen).
- [7] "ufw's deny blocks my containers' published ports" (Docker routes them before ufw's rules).
- [10] "The job exits 0, so the backup is good" (only a restore proves it; a copied live database can be empty).
- [11] "`usermod -L` locks the account" (it locks the password; keys still work).
- [12] "Reinstalling its packages rebuilds the server" (hand edits, crontabs, users and data are in no package).

## Failures to diagnose
- [3] Restarts with exit 137, nothing in its log: an OOM kill (`journalctl -k`).
- [4] "Too many open files" (errno 24): the process's `LimitNOFILE`, not the shell's.
- [5] `df` full, `du` short: files under a mount point, or a deleted file held open.
- [6] New log empty, old one growing: renamed, never reopened.
- [6] Zero bytes at the start of a rotated log: `copytruncate`, writer not in append mode.
- [7] Locked out right after enabling the firewall: the ssh port not allowed first.
- [7] A client hangs, then times out: a drop rule; refused at once: no listener there.
- [8] Every client 127.0.0.1, redirects to an internal address: `Host` and `X-Forwarded-For` not set.
- [9] Upgraded, old bug still there: the process maps the deleted library.
- [10] Restore yields an empty database: live files copied instead of dumped.

## Practice and project
Guided: each step's experiment on their own VM, as an ordinary user with `sudo`. On your own: a server broken by someone else (a disk filled under a mount, an OOM-killed service, a port public by mistake), found from the survey. Project: take over the learner's own or a friend's server: survey, limits in the unit, log rotation, a firewall with only public ports, the app behind a proxy, an upgrade with a written rollback, a backup restored elsewhere; finish line: someone else rebuilds it on a fresh machine from the runbook alone.

## Mastery ladder
- Use: say from `uptime`, `vmstat 1`, `free`, `df` and the kernel log which resource a slow or crashing server lacks.
- Explain: why a 300 MB file can fill `df` and be invisible to `du`, to a colleague, without notes.
- Build: the project's runbook and restore, followed by someone else.
- Design: limits, rotation, firewall, backup schedule and access rules for a new server, each defended with a measured number.

## Words to own
[1] baseline, (survey); [2] load average, run queue, I/O wait, (steal time); [3] page cache, swap, OOM killer;
[4] ulimit, cgroup, (file descriptor); [5] mount point, (tmpfs); [6] log rotation, (copytruncate); [7] bind
address, firewall, (default deny); [8] upstream, (reverse proxy); [9] package hold, (snapshot); [10] restore
test, consistent backup; [11] access audit, (sudoers); [12] (runbook), (conffile)
