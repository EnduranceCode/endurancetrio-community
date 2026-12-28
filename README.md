# CLA Signature Storage

This unprotected branch is dedicated to public CLA acceptance records for EnduranceTrio Community.

The Community CLA workflow creates and updates `signatures/version1/cla.json` after an eligible contributor signs through a pull request comment. The file records the contributor's GitHub login and user ID, comment ID and timestamp, repository ID, pull request number, CLA version, and immutable document revision. These records are public and are used to verify acceptance.

This is a storage branch, not a source branch. Do not sync it with `master`, merge it into `master`, or edit the generated signature record manually. The workflow reads the CLA from the default branch and writes the signature record here. The JSON file will appear after the first valid signature.
