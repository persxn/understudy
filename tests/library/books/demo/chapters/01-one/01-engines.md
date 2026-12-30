# Figures and players

::: problem
Four computers must share one cable. When two of them speak at once, neither is understood.
:::

::: words
`print` | shows a value on the screen
squared error, $E$ | the difference between two numbers, multiplied by itself
`/26` | the first 26 bits name the network
AND | gives 1 only when both bits are 1
:::

::: define slope
The slope $w$ of a line is how much it rises when $x$ grows by 1.

If $w = 5$, one more hour gives five more marks.
:::

The slope appears here in a sentence, and the squared error appears too, so both can be opened.

```diagram flow
alt: A decision with two outcomes that join again.
caption: The path a packet takes.
a: Read the address | 192.168.10.70
b?: Same network?
c: Send it directly
d: Send it to the | router
e: Packet leaves
a -> b
b -> c : yes
b -> d : no
c -> e
d -> e
e ..> a : next packet
mark: b
```

```diagram network
alt: A small office network with a router, a switch and three devices.
net = cloud: Internet
r1 = router: R1 | 10.0.0.1
s1 = switch: S1
pc1 = host: PC1 | .10
pc2 = host: PC2 | .11
srv = server: Files | .20
net -- r1 : 203.0.113.2
r1 -- s1 : trunk
s1 -- pc1
s1 -- pc2
s1 -- srv
group Office: pc1, pc2, srv
```

```diagram layers
alt: Four layers of the internet model.
Application : HTTP, DNS, SSH
Transport : TCP, UDP
*Internet : IP, ICMP
Link : Ethernet, Wi-Fi
```

```diagram sequence
alt: Three messages open a TCP connection, after one is lost.
actors: Client, Server
Client -x Server: SYN, seq = 100
note Client: waits 1 second, then tries again
Client -> Server: SYN, seq = 100
Server -> Client: SYN + ACK, seq = 300, ack = 101
Client ..> Server: ACK, ack = 301
```

```diagram array
alt: An array before and after a swap.
before: 7 | 2 | 9 | 4
after: 2 | 7 | 9 | 4
index: 0
mark after 0: moved left
mark after 1
```

```diagram memory
alt: Three cells of memory.
0x1000 : 42 : age
*0x1008 : 0x1000 : pointer to age
0x1010 : ? : not used
```

```diagram bits
alt: The first rows of an IPv4 header.
Version:4 | IHL:4 | Type of service:8 | Total length:16
Identification:16 | Flags:3 | Fragment offset:13
TTL:8 | Protocol:8 | *Header checksum:16
Source address:32
```

```plot
alt: Marks rise with hours studied; a line passes near the points.
caption: Each dashed line is one error.
x: hours studied, 0..7
y: marks, 0..60
line "marks = 6x + 14": 6*x + 14
residuals "error": 6*x + 14
points "students": (1,24) (2,23) (3,35) (4,36) (5,47) (6,49)
note: (3,35) above the line
```

```plot
alt: Loss is a bowl with its lowest point at 3.
x: weight, -2..8
y: loss
line "loss": (x-3)**2 + 2
line "slope at 6" dashed: 6*(x-6) + 11
vline: 3 best weight
points "steps taken": (6,11) (4.8,5.24) (4.08,3.17)
```

```derive
title: From one error to its slope
E = (y - wx)^2 || Write the squared error of one point. || This is its definition.
E = [[y^2 - 2ywx + w^2x^2]] || Multiply the brackets out. || $(a-b)^2 = a^2 - 2ab + b^2$.
\frac{dE}{dw} = [[-2yx + 2wx^2]] || Take the slope with respect to $w$. || Only $w$ changes, so $y^2$ adds nothing.
\frac{dE}{dw} = [[-2x(y - wx)]] || Take out the common factor $-2x$. || Both parts contain it.
```

```steps
alt: Shortest distances from A spread through a small graph.
title: Dijkstra from A
kind: flow
base: |
  dir: right
  a: A
  b: B
  c: C
  d: D
  a -> b : 4
  a -> c : 1
  c -> b : 2
  b -> d : 5
frames:
  - {say: "Only A is reached. Its distance is 0.", mark: [a], state: {a: 0, b: "∞", c: "∞", d: "∞"}}
  - {say: "From A we can reach B at 4 and C at 1. C is nearest, so it is fixed next.", mark: [a, c], path: [a-b, a-c], state: {b: 4, c: 1}, vars: {nearest: C}}
  - {say: "Through C, B costs 1 + 2 = 3, which beats 4.", mark: [a, c, b], path: [c-b], state: {b: 3}, vars: {nearest: B}}
  - {say: "Through B, D costs 3 + 5 = 8. Every box is fixed.", mark: [a, b, c, d], path: [b-d], state: {d: 8}}
```

```steps
alt: A table of guesses and errors fills in.
kind: table
cols: [step, "$w$", loss]
rows: [[0, 0, 11], ["", "", ""], ["", "", ""]]
frames:
  - {say: "Start at 0."}
  - {say: "One step lowers the loss.", set: {"1,0": 1, "1,1": 1.2, "1,2": 5.24}}
  - {say: "The next step is smaller.", set: {"2,0": 2, "2,1": 1.92, "2,2": 3.17}}
```

```steps
alt: A wide table whose cells change, so every step must be printed.
title: Wide and changing
kind: table
cols: [step number, old weight, slope of loss, size of move, new weight, loss]
rows: [[1, 0, -54, 0.54, 0.54, 24.5]]
frames:
  - {say: "The first step."}
  - {say: "The second replaces it.", set: {"0,0": 2, "0,1": 0.54, "0,2": -21.6, "0,3": 0.216, "0,4": 0.756, "0,5": 4.088}}
```

```trace
total = 0
for n in [3, 4]:
    total = total + n
print("sum", total)
---
title: A loop, line by line
3: The value of `n` is added to `total`.
```

```try
title: One gradient step
inputs: {w: 1, x: 3, y: 10, rate: {value: 0.05, min: 0, max: 1, step: 0.01, label: learning rate}}
steps:
  - {name: p, is: w*x, say: The prediction.}
  - {name: err, is: p - y, say: The error.}
  - {name: grad, is: 2*err*x, say: The slope of the squared error.}
  - {name: new_w, is: w - rate*grad, say: The new weight.}
```

```try
title: Take a subnet apart
kind: subnet
inputs: {address: 192.168.10.70, prefix: 26}
```

```play
title: Move the line until it fits
alt: Rent against floor area for five flats, with a line set by a weight and a bias, beside the loss as a landscape.
data: [[30, 9], [45, 11], [60, 16], [80, 19], [95, 25]]
inputs: {w: {value: 0.1, min: 0, max: 0.5, step: 0.005, label: weight}, b: {value: 2, min: -10, max: 12, step: 0.1, label: start}}
let: {gw: "mean(2*(w*px + b - py)*px)", gb: "mean(2*(w*px + b - py))"}
show:
  - {name: loss, is: "mean((w*px + b - py)**2)", say: "The mean of the squared errors."}
formula: "\\text{rent} = @w \\times \\text{area} + @b"
graphs:
  - x: floor area, 0..100
    y: rent, 0..30
    marks: [{squares: w*x + b, name: squared errors}, {line: w*x + b, name: the line}, points]
    drag: {line: [w, b]}
  - x: weight, 0..0.5
    y: start, -10..12
    marks: [{heights: "mean((x*px + y - py)**2)", name: loss from low to high}, {trail: [w, b]}, {dot: [w, b]}]
    drag: {x: w, y: b}
moves:
  - {name: Take one step, set: {w: w - 0.0002*gw, b: b - 0.05*gb}}
  - {name: Take 50, times: 50, set: {w: w - 0.0002*gw, b: b - 0.05*gb}}
cases:
  - {name: Too flat, set: {w: 0.05, b: 2}, say: "The line stays far below the large flats, so the squares there are large."}
  - {name: After 50 steps, set: {w: 0, b: 0}, run: Take 50, say: "The steps have found the floor of the valley."}
goals: [{do: "Bring the loss under 2.", when: "loss < 2", then: "The line runs through the middle of the points."}]
```

```play
title: Touch the bits
kind: subnet
inputs: {address: 192.168.10.70, prefix: 26}
```

```scene csma
change: [mode, frame, ready.C, luck]
cases:
  - {name: Long frame, set: {frame: 24}, at: 40, say: "Both stations are still sending when the other signal arrives, so both notice."}
  - {name: Frame too short, set: {frame: 6, ready.C: 1}, at: 24, say: "Both have stopped before the other signal arrives. B gets a mixture, and neither sender notices."}
```

```scene window
change: [protocol, window, lose]
cases:
  - {name: Go-back-N, set: {protocol: gbn}, say: "Packets 3, 4 and 5 are sent twice."}
  - {name: Selective repeat, set: {protocol: sr}, say: "Only the lost packet is sent twice."}
```

```scene schedule
change: [rule, quantum]
cases:
  - {name: First come, set: {rule: fcfs}, say: "Short jobs wait behind the long one."}
  - {name: Shortest left, set: {rule: srtf}, say: "The long job gives way at once."}
```

```scene sort
change: [by, values]
cases:
  - {name: Insertion, set: {by: insertion}, at: 8, say: "The left part is in order and grows."}
  - {name: Bubble, set: {by: bubble}, at: 8, say: "The greatest value travels to the right."}
```

```scene
title: A lost answer
alt: A client asks a server for a page, the answer is lost, and the client asks again.
kind: network
base: |
  c = host: Client
  r = router: R1
  s = server: Server
  c -- r
  r -- s
beats:
  - {say: "The client asks for a page.", move: ["c-r: GET /", "r-s: GET /"], glow: [c], state: {c: waiting}}
  - {say: "The server answers, but the answer is lost.", lost: "s-r: 200 OK", glow: [s]}
  - {say: "Nothing came, so the client asks again.", move: "c-r: GET /", glow: [c], state: {c: asks again}}
```

::: example ex1 Add two numbers
**Step 1. Write them down.** We need both values.

```python file=add.py
a = 2
b = 3
```

**Step 2. Add them.** The sign `+` adds, so we print the result.

```python file=add.py
print(a + b)
```
```output
5
```
:::

::: inside Why bits
The processor compares bits, so a mask is an **and** of two rows of bits.
:::

::: real See it on your own machine
Open a terminal and run this.

```bash norun="needs your own network"
ip route get 192.168.10.70
```

You should see `dev` and the name of your network card. If you see `via`, it goes to the router.
:::

::: mistake Mixing the two
Writing `=` where `==` is needed.
:::

::: note
A short aside.
:::

::: q predict q1 like=ex1
What does `print(2 + 2)` show?
:::
::: a q1
It shows `4`, because Python works out the sum before printing it.
:::
