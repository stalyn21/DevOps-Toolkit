# SSH best practices

## Keys

| Do | Why |
|---|---|
| Use Ed25519 | Safe by default, with no parameters to get wrong |
| One key per device | You can revoke a lost laptop without affecting the others |
| One key per automated task | Each has minimum permissions and can be rotated alone |
| Passphrase on personal keys | A stolen file is not enough to get in |
| Comments with owner, device and year | You know what each line of `authorized_keys` is |
| Plan rotation | An unknown key that nobody dares to delete is a risk |

**Do not** send private keys by chat or email, store them in a repository, copy them between machines or bake them into images. If any of that happened, consider the key compromised and replace it.

## Client

- Set `IdentitiesOnly yes`. Otherwise the agent offers all its keys, and the server can cut you off with `Too many authentication failures`.
- Keep `StrictHostKeyChecking` at `ask` for people and `yes` in automation. Never use `no`.
- Use `ProxyJump` instead of `ForwardAgent`.
- Bind tunnels to `127.0.0.1`.
- Test what applies with `ssh -G host` instead of guessing.

## Server

- Log in as a regular user and elevate with `sudo`: each action has an owner.
- Disable passwords **after** confirming that your key works.
- Allow only the groups that need access, with `AllowGroups`.
- Restrict port 22 in the firewall to known networks or the bastion.
- Changing the port reduces log noise. It is not a security control.

## Safe changes to a remote server

1. Keep a session open during the whole change.
2. Validate with `sudo sshd -t`.
3. Reload, do not restart.
4. Test from a **new** terminal.
5. Close the first session only when the new one works.

Have an alternative way in before touching anything: a console from the provider, or a scheduled rollback.

## Automation

- Put the host key in the pipeline as a verified value. Running `ssh-keyscan` on every build trusts whoever answers.
- Use `BatchMode=yes` and `ConnectTimeout`, so nothing waits for a keyboard.
- Restrict the key on the server with `restrict` and `command=`.
- Prefer short-lived credentials (certificates, OIDC) over permanent keys.

## Review checklist

- [ ] No password or root login
- [ ] Every authorized key has a known owner
- [ ] No unused keys and no RSA below 3072 bits
- [ ] Automation keys have a forced command
- [ ] Host keys are verified in pipelines
- [ ] There is a tested emergency access
