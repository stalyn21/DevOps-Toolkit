# GitHub

GitHub adds collaboration, automation and access control to Git. A well configured repository prevents mistakes that no review would catch.

1. [Concepts](concepts.md): accounts, permissions, tokens and Actions
2. [Architecture](architecture.md): from the pull request to production
3. [Commands](commands.md): `gh` and workflow syntax
4. [Best practices](best-practices.md): repository, pull requests and Actions
5. [Use cases](use-cases.md): account, protected branch, releases, OIDC
6. [Troubleshooting](troubleshooting.md): from the error message to the solution
7. [Security](security.md): attacks on Actions and leaked tokens
8. [Lab](lab.md): five vulnerable or broken workflows

Files ready to copy: [templates/github](../../../templates/github).

## Quick decisions

| Question | Answer |
|---|---|
| How do I authenticate Git? | SSH with Ed25519, or `gh auth login` |
| A token for a script? | Fine-grained, one repository, with expiry |
| A token for Actions? | `GITHUB_TOKEN`. If it is not enough, a GitHub App |
| Deploy to a cloud? | OIDC, without stored keys |
| Third-party actions? | Pinned to a full commit hash |
| Code from forks? | `pull_request`, never `pull_request_target` |
