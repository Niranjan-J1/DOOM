# Cluster setup (WATcloud Slurm): Phase 2 training env

Set up in Bucket 2.5. All installs run on the **login node** (compute nodes have
unreliable internet). Code + venv live in `/home`, big files on the shared drive.

## Layout
```
~/nspire-doom/repo/          git clone of this repo
~/nspire-doom/.venv  ->      symlink to /mnt/wato-drive2/niran12/nspire-doom/venv (Python 3.10.12)
/mnt/wato-drive2/niran12/nspire-doom/
  wads/doom1.wad             official shareware v1.9 IWAD (D-013)
  wads/doom1_ndoom.wad       nDoom's bundled doom1.wad.tns, unchanged (D-013)
  runs/                      outputs (PNGs, logs, later checkpoints)
```
Override the data folder with `NSPIRE_DOOM_DATA=/some/path`.

## One-time setup
```bash
git clone https://github.com/Niranjan-J1/DOOM.git ~/nspire-doom/repo
# venv on the shared drive (PyTorch doesn't fit the /home quota), symlinked into ~
export PIP_CACHE_DIR=/mnt/wato-drive2/niran12/pip-cache
/usr/bin/python3 -m venv /mnt/wato-drive2/niran12/nspire-doom/venv
ln -s /mnt/wato-drive2/niran12/nspire-doom/venv ~/nspire-doom/.venv
source ~/nspire-doom/.venv/bin/activate
pip install --upgrade pip
pip install -r ~/nspire-doom/repo/phase2-agent/train/requirements.txt
```

## WADs (never committed)
- `doom1.wad`: Ubuntu package `doom-wad-shareware` 1.9.fixed-5. Check:
  4,196,020 bytes, MD5 `f0cefca49926d00903cf57551d901abe`, header `IWAD`.
- `doom1_ndoom.wad`: from the nDoom 2.4 zip, `nspire_wad/doom1.wad.tns`, renamed.
  3,399,094 bytes, header `PWAD` (shareware v1.8, sound removed).
- Compare: `python3 tools/wad_compare.py <doom1.wad> <doom1_ndoom.wad>` → `KEY LUMPS MATCH`.

## Every session
```bash
ssh -i ~/.ssh/id_ed25519 niran12@wato-login1.ext.watonomous.ca   # UW WiFi/VPN
source ~/nspire-doom/.venv/bin/activate
cd ~/nspire-doom/repo && git pull
cd phase2-agent/train
srun --time=0:15:00 python smoke_env.py
```
If `No module named 'vizdoom'`: the venv isn't active (`source` line above).

## Training (Bucket 2.9)
```bash
mkdir -p /mnt/wato-drive2/niran12/nspire-doom/runs          # once (Slurm log folder)
cd ~/nspire-doom/repo/phase2-agent/train
sbatch train.sbatch <run-name> [--total-tics N]             # starts a 2 h GPU job
squeue -u $USER                                             # is it queued/running?
tail -f /mnt/wato-drive2/niran12/nspire-doom/runs/slurm-<jobid>.out
python plot_curve.py /mnt/wato-drive2/niran12/nspire-doom/runs/<run-name>   # -> curve.png
```
Same `<run-name>` again resumes from `<run-name>/checkpoint.pt`.

### Troubleshooting
- Training log stuck after `device cuda | ...`, all processes at 0% CPU: two ViZDoom
  games got the same `+viz_instance_id` (check with `srun --jobid <id> --overlap ps -eo cmd | grep viz_instance_id`).
  Fixed in vec_env.py (games start 1.1 s apart, 60 s answer timeout), Bucket 2.9.
- Disk quota exceeded on pip install: venv lives on /mnt/wato-drive2 (see one-time setup).

### Long runs (chained jobs)
```bash
J1=$(sbatch --parsable train.sbatch full1 --total-tics 50000000)
sbatch --dependency=afterany:$J1 train.sbatch full1 --total-tics 50000000   # resumes full1
python plot_deaths.py /mnt/wato-drive2/niran12/nspire-doom/runs/full1      # -> deaths.png
```

### Export the policy to C (Bucket 2.12)
```bash
cd ~/nspire-doom/repo && python tools/export_c.py /mnt/wato-drive2/niran12/nspire-doom/runs/full1-dr
# laptop: scp .../runs/full1-dr/export/agent_net_*.h phase2-agent/device/ndoom/source/
```
