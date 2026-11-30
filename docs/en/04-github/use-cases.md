# GitHub use cases

## Prepare a new account

1. Create it at [github.com/signup](https://github.com/signup) and verify your email.
2. Enable two-factor authentication and save the recovery codes outside of your computer.
3. Create an SSH key, following [its use case](../02-ssh/use-cases.md#first-key-for-github).
4. Install `gh` and log in:

```bash
gh auth login --git-protocol ssh
gh auth status
```

## Create and publish a repository

```bash
gh repo create user/project --private --description "What it does"
git remote add origin git@github.com:user/project.git
git push -u origin main
```

Start private. Before publishing it, scan the **whole** history, because it becomes public too:

```bash
gitleaks git . --redact --log-opts="--all"
gh repo edit user/project --visibility public --accept-visibility-change-consequences
```

## Protect main

**Problem:** avoid deletions and forced pushes, and require CI.

```json
{
  "name": "main",
  "target": "branch",
  "enforcement": "active",
  "conditions": { "ref_name": { "include": ["~DEFAULT_BRANCH"], "exclude": [] } },
  "rules": [
    { "type": "deletion" },
    { "type": "non_fast_forward" },
    {
      "type": "required_status_checks",
      "parameters": {
        "strict_required_status_checks_policy": true,
        "required_status_checks": [{ "context": "test" }]
      }
    }
  ]
}
```

```bash
gh api -X POST repos/OWNER/REPO/rulesets --input ruleset.json
gh api repos/OWNER/REPO/rulesets --jq '.[].name'
```

`context` is the name of the job. With required checks you can no longer push directly to `main`: if you work without pull requests, keep only the first two rules.

## Update dependencies without surprises

Copy [dependabot.yml](../../../templates/github/dependabot.yml) to `.github/`. It groups updates and waits a few days, so a compromised version can be discovered. Security updates are not delayed.

## Publish a version

Copy [release.yml](../../../templates/github/release.yml), and then:

```bash
git tag -a v1.2.0 -m "Version 1.2.0"
git push origin v1.2.0
```

Protect the tags `v*` with a ruleset, so nobody can move a published version.

## Deploy with approval

**Problem:** only `main` should deploy, after a person approves it, and never two at once.

```yaml
jobs:
  deploy:
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-24.04
    environment: production
    concurrency:
      group: production
      cancel-in-progress: false
    steps:
      - run: ./deploy.sh
        env:
          API_KEY: ${{ secrets.API_KEY }}
```

Configure the reviewers and the allowed branches in the `production` environment, and save the secret there. The `if` alone does not protect: anyone who can edit the workflow can remove it. Required reviewers in private repositories depend on your plan.

## Cloud without stored keys

**Problem:** deploy to AWS without an access key in the secrets.

```yaml
permissions:
  contents: read
  id-token: write
```

In the role's trust policy, limit who can assume it:

```json
{
  "StringEquals": {
    "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
    "token.actions.githubusercontent.com:sub": "repo:OWNER/REPO:environment:production"
  }
}
```

Do not use wildcards such as `repo:OWNER/*`: any repository or branch could deploy. Check the exact format of `sub` in your repository, because it can be customized.

## Delete a repository safely

```bash
git clone --mirror git@github.com:user/project.git
git -C project.git bundle create "$HOME/project.bundle" --all
git -C project.git bundle verify "$HOME/project.bundle"
gh auth refresh -s delete_repo
gh repo delete user/project
gh auth refresh -r delete_repo
```

The bundle contains neither issues, pull requests nor releases. Continue only after [restoring it](../03-git/use-cases.md#back-up-a-whole-repository).

## Several accounts

For Git, use [an alias per account](../02-ssh/use-cases.md#two-github-accounts-on-one-machine). For `gh`:

```bash
gh auth login
gh auth switch --user other-account
gh api user --jq .login
```
