# Contributing

Every change reaches a shared branch through a pull request with one approval. This page covers the fork and submodule workflow, then who can review and merge.

## Documents (LaTeX)

Requirements and design are LaTeX documents in `docs/software/Source_Documentation/`, built into `docs/software/PDF_Documentation/`. The PDFs are committed, so reading them needs nothing extra.

To edit them you need the private `tfc-org/Latex_Templates` submodule (tfc-org members can read it). Clones skip it (`update = none` in `.gitmodules`) and `setup_git.sh` marks it inactive, so `git pull` works without access. Fetch it once:

```bash
git config submodule.docs/Latex_Templates.active true
git submodule update --init --checkout docs/Latex_Templates
cd docs && make status          # make build <Doc> to rebuild a PDF
```

Building needs `pdflatex`, `latexdiff` and the Source Serif/Sans/Code Pro fonts on the host.

The car-interface figure (nodes and topics, the stack between the car and the simulator) is the same TikZ code in `TDD_F1tenth` and `TDD_Gym`, between `% BEGIN shared-figure car-interface` and `% END` lines, so its edits are highlighted in both. Edit both copies the same way: `make build` and `make release` stop if they differ (`make check-figures` runs the check alone). A change that adds, renames or removes a node, topic or frame updates the figure in the same PR.

## Git and submodules

The car's drivers and the simulator live in separate repositories that we forked, linked here as submodules. That keeps upstream's history intact and lets us pull their fixes, at the price of one extra commit whenever we change a fork.

- `ros2_ws/src/f1tenth_system` is a submodule: our fork `tfc-org/f1tenth_system_polimi`, branch `jazzy-polimi`: upstream's drivers plus `polimi_car/`, which starts our car's hardware.
  - **Commit rule:** a commit touches either upstream's files or `polimi_car/`, never both.
- Its own submodules: `vesc` (`jazzy`), `ackermann_mux` (`foxy-devel`; no Jazzy apt release, so it builds here from source), `teleop_tools` (`humble-devel`, builds on Jazzy).
- `ros2_ws/src/f1tenth_gym_ros` is a submodule: our fork `tfc-org/f1tenth_gym_polimi`, branch `dev-jazzy-polimi`: upstream's bridge plus `polimi_sim/`.
  - **Commit rule:** a commit touches either upstream's files or `polimi_sim/`, never both, so an upstream fix can be offered upstream as it is.
  - **Branch rule:** fixes to upstream's code go to the fork's `dev-jazzy` (PR from a branch cut from it), then `dev-jazzy` is merged into `dev-jazzy-polimi`; our additions go to `dev-jazzy-polimi`.
- `setup_git.sh` adds `upstream` → `f1tenth/f1tenth_system` and `f1tenth/f1tenth_gym_ros`.

### Edit the fork (two commits)

A submodule is a pointer to one commit of the other repository. Changing the fork therefore takes a commit there, then a commit here that moves the pointer:

```bash
cd ros2_ws/src/f1tenth_system
git switch jazzy-polimi && git pull       # submodules are on a commit, not on a branch
git add -A && git commit -m "..." && git push              # 1) fork
cd ../../..
git add ros2_ws/src/f1tenth_system
git commit -m "Bump f1tenth_system: ..." && git push       # 2) pointer
```

`push.recurseSubmodules=check` blocks step 2 if step 1 wasn't pushed.

The simulator works the same way: `cd ros2_ws/src/f1tenth_gym_ros`, `git switch dev-jazzy-polimi && git pull`, a commit (or a merged PR) there, then the pointer here (`git add ros2_ws/src/f1tenth_gym_ros`).

### Sync with upstream

To bring in what the F1TENTH maintainers changed since our fork:

```bash
cd ros2_ws/src/f1tenth_system
git fetch upstream
git log --oneline jazzy-polimi..upstream/jazzy-devel       # preview
git switch jazzy-polimi && git merge upstream/jazzy-devel
git submodule update --init --recursive
git push
```

Then bump the pointer as in step 2.

For the simulator, upstream's changes go through the fork's `dev-jazzy` first (branch rule):

```bash
cd ros2_ws/src/f1tenth_gym_ros
git fetch upstream
git log --oneline dev-jazzy..upstream/dev-jazzy             # preview
git switch dev-jazzy && git merge upstream/dev-jazzy && git push
git switch dev-jazzy-polimi && git merge dev-jazzy && git push
```

Both branches are protected, so in practice each merge is a PR on the fork. After a bump, re-check `polimi_sim/config/defaults/sim/gym.yaml` against the bridge's `config/sim.yaml` (its header lists what differs).

### Pick up someone else's bump

```bash
git pull                                  # submodule.recurse moves the submodule too
```

## GitHub access and branch rules

*Snapshot of the `tfc-org` settings, read on 22 October 2026, repo names updated after the rename on 24 October 2026. GitHub is the source of truth: if this page and GitHub disagree, GitHub wins and this page needs an update.*

This page says who can read, push, review and merge in our three repos, and how the rulesets protect the shared branches.

### Repos

| Repo | What | Default branch | Upstream |
|---|---|---|---|
| `f1tenth_polimi` | This repo: docs, Docker, our packages | `main` | none |
| `f1tenth_system_polimi` | The car's hardware (drivers, `polimi_car`), our fork (submodule in `ros2_ws/src/`) | `jazzy-polimi` | `f1tenth/f1tenth_system` |
| `f1tenth_gym_polimi` | Simulator, our fork (submodule in `ros2_ws/src/`) | `dev-jazzy-polimi` | `f1tenth/f1tenth_gym_ros` |

The org is on the **Free** plan. Org-level rulesets need GitHub Team, so each repo has its own ruleset.

### People and teams

```
tfc-org
├── Owners
├── Members (some in no team)
└── Teams
    └── F1tenth_Team (f1tenth_team)
        └── F1tenth_PoliMI_Admins (f1tenth_polimi_admins)
```

- **Parent and child team.** A child team inherits the parent team's repo access, and gets pinged when someone @mentions the parent. Anything given to the child stays with the child. `F1tenth_PoliMI_Admins` is the child, so its members get the team's write access plus anything given to the admins team, such as its bypass on `f1tenth_polimi`.
- **Member listing.** Listing the members of `F1tenth_Team` includes the members of its child teams.

### Permissions

| Who | How they get it | All three repos |
|---|---|---|
| Org owners | Org owner | Admin |
| `F1tenth_Team` | Granted on each repo | Write |
| `F1tenth_PoliMI_Admins` | Inherited from `F1tenth_Team` | Write |
| Org members in no team | Org base permission: read | Read |

- **Read** lets a user clone, open issues, comment and review. Their approval does not count toward a required review, and they cannot push branches to the repo, so they work from a fork.
- **Write** lets a user push branches and approve PRs. The rulesets below still block direct pushes to protected branches.
- **Admin** lets a user change repo settings and rulesets. Org owners can edit every ruleset, even when they are not on its bypass list.

### Rulesets

Each ruleset is `active` and targets branches only. Tags are not protected.

The branch patterns use GitHub's `fnmatch` syntax: `*` matches any characters except `/`, including none, so `dev-jazzy*` covers `dev-jazzy` and `dev-jazzy-polimi`, but not `fix/...` or `features/...` branches.

| | `f1tenth_polimi` | `f1tenth_system_polimi` | `f1tenth_gym_polimi` |
|---|---|---|---|
| Ruleset | `std-policies` | `std-protection` | `std-protection` |
| Protected branches | `main` (default) | default, `jazzy-*`: `jazzy-devel`, `jazzy-polimi` | default, `dev-jazzy*`: `dev-jazzy`, `dev-jazzy-polimi` |
| Block deletion | yes | yes | yes |
| Block force push | yes | yes | yes |
| Restrict updates | no | yes, sync from upstream allowed | yes, sync from upstream allowed |
| Require a PR | yes | yes | yes |
| Approvals needed | 1 | 1 | 1 |
| Required reviewer team | `F1tenth_Team` (1 approval) | `F1tenth_PoliMI_Admins` (1 approval) | `F1tenth_PoliMI_Admins` (1 approval) |
| New push dismisses approvals | yes | yes | yes |
| Merge methods | merge, rebase | merge, squash, rebase | merge, squash, rebase |
| Bypass | `F1tenth_PoliMI_Admins`, PR only | Repository role Admin, PR only | Repository role Admin, PR only |

`require_extra_approval_for_unattributed_changes` is on in all three rulesets. This page does not say what it does because we have not checked GitHub's definition.

On `f1tenth_polimi` the repo setting also allows squash merges, but the ruleset allows only merge and rebase, so squash is blocked on `main`.

#### What each rule means

- **Require a PR.** Nobody can push straight to a protected branch, admins included. Every change arrives through a merged PR.
- **Required reviewer team.** At least one approval must come from a member of that team, and that member needs write access. The PR author's approval never counts: GitHub does not let the author approve their own PR. Whether a child-team member's approval counts for the parent team has not been tested.
- **Restrict updates.** Only bypass actors can update the branch. Merging a PR updates it, so on the two forks only repo admins can merge. "Sync fork" from upstream is still allowed.
- **Bypass, PR only.** The bypass works only at merge time, on a PR. A bypass actor still cannot push directly or force-push. On their own PR they see "Merge without waiting for requirements to be met (bypass rules)", which lets them merge without an approval. This is the only way to merge your own PR without someone else's review.

### Who can do what today

| Action | `f1tenth_polimi` `main` | Fork protected branches |
|---|---|---|
| Push directly | nobody | nobody |
| Open a PR from a branch in the repo | `F1tenth_Team` members, owners | `F1tenth_Team` members, owners |
| Approve so that it counts | `F1tenth_Team` members who are not the author | `F1tenth_PoliMI_Admins` members who are not the author |
| Merge after the required approval | `F1tenth_Team` members | repo admins only (restrict updates) |
| Merge own PR without approval (bypass) | `F1tenth_PoliMI_Admins` members | repo admins |
| Change the rulesets | repo admins, org owners | repo admins, org owners |

If a PR's author is the only member of the required reviewer team, nobody else can approve it, so the only way to merge it is a bypass merge.

### Differences between the repos

These differences are what the snapshot shows. They are not decisions recorded anywhere else:

- `f1tenth_polimi` requires a review from `F1tenth_Team`, while the forks require one from `F1tenth_PoliMI_Admins`.
- `f1tenth_polimi` gives the bypass to a team, while the forks give it to the Admin repository role.
- Only the forks restrict updates.
- In `f1tenth_gym_polimi`, the branch `main` is not protected.
