# Git Essentials

Everyday Git commands, with tags so you can drill one topic at a time:
`flashdrill examples/git-essentials.md --tag branching`

Q: What command turns the current folder into a Git repository? #git #basics
A: git init

Q: In which file do you list patterns Git should never track? #git #basics
A: .gitignore, one pattern per line

Q: How do you stage every change in the working tree
and commit it with the message "fix bug"?
A:
```bash
git add -A
git commit -m "fix bug"
```
Tags: git, basics

Q: The command to create a new branch called `feature` and switch to it
in one step is {{git switch -c feature}}. #git #branching

Q: How do you see a compact, one-line history of the last five commits?
A: git log --oneline -5
Tags: git, history

Q: What does `git status` show?
A: The state of the working tree and staging area:
which files are modified, staged, or untracked.
Tags: git, basics

Q: How do you undo the last commit but keep its changes staged? #git #history
A: git reset --soft HEAD~1
