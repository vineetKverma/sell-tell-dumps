# AIML-3338 -- your steps

Branch on dev: `feature/AIML-3338-answers-key-v17`. Do the steps in order;
each ends with what to send back.

## Step 2 -- Is the branch up to date with development?

On dev, PowerShell:

```powershell
cd C:\Developer\sellNtell
git switch feature/AIML-3338-answers-key-v17
git fetch origin
git status -sb
git log --oneline HEAD..origin/development
git diff --stat HEAD origin/development
```

- The `git log` line prints nothing: the branch is up to date. Send a
  screenshot; nothing else to do.
- It lists commits: don't merge yet. Send a screenshot of the `git log` and
  `git diff --stat` output; I'll check them against our files (extract.py,
  test_extraction.py, evals/README.md) and give the update command.

## Step 3 -- Jira

Post the update on AIML-3338 (if not done yet):

> Started on feature/AIML-3338-answers-key-v17: answers 3, 7 and 8 added to extract()'s prompt with tests, 12/12 on four made-up control notes.
> Flagged summaries read: three were the summary adding a verb, a reason or a time (prompt line added), two were the judge's call. Next: the key v1.7 fix script; the key fix and the re-measure wait on Jeremy's answers.

## Step 3b -- Follow up with Jeremy (Teams, same chat)

> Hi Jeremy, a quick follow-up on the questions above. They're the last thing holding up our current story, so an answer soon would really help. One line per item is plenty:
>
> 1. A quote and another outcome on the same campaign: is the code we suggested right, or which one should win?
> 2. Contact: any word from your architect? If linking several contacts to one event isn't ready yet, is main contact only fine for now?
> 3. An outcome that fits none of the four: leave the field empty, or keep the outcome in a few words?
> 4. An order placed before the visit: Order placed, or only for an order placed during the visit?
> 5. Nothing to record: is empty fine for the CRM, or does it expect "none"?
>
> Something like "1: yes, 2: main contact for now, 3: empty, 4: during the visit only, 5: empty is fine" works perfectly. Thanks!

## Step 4 -- when Jeremy replies

Send his reply (a screenshot of the Teams chat is fine). Nothing to run
until then: the prompt changes made since Step 1 go to dev in one step with
the key fix script, before the final run.
