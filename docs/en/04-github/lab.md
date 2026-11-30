# GitHub lab

## Environment

A container without network, with `actionlint` and `zizmor`. The workflows are analyzed, not executed: you do not need an account and nothing is published.

```bash
./lab up github
./lab shell github
```

## Exercises

Each file in `~/work` has a problem. Edit it with `vi` until `exercise` accepts it:

```bash
cd ~/work
exercise 1-injection.yml
vi 1-injection.yml
```

| File | Problem |
|---|---|
| `1-injection.yml` | A stranger can run commands |
| `2-permissions.yml` | The token can do much more than it needs |
| `3-unpinned.yml` | The action can change without you noticing |
| `4-untrusted-checkout.yml` | A fork's code runs with your secrets |
| `5-errors.yml` | Two mistakes prevent it from working |

Before solving each one, explain **how you would exploit it**. The original is in `/opt/workflows`.

## Hints

<details>
<summary>1 - 2</summary>

1. The data must reach the shell as a variable: see [command injection](security.md#command-injection).
2. It only needs `contents: read`.

</details>

<details>
<summary>3 - 4 - 5</summary>

3. Use a full commit hash of 40 characters. The vendor is fictional, so any will do here.
4. What does `pull_request` not have, that `pull_request_target` has? Does the job need the secret?
5. Check the names that refer to another job or step.

</details>

## Challenges

1. Passing the analysis does not make a workflow safe. Find a weakness in exercise 3 that the tools do not report.
2. Run `zizmor --offline --persona=auditor` on your solutions, and decide which findings you would fix.
3. Write from scratch a workflow with a matrix, minimum permissions and a final job with a fixed name.

## Verify and clean up

From your machine:

```bash
./lab test github
./lab reset github
```

The test checks that each original is rejected and that a correct solution is accepted. It does not touch your files.
