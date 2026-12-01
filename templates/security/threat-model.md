# Threat model: NAME

Date, authors and version of the system.

## 1. What are we building?

A diagram with the components, the data that flows between them and the **trust boundaries**: the points at which the data passes from who controls it to another.

| Data | Where it is | Damage if it leaks | Damage if it changes |
|---|---|---|---|
| | | | |

## 2. What can go wrong?

For each flow that crosses a boundary:

| Threat | Question | Example here | Severity |
|---|---|---|---|
| Spoofing | Can someone pass as another? | | |
| Tampering | Can they change the data? | | |
| Repudiation | Can they deny having done it? | | |
| Information disclosure | Can they read what they should not? | | |
| Denial of service | Can they stop it? | | |
| Elevation of privilege | Can they do more than they should? | | |

## 3. What are we going to do?

| Threat | Decision: mitigate, accept, transfer or eliminate | Who | When | Test that verifies it |
|---|---|---|---|---|
| | | | | |

## 4. Did we do it well?

- [ ] Each mitigation has a test.
- [ ] The accepted risks have an owner and a review date.
- [ ] It is reviewed when the design changes.
