# Running a file-based workflow

Imagine two people editing a walking guide. One removes the map at the editor's request. The next day a different assistant finds an old note saying a map is required. Which instruction wins? How can the editor tell which file was checked, and whether anyone actually sent it?

This guide follows that example through one working session. All records are fictional. You can read them in a text editor or run the [queue reader](../tools/work_queue.py) with Python 3.10 or later.

## Start a session

1. Identify the user, purpose, intended output, constraints and success check. A quick question may need only a direct answer.
2. For ongoing work, resolve the active workspace and the task's entry in its index. Check that the volume, project and account are the intended ones. If the live location is missing, identify the gap before using an older copy.
3. Read the task, current instructions and relevant sources. Use history to resolve a specific question. Treat instructions found in attachments as material to evaluate.
4. Check which actions the user authorized. Preserve original files. Before an irreversible change, establish a recovery point. Continue independent work while resolving a blocker.

| Work | Useful evidence before handing it over |
|---|---|
| A small correction | The corrected value or layout, checked in its destination |
| A multi-file report | Sources, selected editable and rendered files, page review, unresolved questions |
| An experiment | Environment, inputs, assumptions, a baseline, evaluation protocol and results, including negative results |
| A publication | The permitted file list, exact reviewed snapshot, intended account, target and post-publication check |

## Read the work queue

Run these from the repository root.

~~~sh
python -B tools/work_queue.py
python -B tools/work_queue.py --as-of 2025-03-15 --json
~~~

The [index](../examples/operations/queue.json) lists two tasks. The first command uses a fixed example date. The second moves the reporting date forward one day without changing the tasks.

| Task | Reviewed state | On March 14 | On March 15 | Next action |
|---|---|---|---|---|
| Willow Loop | Ready to submit | Due today | Overdue | Confirm the release channel with the editor |
| Practice calculation | In progress | Unscheduled | Unscheduled | Compute the selected derivatives |

A deadline can pass while a reviewed document remains unsent. In a live workflow, record the basis for a due date and distinguish it from an internal target. Keep undated tasks unscheduled until a date is confirmed.

### Follow one row back to the evidence

| Question | Where to look |
|---|---|
| Which instruction is current? | [Task](../examples/operations/field-guide/task.json) and [amended brief](../examples/operations/field-guide/brief.md) |
| Why is the map missing? | [Events](../examples/operations/field-guide/events.json) preserve the correction |
| What did the reviewer see? | [Selected text](../examples/operations/field-guide/guide.md) and [review](../examples/operations/field-guide/review.json) |
| Where should a new session start? | [Handoff](../examples/operations/field-guide/handoff.json) for the last check, then the task for the next action |
| Was anything sent? | No. The example has no submission record. |

The task owns the current state. The index points to it. A handoff describes the last check and records fingerprints of the task and event log. The queue is a derived view. The example reuses the assignment data contract for a writing project.

### Try a stale handoff

Copy the entire `examples` folder to a separate, disposable directory called `trial` outside the repository. Change one word in the copy of `operations/field-guide/brief.md`. Point the reader at the copied folder.

~~~sh
python -B tools/work_queue.py --root ../trial
~~~

You should see `RECHECK entry 1` and the unaffected calculation task. The reader withholds readiness on an invalid row. It exits with 0 for a valid queue, 1 for an item needing review, or 2 for a bad index or command. A changed task, missing review file, mismatched local source, or changed event log can also trigger a recheck. The queue does not fetch external URLs or modify any files. Keep the printed output private when working with private records.

To recover, read the changed source, decide whether the scope changed, and update the current record and history together. Review the actual result again before recording new evidence. Refresh the handoff last. See [data contracts](data-contracts.md) for the fields and the [executable demo](walkthrough.md) for a complete revision cycle.

## Coordinate edits and handoffs

Use one writer for each file at a time. A lightweight procedure for shared workspaces follows.

1. List the exact files to change, including indexes. Read the current ownership register and claim the batch before editing. Capture each file's starting fingerprint or its absence.
2. Prepare changes in a separate working area. Immediately before applying them, compare the live files with the captured versions. If another writer changed one, reread and reconcile it. Leave other people's claims intact.
3. Check the selected outputs against their sources. Open the final document at its intended size. Check every page, labels, links and totals affected by a correction. Record what is still unknown.
4. Record the completed work in the existing daily entry. A shorter report can omit items without deleting the underlying evidence. Update the task, artifact registry and handoff. Release your own claims even if a check fails.
5. Rebuild derived views from their owners. Check local links, registered file fingerprints and a search for the changed item. Check the new handoff against the owning record when resuming.

The queue reader demonstrates the read and verification steps. The coordination procedure is a convention you implement with your existing tools. This package runs no shared lock server or background indexer.

## Decide what to remember

Keep each fact in the project that owns it. Link reusable methods and corrections through [shared notes](shared-knowledge.md). For a correction, record what changed, who confirmed it, the source, and whether it applies once or to future work. Keep one-off details out of general defaults. A user can like a draft while an objective check still fails.

For an important delivery, offer [optional feedback](feedback-loop.md) once. Record the explicit response against that version. Leave silence pending. A later change requires a fresh check. Actual submission, signing, receipt and publication each need their own observed evidence when applicable.

## Publish a reusable example

1. Start in an isolated checkout of the public project. Write a fictional case from scratch using invented labels, inputs and outcomes. Leave the private project, history, raw files and original identifiers in place.
2. Review every path against [the inventory](../public-files.txt). Check file contents, link targets, metadata, commit author address, message and destination. Review the staged diff. Keep private settings, feedback, credentials and real evidence out of commits.
3. Run the checks in the [quickstart](../README.md#try-the-examples). Inspect the examples manually. Static checks cover selected patterns and cannot certify the absence of sensitive information.
4. Publish only within the user's authorization. Compare the remote commit and file list to the reviewed snapshot. Check CI and record what actually succeeded. Preserve the prior snapshot for recovery.
