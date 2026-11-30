# SSH lab

## Environment

```mermaid
flowchart LR
  C[client] -->|front| B[bastion]
  B -->|back, internal| S[server]
```

You work on `client`. `server` is only reachable through `bastion`, which has no shell. No port is published on your machine, and your own keys are not used.

```bash
./lab up ssh
./lab shell ssh
```

The folder `/authorized` is shared with both servers, so you can authorize keys without passwords. In real life that file is on each server. The commands below run inside `client`, unless stated otherwise.

## Exercise 1: create and authorize a key

```bash
ssh-keygen -t ed25519 -a 100 -C "lab" -f ~/.ssh/id_ed25519
cat ~/.ssh/id_ed25519.pub >> /authorized/authorized_keys
chmod 600 /authorized/authorized_keys
```

## Exercise 2: verify the host key

Connect, but answer `no`, and write down the fingerprint:

```bash
ssh bastion
```

Now get the real one through another channel. From your machine, in another terminal:

```bash
docker exec toolkit-ssh-bastion-1 ssh-keygen -lf /hostkeys/ed25519.pub
```

If they match, connect again and answer `yes`. You will see `This account is currently not available`: your key works, and the bastion has no shell.

## Exercise 3: reach the server

```bash
ssh -J bastion server hostname
```

Verify the server's fingerprint too, as in the previous exercise. Then save it in `~/.ssh/config` and connect with `ssh server`:

```ssh-config
Host server
  ProxyJump bastion
```

## Exercise 4: break it and diagnose it

Predict what will happen before running each case, and find the reason in `./lab logs ssh`:

```bash
chmod 644 ~/.ssh/id_ed25519 && ssh server true
chmod 600 ~/.ssh/id_ed25519

chmod 666 /authorized/authorized_keys && ssh server true
chmod 600 /authorized/authorized_keys

ssh root@bastion true
ssh -N -L 9000:localhost:22 bastion
```

In the last one, run `nc -v localhost 9000` from a second shell. The local port opens, and the bastion rejects the destination.

## Exercise 5: key with a forced command

```bash
ssh-keygen -t ed25519 -N "" -C "ci" -f ~/.ssh/ci
echo "restrict,command=\"date\" $(cat ~/.ssh/ci.pub)" >> /authorized/authorized_keys
ssh -o IdentitiesOnly=yes -i ~/.ssh/ci server whoami
```

If you still see your user, look at which key was used with `ssh -v`.

## Exercise 6: certificates

```bash
cd ~/ca
ssh-keygen -t ed25519 -N "" -C "lab-ca" -f user_ca
cp user_ca.pub /authorized/user_ca.pub

ssh-keygen -t ed25519 -N "" -C "ana" -f ~/.ssh/ana
ssh-keygen -s user_ca -I "ana" -n dev -V +10m -z 1 ~/.ssh/ana.pub
ssh-keygen -Lf ~/.ssh/ana-cert.pub
ssh -o IdentitiesOnly=yes -i ~/.ssh/ana server hostname
```

`ana` is not in `authorized_keys`: the server trusts the CA. Now revoke it and try again:

```bash
echo "serial: 1" | ssh-keygen -k -u -f /authorized/revoked.krl -s user_ca.pub -
ssh -o IdentitiesOnly=yes -i ~/.ssh/ana server hostname
```

## Challenges

1. Issue a certificate valid for 1 minute, and check what happens to a session that was already open when it expires.
2. Make `ssh server` work with no key on disk, only with the agent.
3. Create an RSA 2048 key and explain why the server rejects it.
4. Rotate your main key without losing access at any moment.

<details>
<summary>Hints</summary>

1. The certificate is only verified when logging in.
2. `ssh-add`, then move the private key to another folder. The public one stays.
3. Look for `RequiredRSASize` in `labs/ssh/sshd_common.conf`.
4. Follow the [rotation use case](use-cases.md#rotate-a-key-without-losing-access).

</details>

## Verify and clean up

From your machine:

```bash
./lab test ssh
./lab reset ssh
```

The test checks the main behaviors of this lab, and restores your keys when it finishes. `reset` deletes your work.
