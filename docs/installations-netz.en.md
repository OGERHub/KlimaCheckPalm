<!-- source-sha256: cefec0bff25c5835d0a691ce19e450ff6f268f6f5de2b035307247f06f74776c -->
# Guided setup of shared storage and SSH

English counterpart of [installations-netz.md](installations-netz.md).

Status 11.12.2026, working state based on `dee800a`. Assignment: shared storage
belongs in installation guidance. System changes may be performed manually.
NFS is accepted and SSH optional in the trusted internal network; when leaving
that network, checked SSH trust is useful. [Decision](../DECISIONS.md)

## Entry point

Start in the respective checkout on each participating node:

```bash
bash install/installieren.sh
```

Alternatively use `--assistent --text` for numbered menus. First select the
local `web` or `rechner` role and associated environment file under **Configure
role and paths**. There are then two separate entry points:

- **Guided shared-storage setup**
- **Set up optional SSH trust**

Both dialogues show settings and instructions. They install no system
packages, start no NFS/SSH server, change no firewall and write nothing to
`/etc`. Check files, separate client profiles and connection tests are created
only after explicit execution confirmation. Existing models are neither
restructured nor moved.

## Preparing shared storage

Select under **Record storage machine, share and paths**:

| Setting | Meaning |
| --- | --- |
| Storage location | Web node, compute node or separate storage machine/NAS; no automatic selection |
| Sharing technology | Set up NFS or use an existing share |
| Server and export path | Address and share path visible to clients |
| Permitted clients | Individual IP addresses; no blanket network or internet access |
| Service accounts, UID and GID | Intended accounts and numerical mapping on both nodes |
| `KC_DATEN`, `KC_JOBS`, `KC_BATCHES`, `KC_PAKETE`, `KC_SZENARIEN` | Identical absolute, resolved shared paths on both nodes |

The plan is needed on both nodes with identical settings. It contains no
login keys and may be transferred between nodes for this purpose. Its local
name is `<umgebung.sh>.ablage.json` beside the respective environment file.
Explicitly saved storage paths are selected on reopening; explicit command-line
values take precedence. For an environment not yet installed, continue to
select the local role first. Do not copy the actual `umgebung.sh` and its
credentials for this. The storage plan is separate from the private KlimaCheck
node key; its pairing remains as specified in the
[installation instructions](../install/README.en.md#separate-operation).

**Show server/client instructions** generates the steps from these settings:

1. Define the trusted network and actual storage location.
2. Align accounts, numerical IDs and file permissions on both nodes. Do not
   indiscriminately change IDs already in use or existing file owners.
3. Have system administration set up the NFS server on a Linux storage machine.
   The dialogue shows a specific export line with the selected client addresses.
   For a NAS, use its share administration; the Linux export line is not an
   installation command there.
4. Prepare client access and persistent mounting on remote clients. The dialogue
   shows the specific fstab line. Before mounting, the mount point must not
   conceal existing local data. On the storage machine itself, its local
   storage is not mounted over itself again.
5. Check source and filesystem with `findmnt`, then create missing application
   directories as the service account. The dialogue shows the paths.
6. Confirm the plan with **Save storage plan and adopt paths**, and perform the
   following cross-check on both nodes.
7. Check persistent mounting and user-service startup order.

For an **existing share**, the dialogue does not prescribe a new NFS mount
configuration. Its setup remains; access and the cross-check are checked.
For the proposed Linux NFS setup, the export path must be the local data root.
Different NAS namespaces are recorded through the client path specified by the NAS.

## Cross-check between nodes

Shared storage and application paths must already exist. Under **Check local
mount and access**, the assistant shows mounts for all configured storage.
For NFS clients, filesystem type and source must match the recorded share.
An ordinary local directory is rejected for this. Local storage is permitted
on the selected storage machine.

Under **Cross-check with the other node**, follow this sequence:

1. **Web: prepare a new cross-check.** The assistant generates a random check
   identifier and its own files under
   `<ablage>/.klimacheck-einrichtung/<kennung>/`. Renaming within storage is
   also performed. Note the identifier for the peer node.
2. **Compute: respond to cross-check.** Enter the identifier there. The compute
   node reads the web check files, compares the storage plan and writes a response.
3. **Web: check and confirm response.** The web node must be able to read the
   compute node's response and confirms it in storage.
4. **Compute: check confirmation.** Confirmation must arrive on the compute
   node. Only this step completes its local workflow.

An unrelated identifier, a different storage plan, missing partner files or an
incorrect NFS source cause an abort. Old check files are not overwritten.
Start a new identifier after a partly failed check. Check files remain as
small pieces of evidence; the assistant does not recursively delete directories
for this purpose.

Local workflow status is in `<umgebung.sh>.ablage-pruefung.json`. With a stored
storage plan, separate installation steps and `install/knoten_starten.sh`
recheck path mapping, mount and saved cross-check. A differing plan or a lost
NFS mount blocks these calls. Existing classic installations without a storage
plan retain their previous directory checks. Direct starts through other tools
do not automatically pass through this additional boundary.

The cross-check is evidence at the time of checking. It is not authentication,
protection against malicious participants on the same network or a complete
test of all PALM filesystem operations. No additional monitoring service is created.

## Optional mutual SSH trust

Each node sets up its own login direction. Keys remain local in each case.
Under **Record target account, key path and host check**, specify target alias,
target host, SSH port, ordinary target account, own login-key path, the target's
public Ed25519 host key and its independently confirmed SHA-256 fingerprint.

Obtain the public host key and fingerprint at the target console or through
an already trusted route. The dialogue shows the verification command. No
private host keys are needed. A key merely read from the network without
comparison is not used as a basis of trust.

**Prepare checked client profile** compares the entered public host key with
the expected SHA-256 fingerprint. Only if they match are these created in
`ssh-klimacheck/` beside the environment file:

- `<alias>.config`: separate client profile with key login without a password
  dialogue and strict host checking;
- `<alias>.known_hosts`: exactly the checked public Ed25519 host key.

Differing existing files are not overwritten. The assistant does not change
general `~/.ssh/config`, existing `known_hosts`, private keys or `authorized_keys`.
The public login key is manually authorised on the target according to the
instructions. Unlock a passphrase-protected login key in your own SSH agent
if needed; the assistant removes no passphrase.

**Explicitly test key login** connects using this profile and executes only
`true` on the target. The test has a time limit and asks for no passwords. It
proves only this login direction. For mutual automatic login, repeat setup
and testing on the other node with its own key.

The instructions also show a TCP tunnel pattern with local and remote ports
that must explicitly be replaced. They do not start this tunnel. SSH trust
alone does not encrypt parallel NFS connections. Secure storage access over
an outside network is a transport connection to define separately; NFS is not
published on the internet.

## Implementation checks

Tests use temporary directories, synthetic public host keys, substitute
commands for mount information and SSH, and existing installer test programs.
The SHA-256 fingerprint is additionally compared using `ssh-keygen` on an
exclusively public test key. No real network share or SSH connection is set up:

```bash
PYTHONPATH=web:core .venv/bin/python -m unittest install.tests.test_netz_einrichtung install.tests.test_assistent install.tests.test_installer install.tests.test_umgebung_ableiten web.tests.test_sprachmodul web.tests.test_werkzeuge
```

Acceptance on two actually connected machines remains outstanding. The tests
prove neither a configured share nor a running tunnel.

Check status 11.12.2026 based on `dee800a` with uncommitted changes: 93 tests
of the call above passed. After correcting the IPv6 export line, the network
component passed again. Shell syntax and `git diff --check` passed. Tool
completeness was checked and passed in an isolated file tree containing
versioned repository paths plus new files. In this working environment, the
unchanged unfiltered tool-list test also counts additional unversioned working
copies and therefore fails. These directories were not cleaned up or changed.
