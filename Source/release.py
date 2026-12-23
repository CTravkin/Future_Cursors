"""Release metadata, verified build lookup and draft-only publication for GitHub Actions."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import time
import tomllib
from pathlib import Path
from urllib.parse import quote

VERSION = re.compile(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}")
PRODUCTS = {
    "Future": ("Future Cursors", ("Future Original", "Future Legacy")),
    "Poise": ("Poise Cursor", ("Poise",)),
}


def archive_names(version, edition):
    if not VERSION.fullmatch(version):
        raise ValueError("Expected a version such as 0.1.0")
    return {
        platform: f"{edition.replace(' ', '_')}_{platform}_{version}." + ("tar.gz" if platform == "Linux" else "zip")
        for platform in ("Windows", "Linux", "macOS")
    }


def product_for(tag, version):
    product, _, suffix = tag.partition("/")
    if product not in PRODUCTS or suffix != version or not VERSION.fullmatch(version):
        raise ValueError(f"Expected Future/{version} or Poise/{version}")
    return product


def previous_tag(releases, product, version):
    """Only published stable releases of the same product, ordered numerically."""
    stable = {r["tag_name"] for r in releases if not r["draft"] and not r["prerelease"]}
    current = tuple(map(int, version.split(".")))
    candidates = {}
    for tag in stable:
        prefix, _, suffix = tag.partition("/")
        if prefix == product and VERSION.fullmatch(suffix):
            key = tuple(map(int, suffix.split(".")))
            if key < current:
                candidates[key] = tag
    if candidates:
        return candidates[max(candidates)]
    # Single migration boundary. Bare version tags never trigger new releases.
    if product == "Future":
        if "1.17.8" not in stable or current <= (1, 17, 8):
            raise ValueError("Missing published Future baseline 1.17.8")
        return "1.17.8"
    return None


def api(endpoint):
    result = subprocess.check_output(["gh", "api", f"repos/{os.environ['GITHUB_REPOSITORY']}/{endpoint}"])
    return json.loads(result)


def verify_tag(tag, sha):
    # Recheck the remote ref in the write job in case it moved after resolution.
    ref = quote(f"refs/tags/{tag}", safe="")
    commit = api(f"commits/{ref}")
    if commit["sha"] != sha or not commit["commit"]["verification"]["verified"]:
        raise ValueError("Tag must still point to the verified release commit")


def verified_build(repo, sha, tag):
    runs = api(f"actions/workflows/build.yml/runs?head_sha={sha}&per_page=100")["workflow_runs"]
    eligible = [
        run for run in runs
        if run["head_sha"] == sha and (run["head_repository"] or {}).get("full_name") == repo
        and run["path"] == ".github/workflows/build.yml"
        and ((run["head_branch"] == "release" and run["event"] in ("push", "workflow_dispatch"))
             or (run["event"] == "workflow_dispatch" and run["head_branch"] == tag))
    ]
    if not eligible:
        raise ValueError("No build for the tagged commit. Run build.yml on release or the exact tag first.")
    run = max(eligible, key=lambda item: item["run_number"])
    if run["status"] != "completed" or run["conclusion"] != "success":
        raise ValueError(f"Build {run['id']} must finish successfully before drafting")
    path = f"actions/runs/{run['id']}"
    jobs = api(f"{path}/jobs?filter=latest&per_page=100")["jobs"]
    checked = {job["name"]: job for job in jobs if job["conclusion"] == "success"}
    if not {"build", "windows", "macos"} <= checked.keys():
        raise ValueError("Missing successful build, Windows or macOS check")
    build = checked["build"]
    attempt = build["run_attempt"]
    if any(checked[job]["run_attempt"] < attempt or checked[job]["started_at"] < build["completed_at"]
           for job in ("windows", "macos")):
        raise ValueError("Platform checks predate the selected build")
    if attempt > 1:
        # GitHub copies completed jobs into a retry with new IDs and attempt numbers,
        # but preserves their execution times. Only the original job uploaded packages.
        history = api(f"{path}/jobs?filter=all&per_page=100")
        if history["total_count"] != len(history["jobs"]):
            raise ValueError("Incomplete job history for the selected build")
        attempt = min(job["run_attempt"] for job in history["jobs"]
                      if job["name"] == "build" and job["conclusion"] == "success"
                      and job["started_at"] == build["started_at"] and job["completed_at"] == build["completed_at"])
    name = f"cursor-packages-{attempt}"
    artifacts = api(f"{path}/artifacts?name={name}")["artifacts"]
    if len(artifacts) != 1 or artifacts[0]["name"] != name or artifacts[0]["expired"]:
        raise ValueError("Missing or expired packages. Run build.yml again on the same commit.")
    artifact = artifacts[0]
    if artifact["workflow_run"]["head_sha"] != sha or artifact["workflow_run"]["id"] != run["id"]:
        raise ValueError("Artifact does not belong to the verified run")
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", artifact.get("digest") or ""):
        raise ValueError("Missing artifact digest")
    return run["id"], artifact["id"]


def packages(root, version, product):
    expected = {
        root / edition / name: (edition, platform)
        for _, editions in PRODUCTS.values() for edition in editions
        for platform, name in archive_names(version, edition).items()
    }
    if {p for p in root.rglob("*") if p.is_file()} != expected.keys():
        raise ValueError("Expected all nine archives from one build")
    assets = {}
    for path, (edition, platform) in expected.items():
        if path.is_symlink() or not path.stat().st_size:
            raise ValueError(f"Invalid archive: {path.name}")
        if edition in PRODUCTS[product][1]:
            with path.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            assets[path.name] = (f"{path}#{edition} for {platform}", f"sha256:{digest}")
    return assets


def missing_assets(release, tag, title, assets):
    if not release["draft"] or release["tag_name"] != tag or release["name"] != title:
        raise ValueError("Refusing to modify a published or mismatched release")
    missing = dict(assets)
    for item in release["assets"]:
        name = item["name"]
        if name not in missing or item["state"] != "uploaded" or item["digest"] != missing[name][1]:
            raise ValueError(f"Unexpected or mismatched asset: {name}")
        del missing[name]
    return [spec for spec, _ in missing.values()]


def draft(tag, version, build, product, root):
    assets = packages(root, version, product)
    title = f"{PRODUCTS[product][0]} {version} (build {build})"
    repo = os.environ["GITHUB_REPOSITORY"]
    pages = subprocess.check_output(["gh", "api", "--paginate", "--slurp", f"repos/{repo}/releases?per_page=100"])
    releases = [r for page in json.loads(pages) for r in page]
    verify_tag(tag, os.environ["GITHUB_SHA"])
    release = next((r for r in releases if r["tag_name"] == tag), None)
    if release is None:
        base = previous_tag(releases, product, version)
        notes = (["--generate-notes", "--notes-start-tag", base] if base
                 else ["--notes", "First release of Poise Cursor."])
        print(f"Notes baseline: {base or 'first release'}", flush=True)
        subprocess.run(["gh", "release", "create", tag, "--repo", repo, "--verify-tag",
                        "--draft", "--title", title, *notes], check=True)
        # Newly created drafts can take a few seconds to appear in the authenticated list.
        for delay in (0, 1, 2, 4, 8):
            if delay:
                time.sleep(delay)
            release = next((r for r in api("releases?per_page=100") if r["tag_name"] == tag), None)
            if release is not None:
                break
        else:
            raise ValueError(f"Created draft {tag} is not visible yet. Check GitHub before retrying.")
    endpoint = f"releases/{release['id']}"
    missing = missing_assets(api(endpoint), tag, title, assets)
    if missing:
        subprocess.run(["gh", "release", "upload", tag, "--repo", repo, *missing], check=True)
    if missing_assets(api(endpoint), tag, title, assets):
        raise ValueError("Incomplete draft upload")
    print(f"Verified {len(assets)} archives for {title}. Review notes and publish manually.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("metadata", "resolve", "draft"))
    args = parser.parse_args()
    with Path(__file__).with_name("theme.toml").open("rb") as stream:
        release = tomllib.load(stream)["release"]
    version, build = release["version"], release["build"]
    if not VERSION.fullmatch(version) or type(build) is not int or build < 1:
        raise ValueError("Invalid release version or build number in Source/theme.toml")
    if os.environ["GITHUB_REF_TYPE"] == "tag":
        tag = os.environ["GITHUB_REF_NAME"]
        product = product_for(tag, version)
    elif args.step != "metadata" or os.environ["GITHUB_REF"] != "refs/heads/release":
        raise ValueError("Expected a release branch build or a product tag")
    if args.step == "draft":
        draft(tag, version, build, product, Path(os.environ["RUNNER_TEMP"]) / "packages")
        return
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
        if args.step == "metadata":
            print(f"version={version}", file=output)
        else:
            sha = os.environ["GITHUB_SHA"]
            verify_tag(tag, sha)
            run, artifact = verified_build(os.environ["GITHUB_REPOSITORY"], sha, tag)
            print(f"Verified build {run}, artifact {artifact}, commit {sha}")
            print(f"run_id={run}\nartifact_id={artifact}", file=output)


if __name__ == "__main__":
    main()
