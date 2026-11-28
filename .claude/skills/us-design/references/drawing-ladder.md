# Drawing a design by hand

Read this when a chapter sets a draw-it-by-hand task (`type=draw`), or when the learner brings a drawing to be judged. The drawing is theirs, on paper or a whiteboard, as in an interview room: you never draw it for them and never show a model answer first.

**The task.** A real problem statement with two or three constraints that force a choice (a number of users or requests, a limit on money or latency, one thing that must not be lost). Fifteen to twenty-five minutes. They draw, then defend it: you ask, they answer, they redraw. Ask for a photo or a description in words; if you cannot see a photo, have them read the drawing to you box by box.

**The ladder: what a drawing must show, added one rung at a time.** A drawing is judged on the rungs the book has reached, and no higher.
1. The parts and their edges: what is one service, and what is inside it.
2. What flows where, with the protocol on each arrow.
3. The front door: load balancer or gateway, and what it decides.
4. Where the data lives: which store owns which data, primary and copies.
5. What is cached, where, and what makes it stale.
6. What is queued or sent as an event, and who retries.
7. The trust edges: networks, who may call whom, where secrets live.
8. What fails together: zones, shared dependencies, the single points.
9. How it is deployed and changed: the units that ship, and the order.

**Judging** (the task's checklist; each line yes or no, with the place on the drawing):
- Correct: nothing drawn that cannot work as drawn.
- Clear: a stranger could read it without the author.
- Trade-offs: at least two choices named with what each costs.
- Scale: the stated number is carried by the drawing, with the arithmetic.
- Failure: for the constraint that must not be lost, the drawing shows what survives which failure.
- Defended: challenged on one choice, they answer from the constraints or change the drawing.

Send them back to redraw rather than telling them the fix. Record the result as any other answer.
