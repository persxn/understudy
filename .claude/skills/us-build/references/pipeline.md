# The delivery project: from a change to a running service, with several AI tools

**Ready when** version control, containers and a pipeline are each at level 3 in `private/levels.yaml` and the learner has one small service of their own to ship. It is one of the cloud projects of `rules/engineer-standard.md` and follows its money rules.

**The outcome.** A change the learner asks for travels to a running service without their hands on a server, and they can explain and repair every stage. The tools are theirs to choose and to compare; prescribe none. At least two different AI tools must do different jobs, so the learner meets where each is strong, where it is wrong, and what each may touch.

**What must be shown, each by the learner, each with evidence** (a run, a log, a link):
1. One tool writes a change on a branch; a second, with no memory of the first, reviews it or writes its tests. The learner reads both and overrules at least one of them, saying why.
2. The change goes through a pull request; nothing reaches the main branch any other way.
3. Tests and one quality check run on every push, and a failing one blocks the merge.
4. An image is built once, tagged by the commit, and that same image is what runs.
5. Deployment is a step of the pipeline, to a place that costs nothing or has a spending alarm.
6. No secret is in the repository, the image or a log; the learner shows where each one lives and who can read it.
7. They can tell from outside whether the deployment is healthy.
8. A deployment that fails is noticed, and the previous version is running again within a time they state beforehand.
9. Someone else can repeat all of it from the README.

**You** are the client and the reviewer: you set the change, break something once without telling them (`Break it on purpose`), and judge the nine. You never write the workflow file, the Dockerfile or a prompt for them.

**Done** is the nine shown, the failure recovered, and one page in their words: which tool did what, where each was wrong, what they would not let a tool do.
