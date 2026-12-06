"""Build the site in release mode with Trunk and deploy dist/ to the GCP VM."""

import argparse
import os
import shlex
import subprocess
import sys
import tarfile
from io import BytesIO
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parent.parent
DIST_DIR = REPO_ROOT / "dist"
EXCLUDED_NAMES = {".trunk-lock"}


def run(cmd: list[str], *, input_bytes: bytes | None = None, cwd: Path | None = None) -> None:
    print(f"+ {' '.join(shlex.quote(c) for c in cmd)}")
    subprocess.run(cmd, check=True, input=input_bytes, cwd=cwd)


def is_truthy(val: str) -> bool:
    return val.strip().lower() in {"1", "true", "yes"}


def build_dist_tarball(dist_dir: Path) -> bytes:
    buf = BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        for path in sorted(dist_dir.rglob("*")):
            rel = path.relative_to(dist_dir)
            if any(part in EXCLUDED_NAMES for part in rel.parts):
                continue
            tf.add(path, arcname=str(rel), recursive=False)
    return buf.getvalue()


def build_remote_deploy_command(remote_dir: str, owner: str, use_sudo: bool, container: str) -> str:
    sudo = "sudo -n " if use_sudo else ""
    q_dir = shlex.quote(remote_dir)
    stage_dir = "/tmp/gabuzando-release-staging"
    q_stage = shlex.quote(stage_dir)

    steps = [
        "set -euo pipefail",
        f"rm -rf {q_stage}",
        f"mkdir -p {q_stage}",
        f"tar -xzf - -C {q_stage}",
        f"{sudo}mkdir -p {q_dir}",
        f"{sudo}find {q_dir} -mindepth 1 -maxdepth 1 -exec rm -rf {{}} +",
        f"{sudo}cp -a {q_stage}/. {q_dir}/",
    ]
    if owner:
        steps.append(f"{sudo}chown -R {shlex.quote(owner)} {q_dir}")
    steps.append(f"rm -rf {q_stage}")
    if container:
        steps.append(f"docker exec {shlex.quote(container)} nginx -s reload")
    return " && ".join(steps)


def deploy_via_gcloud(tar_bytes: bytes, remote_cmd: str, dry_run: bool) -> None:
    instance = os.environ["GCP_INSTANCE"].strip()
    zone = os.environ.get("GCP_ZONE", "").strip()
    project = os.environ.get("GCP_PROJECT", "").strip()
    use_iap = is_truthy(os.environ.get("GCP_USE_IAP", ""))

    flags: list[str] = []
    if zone:
        flags.extend(["--zone", zone])
    if project:
        flags.extend(["--project", project])
    if use_iap:
        flags.append("--tunnel-through-iap")

    ssh_passthrough = ["--", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10"]

    if dry_run:
        run(["gcloud", "compute", "ssh", instance, *flags, "--command", "echo connected", *ssh_passthrough])
        print(f"[dry-run] Would upload {len(tar_bytes)} bytes to {instance} and run:\n  {remote_cmd}")
        return

    run(
        ["gcloud", "compute", "ssh", instance, *flags, "--command", remote_cmd, *ssh_passthrough],
        input_bytes=tar_bytes,
    )


def deploy_via_ssh(tar_bytes: bytes, remote_cmd: str, dry_run: bool) -> None:
    host = os.environ["GCP_HOST"].strip()
    user = os.environ.get("GCP_USER", "").strip()
    port = os.environ.get("GCP_PORT", "22").strip() or "22"
    key_path = os.path.expanduser(os.environ.get("GCP_SSH_KEY_PATH", "").strip())

    target = f"{user}@{host}" if user else host
    ssh_opts = ["-p", port, "-o", "BatchMode=yes", "-o", "ConnectTimeout=10"]
    if key_path:
        if not Path(key_path).exists():
            raise FileNotFoundError(f"SSH key not found: {key_path}")
        ssh_opts.extend(["-i", key_path])

    if dry_run:
        run(["ssh", *ssh_opts, target, "echo connected"])
        print(f"[dry-run] Would upload {len(tar_bytes)} bytes to {target} and run:\n  {remote_cmd}")
        return

    run(["ssh", *ssh_opts, target, remote_cmd], input_bytes=tar_bytes)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build release bundle and deploy to GCP.")
    parser.add_argument("--skip-build", action="store_true", help="Skip `trunk build --release` and upload existing dist/.")
    parser.add_argument("--dry-run", action="store_true", help="Build and test connection without modifying remote files.")
    args = parser.parse_args()

    env_path = REPO_ROOT / ".env"
    if not env_path.exists():
        print(f"Missing {env_path}. Copy .env.example to .env and fill in your GCP details.", file=sys.stderr)
        return 1

    load_dotenv(env_path)

    remote_dir = os.environ.get("GCP_REMOTE_HTML_DIR", "").strip()
    if not remote_dir:
        print("GCP_REMOTE_HTML_DIR is not set in .env.", file=sys.stderr)
        return 1

    owner = os.environ.get("GCP_REMOTE_OWNER", "").strip()
    use_sudo = is_truthy(os.environ.get("GCP_USE_SUDO", ""))
    container = os.environ.get("GCP_DOCKER_CONTAINER", "").strip()

    if not args.skip_build:
        print("1/3 Building release bundle with Trunk...")
        run(["trunk", "build", "--release"], cwd=REPO_ROOT)
    else:
        print("1/3 Skipping build (--skip-build).")

    if not DIST_DIR.is_dir():
        print(f"Build output directory not found: {DIST_DIR}", file=sys.stderr)
        return 1

    print("2/3 Packaging dist/ (including text/ and assets)...")
    tar_bytes = build_dist_tarball(DIST_DIR)
    print(f"Packaged {len(tar_bytes) / 1024:.1f} KiB.")

    remote_cmd = build_remote_deploy_command(remote_dir, owner, use_sudo, container)

    print("3/3 Uploading and deploying to GCP...")
    if os.environ.get("GCP_INSTANCE", "").strip():
        deploy_via_gcloud(tar_bytes, remote_cmd, args.dry_run)
    elif os.environ.get("GCP_HOST", "").strip():
        deploy_via_ssh(tar_bytes, remote_cmd, args.dry_run)
    else:
        print("Set either GCP_INSTANCE (gcloud mode) or GCP_HOST (SSH mode) in .env.", file=sys.stderr)
        return 1

    print("Release complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
