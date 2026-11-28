# Shelf: core-cs

### visualgo-graph-traversal
- kind: visual
- title: VisuAlgo: Graph Traversal module
- link: https://visualgo.net/en
- cost: free
- checked: 2026-11-20
- for: graphs-and-trees 2,3
- time: 45 minutes
- covers: the module animates DFS and BFS; a training-mode quiz is graded on submission; no account needed
- misses: grids as graphs, the stack depth of recursive DFS, multi-source BFS
- after: On a 1000 by 1000 maze, why can recursive DFS crash where BFS does not?

### visualgo-sssp
- kind: visual
- title: VisuAlgo: SS Shortest Paths module
- link: https://visualgo.net/en
- cost: free
- checked: 2026-11-20
- for: graphs-and-trees 5,6
- time: 45 minutes
- covers: BFS, Bellman-Ford, original and modified Dijkstra ("Lazy Update" keeps outdated entries); a graded quiz; no account needed
- misses: modified Dijkstra's exponential blow-up on negative edges, 0-1 BFS, Floyd-Warshall
- after: Every weight is 0 or 1 on 10^6 nodes; what replaces the heap, and why is it still right?

### visualgo-union-find
- kind: visual
- title: VisuAlgo: Union-Find DS module
- link: https://visualgo.net/en
- cost: free
- checked: 2026-11-20
- for: graphs-and-trees 11
- time: 30 minutes
- covers: the module animates the union-find structure; a training-mode quiz graded on submission; no account needed
- misses: union-find in your own code, stress-tested against a DFS; the cost with neither trick
- after: After each new road, print the number of components and the largest one; what does each union update?

### visualgo-mst
- kind: visual
- title: VisuAlgo: Min Spanning Tree module
- link: https://visualgo.net/en
- cost: free
- checked: 2026-11-20
- for: graphs-and-trees 12
- time: 30 minutes
- covers: the module animates minimum spanning tree algorithms; a training-mode quiz graded on submission; no account needed
- misses: the cut property as the proof, and the disconnected graph that has no spanning tree
- after: Every edge weight is raised by 5; is the minimum spanning tree the same? Is a shortest path?

### visualgo-heap
- kind: visual
- title: VisuAlgo: Binary Heap module
- link: https://visualgo.net/en
- cost: free
- checked: 2026-11-20
- for: interview-problem-solving 8
- time: 30 minutes
- covers: the module animates binary heap operations; a training-mode quiz graded on submission; no account needed
- misses: keeping k items with the opposite heap, and Python's `heapq` being a min-heap only
- after: You need the 10 largest of a million streamed numbers; which heap, of what size, and what is the cost?

### visualgo-recursion
- kind: visual
- title: VisuAlgo: Recursion Tree/DAG module
- link: https://visualgo.net/en
- cost: free
- checked: 2026-11-20
- for: recursion-and-dynamic-programming 4
- time: 30 minutes
- covers: the module animates a recursion as a tree of calls or a DAG; a training-mode quiz graded on submission; no account needed
- misses: choosing the state; bottom-up tables
- after: Naive Fibonacci of 30 makes over a million calls; how many distinct subproblems are there?

### visualgo-fenwick
- kind: visual
- title: VisuAlgo: Fenwick Tree module
- link: https://visualgo.net/en
- cost: free
- checked: 2026-11-20
- for: advanced-data-structures 4
- time: 30 minutes
- covers: a Fenwick tree in three modes (point update range query, range update point query, range update range query); a graded quiz; no account needed
- misses: `t[i]` as the sum of `(i - lowbit(i), i]`; why index 0 loops for ever
- after: Your `add(0, 5)` never returns; why, and which indices does `add(5)` visit, n = 16?

### visualgo-segment-tree
- kind: visual
- title: VisuAlgo: Segment Tree module
- link: https://visualgo.net/en
- cost: free
- checked: 2026-11-20
- for: advanced-data-structures 6
- time: 45 minutes
- covers: range minimum, maximum and sum queries, point and range updates (lazy); a graded quiz; no account needed
- misses: nodes with several fields and their merge, the identity element, the 4n array
- after: Queries ask the maximum subarray sum inside [l, r] with point updates; what must each node store?
