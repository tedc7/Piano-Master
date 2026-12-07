# Server brief: database snapshots, recordings as files, the image's Python, and the dev key (v0.62)

Written for the Server repo session. Context: Piano-Master architecture v0.62 (§5 "Schema changes",
§11.1, §11.2). Nothing here is needed for the app to work: the API writes the new folders itself, as
the container's user, under the existing volume. Please check four things.

**New under `/opt/piano/data`** (the container's `/data`):

| Folder | What | Size | Back it up? |
| --- | --- | --- | --- |
| `snapshots/` | A whole copy of `piano.db` (`VACUUM INTO`) made by the API just before it applies a database migration: the way back if a migration goes wrong. The newest three are kept | Up to three times the database | No. It is a copy of what the backup already has |
| `recordings/` | The microphone's "Record and send" recordings, one folder each with 5-second parts as JSON. They were rows in the client log until now. Kept 90 days, 200 at most | About 8 MB a recording | No. Working material for the dev box, and sound from the family's room |

1. **Backup:** if the nightly job copies all of `/opt/piano/data`, leave `snapshots/` and
   `recordings/` out of it. `piano.db` (the consistent copy), `library/` and `staging/` are still
   what a restore needs, together, as before. The restore test is unchanged.
2. **Disk:** room for three more copies of the database under `/opt/piano/data`. The database itself
   gets smaller with this version: stored key presses are compressed and the recordings leave it.
3. **The image:** `api/Dockerfile` now starts `FROM python:3.13-slim` (it was 3.12), and
   `requirements.txt` pins every package. `piano-api-redeploy` needs no change; its next build
   pulls the new base image, so the server needs the internet for that deploy, as it does for pip.
4. **The dev key:** the dev box reads attempts, the client log and recordings with a key made in
   the container, and `tools/dev_key.sh` does it over the deploy's ssh:
   `sudo -n docker ps --format '{{.Names}}'` (to find the `piano-api` container), then
   `sudo -n docker exec <piano-api container> python -m app.admin dev-key "dev box <hostname>"`
   (also `dev-keys` and `revoke-dev-key NAME`). If the deploy account's sudo rule doesn't cover
   `docker ps` and `docker exec` on that container without a password, either add them or tell us
   the container's name and run the `dev-key` command once by hand; the key it prints goes in
   `~/.config/piano-master/dev-key` on the dev box (mode 600). The same `python -m app.admin`
   entry point as `reset-pin` and `skill-token`; it needs no secret in the environment.

**To go back to a snapshot** (for the server's docs, beside the restore procedure): stop
`piano-api`; move `piano.db`, `piano.db-wal` and `piano.db-shm` aside; copy
`snapshots/piano-schemaNNN-<time>.db` in as `piano.db`, owned by the container's user; deploy the
app version from before the migration (`tools/deploy.sh` from that commit); check `/api/health`.
`library/` and `staging/` stay as they are, so songs approved since the snapshot need approving
again if their records are gone.
