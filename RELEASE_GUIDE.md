# How to cut a release

*A note to yourself, not part of the app. It is committed so that it is versioned and
survives a fresh clone, and `make_release.py` excludes it from both zips, so it never
reaches a user.*

You need: the repo at `C:\GitHub\Composition-Marking`, `git`, and the GitHub CLI (`gh`)
signed in. Check that last one with `gh auth status` — it should say
`Logged in to github.com account NGJHD`.

Allow about twenty minutes, nearly all of it waiting for a 1.5 GB upload.

---

## The whole thing, if you just want to copy and paste

Replace `1.4.0` with the new version in **all three places** it appears.

```powershell
cd C:\GitHub\Composition-Marking

# 1. bump the version (edit the file, change APP_VERSION to 1.4.0)
notepad server\version.py

# 2. commit everything, including any new files
git add -A
git commit -m "Whatever changed"
git push origin main

# 3. build both zips
runtime\python.exe tools\make_release.py

# 4. publish
gh release create v1.4.0 --title "v1.4.0" --notes "What changed in this release." `
  C:\GitHub\Composition-Marker-v1.4.0.zip `
  C:\GitHub\Composition-Marker-v1.4.0-full.zip

# 5. check it worked
runtime\python.exe tools\check_release.py
```

Step 5 tells you plainly whether it is right. If it prints `ALL CHECKS PASSED`, you are
done. Everything below is explanation, and what to do when it does not.

---

## Step by step

### 1. Bump the version

Open `server\version.py`. Near the top:

```python
APP_VERSION = "1.3.0"
```

Change it. That is the **only** place the version lives — nothing else needs editing.

Which number to raise:

| Change | Example |
|---|---|
| Bug fix, wording, a small tweak | 1.3.0 → 1.3.**1** |
| A new feature, or behaviour people will notice | 1.3.0 → 1.**4**.0 |
| Something that breaks an existing install's files or config | 1.3.0 → **2**.0.0 |

Nothing enforces this; it is so the number means something later.

> **You must bump it.** If you publish a release whose code still says the old version,
> the updater on a user's machine downloads it, notices the mismatch, and refuses with
> *"the download says version 1.3.0 but the release is tagged v1.4.0"*. That is
> deliberate — it is the check that stops a wrong or tampered zip being installed — but
> it means a forgotten bump produces a release nobody can install.

### 2. Commit and push first, then build

```powershell
git add -A
git commit -m "Whatever changed"
git push origin main
```

**`git add -A` before building is not optional.** The zips are built from `git ls-files`,
which lists *tracked* files only. A brand-new file you have written but never added is
invisible to git, so it would be silently missing from the release — and the app would
crash on someone else's machine with a `ModuleNotFoundError` you cannot reproduce, because
your own copy has the file.

Build **after** committing for a second reason: the zip takes its contents from disk. If
you edit a file after the build starts, the release carries something the tag does not
describe. This has happened here — a build begun before a `CLAUDE.md` edit shipped the
older copy, and had to be thrown away and redone.

### 3. Build the two zips

```powershell
runtime\python.exe tools\make_release.py
```

Takes three or four minutes, almost all of it compressing the big one. It prints:

```
building Composition-Marker-v1.4.0.zip ...
  152616 bytes (0.00 GB)
building Composition-Marker-v1.4.0-full.zip ...
  1517629602 bytes (1.52 GB)
```

**The zips land in `C:\GitHub\`, one level up from the repo** — not inside it. That is on
purpose, so a 1.5 GB file never sits in the working tree waiting to be committed by
accident. You need about 1.6 GB free there.

You get two files and they are not versions of the same thing:

| File | Size | What it is |
|---|---|---|
| `Composition-Marker-vX.Y.Z-full.zip` | ~1.5 GB | For a **new install**. The app, plus `runtime\`, all of `bin\`, and `mmproj-F16.gguf`. The two language models are left to download |
| `Composition-Marker-vX.Y.Z.zip` | ~150 KB | The **update payload**. What *Check for updates* fetches |

The two language models are in neither. Each is individually larger than GitHub's 2 GB
per-asset limit, so `DOWNLOAD_MODELS.bat` remains the only way to get them.

If the build stops with *"exceeds GitHub's 2 GB per-asset limit"*, something large has
found its way into `bin\` or `runtime\`. Do not try to force it through — GitHub rejects
the upload anyway.

**`config.json` is deliberately left out of the small zip** and included in the big one.
`config.py` merges whatever is on disk over its own defaults, so the file is optional —
leaving it out of the update payload means an operator's hand-edited settings survive an
update, and any newly added tunable picks up its default from the code. A first install
has nothing to overwrite, so it gets the file to edit.

### 4. Publish

The tag **must** be the letter `v` followed by exactly the version in `version.py`.
`v1.4.0` for `1.4.0`. Not `1.4.0`, not `V1.4.0`, not `release-1.4.0`.

```powershell
gh release create v1.4.0 --title "v1.4.0" --notes "What changed in this release." `
  C:\GitHub\Composition-Marker-v1.4.0.zip `
  C:\GitHub\Composition-Marker-v1.4.0-full.zip
```

Run it **from inside the repository folder**. `gh` reads the remote from git, and from
anywhere else it fails with *"not a git repository"*.

The 1.5 GB upload takes a while and `gh` shows no progress bar; it has not hung. When it
finishes it prints the release URL.

For longer notes, write them in a file and use `--notes-file notes.md` instead. The notes
are what a user reads on the releases page, so it is worth a few sentences saying which
zip to download.

**Do not pass `--prerelease`.** A pre-release is invisible to `/releases/latest`, which is
exactly the URL the in-app update button asks, so nobody would ever be offered it.

### 5. Check it

```powershell
runtime\python.exe tools\check_release.py
```

This asks GitHub the same question the app asks and reports what a user's copy would
actually do. Read the last line.

It is worth running even when everything looks right on the releases page. It caught a
release here where the page, the assets and the version were all correct and the install
button was still broken, because a function the install path called had gone missing from
the code.

---

## Five rules you should not break

**1. Never re-upload an asset onto a release that is already published.**

The tempting fix — build again, `gh release upload --clobber` — does not work the way it
looks. GitHub serves the download URL through a CDN, and after a clobber it keeps handing
out the *old* bytes for a while. So some users get the new zip and some get the old one,
from the same link, and there is no way to tell which.

If you have published something wrong, bump the version and cut a new release. It costs
one number.

**2. Always attach both zips.**

The updater deliberately skips anything with `-full` in the name, so a release carrying
only the full bundle reports *"nothing to install"*. And a release carrying only the small
one is useless to a new user, who has no `runtime\` or `bin\` to unpack it over.

**3. Changing the shape of a release breaks copies already in the field.**

When someone clicks *Check for updates*, the code deciding which file to download is
**their** old copy, not the new one. So a change to how a release is laid out is judged by
every version that came before it.

Today's picker ignores anything marked `-full` and gives up only if that leaves no single
candidate, so adding more assets later is safe. But before you change asset **names**,
remember that an install in the field is judging them by rules you wrote months ago.

**4. Do not hand-edit `bin\` or `runtime\` before building.**

Whatever is in those folders on your machine is what ships to every new install. That is
the *point* of the full bundle — the binaries are the ones you actually tested — but it
cuts both ways.

`runtime\` was trimmed of `onnxruntime`, `sherpa_onnx`, `numpy` and their dependencies,
which came across from the Meeting Summariser and which nothing in this app imports. If
you ever rebuild the runtime from scratch, expect them back and expect the bundle to grow
by about 110 MB.

**5. Never delete the `v1.0.0` release.**

It has no assets and cannot be installed, but deleting a published tag that someone may
have bookmarked buys nothing. Leave the history alone.

---

## When something goes wrong

**"I forgot to bump the version."**
If nobody has downloaded it yet, delete the release and the tag, then start again:

```powershell
gh release delete v1.4.0 --yes
git push --delete origin v1.4.0
```

If it has been out for more than a few minutes, do not delete it — bump to the next number
and publish that instead. A release someone already has, that later changes underneath
them, is much worse than an extra version number.

**"The build says a file is missing."**
`missing runtime\ -- the full bundle needs it` means exactly that. The full bundle cannot
be built on a machine that has not assembled the payload.

**"`gh` says I am not logged in."**
Run `gh auth login` and follow the prompts. You need it once per machine.

**"`gh` says: not a git repository."**
You ran it from somewhere else. `cd C:\GitHub\Composition-Marking` first.

**"The upload failed halfway."**
The release exists but is missing an asset. Do not clobber (rule 1) — but an asset that
never uploaded successfully was never served, so adding the missing one is safe:

```powershell
gh release upload v1.4.0 C:\GitHub\Composition-Marker-v1.4.0-full.zip
```

Then run `check_release.py` again.

**"check_release.py says the updater picked the wrong asset."**
Something is off in the naming. The small zip must not contain `-full` and the big one
must. Rename and re-upload only if that asset has never been served — otherwise, new
version.

---

## What a user actually experiences

Worth knowing, because it is what you are really shipping.

**Someone installing for the first time** downloads `-full.zip`, unzips it, runs
`DOWNLOAD_MODELS.bat` once on a machine with internet, then copies the folder anywhere and
double-clicks `run.bat`. Nothing after the models download needs a network.

**Someone already running an older version** opens *About*, presses *Check for updates*,
and is offered the new one. Pressing install downloads the ~150 KB payload, waits for the
app to close, copies the new code over the folder, and starts it again. Their
`output\` folder, their `config.json` and the 21 GB of models are all left alone.

**Someone several versions behind** gets there in one hop — the app asks for the *latest*
release, not the next one.

---

## If you only changed the documentation

You still need a version bump and a release if you want it to reach anyone: the updater
compares version numbers, so a release tagged with the version already installed is never
offered. For a pure documentation change that nobody needs, just commit and push — no tag,
no release. The repository and the releases do not have to be in lockstep.
