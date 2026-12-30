# SYLLABUS

Turn `research.md` into chapters. Write `syllabus.md`, and the same chapters in `book.yaml` in the form shown there.

**Ask once, if a decision is the reader's.** Before planning, one round of at most four numbered questions, each with the answer you recommend, so that "yes to all" is enough: what they want to be able to do, what they already know, how deep, how long. Look facts up yourself. Skip the round if the request has settled these things.

**Start from the end.** Take the tasks in `## Job`. Choose one working thing the reader builds through the whole book, large enough to use most of the subject: a small office network, a compiler for a tiny language, a model that is trained, tested and served. This is the `thread`. Every chapter adds a named part to it, so the reader sees how each idea feeds the next. A place or a company may set the scene. Do not invent people: the reader is the one doing the work.

**Then work back** to someone who knows nothing. For each chapter write:

- what the reader can do afterwards, as actions someone could watch them do
- what it covers, including how the idea works inside
- what it adds to the thread
- the real activity: the hardware, commands, data or tool the reader uses
- the research notes that support it, by heading; mark what research added that memory would have missed
- `job`: the ids of the tasks in `## Job` that the reader **practises** here. A task that is only named does not count. Tasks nobody practises go to `left_out:` in book.yaml with the reason, in words the user will read before they approve: too dear, needs a second person, known already (`us reader knows`). Never leave one out in silence, and never tick one off that no exercise will practise: a reader who sees only the exercises checks it later
- `hard`: the ids of the topics in `## Hard spots` that are first needed here. At most two deep ones in a chapter. If there is no room, split the chapter: a topic does not become easy for lack of room, and only the user may take a deep one out
- `craft`: the short forms, lesser-known tools and professional habits it teaches, each in the first chapter where the reader can use it; every row of `## Teachers` in the research goes to a chapter here
- `needs`: only chapters the reader truly cannot do without. The page draws these as a map and tells readers what they can skip, so a false need wastes their time and a missing one loses them.

**Small on request.** If the user asks for a small chapter, a short introduction or a number of pages, put `size: small`, `pages: N` and their own words (`wish:`) into book.yaml and plan one chapter: its title, `can`, `covers` in the order of the story, and nothing more. One author then writes it in one sitting.

**Levels.** Where a reader could stop and build something of their own, put a level into book.yaml: `levels: [{id: basics, title: The basics, after: 05-text-files}]`. After it Understudy offers a project made for this reader.

**The thread fits the subject.** A working thing need not be a program: a network plan, a set of worked cases, a diagnosis or a machine set up are threads too. Choose a program only for readers who program or want to learn it.

**Depth wins over length.** One chapter teaches one to three key ideas in four to six sections. If it needs more, make it two chapters. A chapter that cannot name what the reader will do for real is not ready.

Explain a prerequisite in the chapter that first needs it, unless it is large enough for its own.

A task of the job buys one exercise or one step of a lab, not a chapter of its own. The first path through a chapter stays as short as before.

Check before you finish: every task in `## Job` has a chapter or a reason; every row of `## Hard spots` has a home; a reader with no background can start chapter 1 today.
