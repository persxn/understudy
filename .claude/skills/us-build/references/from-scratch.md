# Building a whole thing alone, and taking a product apart

**Ready when** the chapters the project leans on are at level 3 (Build) in `private/levels.yaml`: the learner has made working versions with help. Before that (or when there is no such file or chapter yet), say plainly what the project needs that they have not yet learned, and let them choose: learn those first, or start with the taking-apart, which needs no code.

**The brief you give** (you are the client): what it must do, in five to eight behaviours a stranger could check; what it need not do; one constraint that forces a design choice; how you will judge it (tests they write, or a checklist). Never the design, never the code, never the file layout.

**Sizes, in this order.** A learner climbs; do not start at the top.
1. A tool they already use, in miniature: a shell, a key-value store, a static site generator, a test runner, a tiny HTTP server. "Build Your Own X" (github.com/codecrafters-io/build-your-own-x) lists hundreds; open it today and offer three that fit their book and level, saying what each proves.
2. The core of a real product: one feature set, real data, real errors.
3. A whole small product: accounts, data that lasts, a deployment, something that fails and recovers.

**Taking apart a product they admire.** First by observation only, of what they are allowed to see: what it does, screen by screen; what it sends and receives (the browser's network tab, public API documents); what it must store to behave that way; what it does when the network drops. They write the findings: the parts and their edges, the main flows, the data model they infer, where it must scale, how it probably fails. You question every guess: "what did you see that tells you that?" A shipped application or binary with no source needs the separate reverse-engineering skill (github.com/morluto/rea); it is not part of this product: say so, point to its own instructions, and never imitate it or run it for them.

**Then they rebuild the idea, not the thing.** Their own code, their own names, their own look. Nothing copied: no code, no assets, no text, no private interface used against its terms. If a step would need any of that, the brief changes.

**Done** is their working build, their own tests or checklist passed in front of you, and a page in their words: what they built, the two decisions they would defend, what they would do next.
