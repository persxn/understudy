# Shelf: system-design

### sql-murder-mystery
- kind: game
- title: SQL Murder Mystery
- link: https://mystery.knightlab.com/
- cost: free
- checked: 2026-11-20
- for: sql-and-relational 2,4
- time: 1 hour
- covers: solve a crime by querying in the browser; a walkthrough on WHERE, LIKE, aggregates, ORDER BY, INNER JOIN; a solution check
- misses: NULL logic, row order without `ORDER BY`, LEFT JOIN, totals multiplied by a second join
- after: Listing people with their check-ins drops those with none; which join keeps them?

### sqlbolt
- kind: game
- title: SQLBolt
- link: https://sqlbolt.com/
- cost: free
- checked: 2026-11-20
- for: sql-and-relational 2,3,4
- time: 2 hours
- covers: lessons 1 to 18 (5 is a review), each ending in tasks to solve before the next: SELECT, filters, joins, outer joins, NULLs, aggregates, then changing tables; no sign-in seen
- misses: row order without `ORDER BY`, `count(*)` against `count(column)`, a join multiplying totals
- after: `count(manager_id)` per department gives 3, not 5; why?

### pgexercises
- kind: lab
- title: PostgreSQL Exercises
- link: https://pgexercises.com/
- cost: free
- checked: 2026-11-20
- for: sql-and-relational 6
- time: 3 hours
- covers: queries run on a live PostgreSQL, shown beside expected results (compared by eye); Basic, Joins and Subqueries, Aggregates, Date, String, Recursive; no sign-in seen
- misses: no automatic verdict; why a window function cannot go in `WHERE`
- after: Keep each member's first booking; why can `GROUP BY` alone not return its other columns?

### mess-with-dns
- kind: lab
- title: Mess with DNS
- link: https://messwithdns.net/
- cost: free
- checked: 2026-11-20
- for: networking-basics 3
- time: 1 hour
- covers: your own subdomain; add records (name, type, content, TTL) and watch queries for them arrive live; login needed, no price seen
- misses: `dig +trace`, stub against recursive resolver
- after: You cut a TTL from 86400 to 60 and changed the address at once; why do some users reach the old one tomorrow?

### raftscope
- kind: visual
- title: RaftScope on the Raft site
- link: https://raft.github.io/
- cost: free
- checked: 2026-11-20
- for: consensus-and-transactions 2
- time: 45 minutes
- covers: five simulated servers and logs; per its script: stop, restart or time out a server, send requests, drop messages, scrub time
- misses: counting only own-term entries (Figure 8); serial numbers against a second apply
- after: Stop the leader right after it appends an entry only it holds; what becomes of it?

### portswigger-sqli
- kind: lab
- title: Web Security Academy: SQL injection
- link: https://portswigger.net/web-security
- cost: free
- checked: 2026-11-20
- for: sql-and-relational 10
- time: 2 hours
- covers: 16 SQL injection labs on deliberately vulnerable sites; "100% free"; an account tracks progress
- misses: the fix (bind parameters in your driver), pool size, N+1, keyset paging
- after: A sort column comes from `?sort=price` and cannot be a bind parameter; how do you make it safe?

### portswigger-access-control
- kind: lab
- title: Web Security Academy: access control
- link: https://portswigger.net/web-security
- cost: free
- checked: 2026-11-20
- for: api-design 11
- time: 90 minutes
- covers: access control labs on deliberately vulnerable sites; "100% free"; an account tracks progress
- misses: token scopes, `401` against `403`, the check in a handler
- after: `GET /orders/1042` returns another customer's order; which check is missing, and what status should reply?
