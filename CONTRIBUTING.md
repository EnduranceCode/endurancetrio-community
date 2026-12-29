# Contributing

Thank you for considering a contribution to EnduranceTrio Community. This guide describes how to
propose work and the contributor license agreement required before external contributions can be
merged.

## Contribution workflow

1. Search the issues or open an issue to discuss a proposed change.
2. Create a focused branch from `master` and make changes relevant to the issue.
3. Open a pull request against `master`, complete the repository's
   [pull request template](./.github/PULL_REQUEST_TEMPLATE.md), and explain how you tested the
   change.
4. Respond to review feedback and keep the pull request focused.

See [`docs/development.md`](./docs/development.md) for setup, build, conventions, and testing, and
[`AGENTS.md`](./AGENTS.md) for repository and agent conventions. The standard verification commands
are:

```shell
./mvnw clean install
./mvnw verify
```

Commit subjects are capitalized and imperative, and are at most 50 characters; wrap commit-message
body lines at 72 characters. See
[Code & Naming Conventions](./docs/development.md#code--naming-conventions),
[Testing](./docs/development.md#testing), and
[repository conventions](./AGENTS.md#key-conventions), and
[commit messages](./AGENTS.md#commit-messages). Complete the
[pull request checklist](./.github/PULL_REQUEST_TEMPLATE.md#checklist).

## Contributor License Agreement

Every non-allowlisted contributor whose commits appear in a pull request must accept
[`CLA.md`](./CLA.md) before the pull request can merge. The only allowlisted account is
`EnduranceCode`. The required **CLA Assistant** check fails until every other contributor has
accepted the applicable CLA version.

Link commits to Your GitHub account so the workflow can match their commit authorship to Your
signature. Unlinked commit authors are treated as unsigned. To accept the current CLA, post this
exact comment on the pull request from the GitHub account associated with Your commits:

> I have read the CLA Document and I hereby sign the CLA

The workflow records the version and immutable document revision in effect for the acceptance. To
rerun the check without adding a signature, comment exactly:

> recheck

The workflow accepts only those exact comment bodies. The check output links to the immutable
revision of `CLA.md` being checked.

### Employer-owned contributions

If an employer or another rights holder owns or controls work You intend to contribute, obtain and
retain written permission or a waiver covering the rights required by [`CLA.md`](./CLA.md) before
submitting it. Do not submit employer-controlled work without that authorization. An individual
signature does not bind an employer, and this project does not have a formal Corporate CLA.

### Public signature record and privacy

To verify and record acceptance, the workflow stores a public signature record on the
[`cla-signatures` branch](https://github.com/EnduranceCode/endurancetrio-community/tree/cla-signatures)
at `signatures/version1/cla.json`. This branch belongs to the Community repository; each
EnduranceTrio repository maintains its own signature records.
The record contains the contributor's GitHub login and user id, signing comment id, timestamp,
repository id, pull request number, CLA version, and immutable document revision. These fields are
public and are used to verify and record agreement acceptance.

## Licensing

[`CLA.md`](./CLA.md) is the inbound rights grant from contributors to the Project Owner and
downstream recipients. It preserves contributor ownership and permits proprietary relicensing.
[`LICENSE.md`](./LICENSE.md) describes the project's outbound
FSL-1.1-ALv2 terms. The project may also distribute the Work under other terms permitted by the
CLA.

The CLA text was drafted with the Apache Individual Contributor License Agreement V2.2 as a
reference and informed by comparison with the
[Google Individual CLA](https://cla.developers.google.com/about/google-individual) and the
[Openize CLA](https://cla.openize.com/agreement). These are drafting references, not legal approval
or counsel review of this Agreement.
