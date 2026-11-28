# Shelf: devops

### learn-git-branching-local
- kind: game
- title: Learn Git Branching (main levels)
- link: https://learngitbranching.js.org/
- cost: free
- checked: 2026-11-20
- for: git 4,5,8
- time: 2 hours
- covers: git commands typed against a simulated repository drawn in the browser; 20 main levels in 5 sequences; a sandbox; no sign-in seen
- misses: a real working tree and index, conflicts, when rewriting shared history is unsafe
- after: You rebased a branch a colleague had pulled; what happens at their next `git pull`?

### learn-git-branching-remote
- kind: game
- title: Learn Git Branching (remote levels)
- link: https://learngitbranching.js.org/
- cost: free
- checked: 2026-11-20
- for: git 6
- time: 90 minutes
- covers: 16 levels in two remote sequences against a simulated remote; no sign-in seen
- misses: SSH keys or credential helpers, pull requests, a real rejected push
- after: Your push is rejected because the remote has a commit you lack; what are two ways forward, and what history does each leave?

### overthewire-bandit
- kind: game
- title: OverTheWire Bandit
- link: https://overthewire.org/wargames/bandit/
- cost: free
- checked: 2026-11-20
- for: linux-command-line 2,3
- time: 3 hours
- covers: a beginners' wargame on a real server; level 0 is `ssh` on port 2220; each level's password is the proof; no account seen
- misses: scripts, services, logs, your own permissions
- after: List files under `/var` changed in the last day without a screen of "Permission denied"; which `find` and which redirection?

### killercoda
- kind: lab
- title: Killercoda
- link: https://killercoda.com/
- cost: free part (free scenarios, not Courses; PLUS: 4-hour sessions)
- checked: 2026-11-20
- for: kubernetes-core 13; linux-command-line 10
- time: 1 hour per scenario
- covers: real environments in the browser; Kubernetes, Linux, Docker; CKA, LFCS prep
- misses: no set path through either step: pick a scenario per step in a browser
- after: A pod is in `CrashLoopBackOff` and `logs` is empty; what shows why the last container died?

### k8squest
- kind: game
- title: K8sQuest
- link: https://github.com/Manoj-engineer/k8squest
- cost: free
- checked: 2026-11-20
- for: kubernetes-core 13
- time: 5 hours (worlds 1-2)
- covers: 50 levels in 5 worlds, each a broken local kind cluster to fix by kubectl (CrashLoopBackOff, Pending, probes, RBAC); needs Docker, kind, python3, jq
- misses: the backoff schedule; `kubectl debug --target` (not in its README)
- after: You fixed a Deployment by `kubectl edit`; what does the team's next `kubectl apply` do?

### k8sgames
- kind: game
- title: K8s Games
- link: https://k8sgames.com/
- cost: free
- checked: 2026-11-20
- for: kubernetes-core 1,2
- time: 2 hours
- covers: kubectl typed into a simulated 3D cluster in the browser; a 20-level campaign, 10 timed challenges, Chaos Mode, Sandbox; no price or sign-in seen
- misses: a real API server, manifests, `describe` output
- after: You delete one pod of a three-replica Deployment; what comes back, with which name, and which controller made it?

### regexone
- kind: game
- title: RegexOne
- link: https://regexone.com/
- cost: free
- checked: 2026-11-20
- for: linux-command-line 3
- time: 1 hour
- covers: 17 lessons, literals to groups; matches highlight as you type; tasks must pass to go on; no paywall seen
- misses: `grep` basic against `-E` syntax; quoting patterns in the shell
- after: `grep "error|warn" app.log` finds nothing though both words are there; why, and what are two fixes?
