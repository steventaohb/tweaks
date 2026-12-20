#!/usr/bin/env python3
"""Prepare and privately publish one immutable WGGm sound-only candidate.

No promotion, replacement, or public release is performed.  The caller must
have already built and verified the Rootless package; this helper re-checks
source identity, the file manifest, all asset hashes, and GitHub API digests.
"""
from __future__ import annotations
import argparse, base64, hashlib, json, os, pathlib, re, subprocess, sys, urllib.parse, urllib.request

SHA40 = re.compile(r"^[0-9a-f]{40}$")
SUFFIX = re.compile(r"^merged-pagination-local-1-[0-9]+-[0-9]+$")
ASSET_RE = re.compile(r"^(?:wggm-0\.1-merged-pagination-local-1-[0-9]+-[0-9]+\.(?:deb|dylib|zip)|tests-merged-pagination-local-1-[0-9]+-[0-9]+\.log|test-results-merged-pagination-local-1-[0-9]+-[0-9]+\.json|build-merged-pagination-local-1-[0-9]+-[0-9]+\.log|sdk-syntax\.log|package-verification\.log|wggm-(?:arm64|arm64e)-[A-Za-z0-9]+\.log|verification-report-merged-pagination-local-1-[0-9]+-[0-9]+\.json|BUILD-IDENTITY\.txt|SOURCE-MANIFEST\.sha256|SHA256SUMS)$")


def die(message: str) -> "NoReturn":
    raise SystemExit(message)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def tree_manifest(root: pathlib.Path) -> list[tuple[str, int, str]]:
    """Manifest committed candidate files, never compiler-generated output."""
    repo = root.parent
    names = subprocess.check_output(
        ["git", "-C", str(repo), "ls-files", "--", root.name], text=True
    ).splitlines()
    out = []
    prefix = root.name + "/"
    for name in names:
        if not name.startswith(prefix):
            die("tracked source path escaped candidate root")
        p = repo / name
        rel = name[len(prefix):]
        out.append((rel, p.stat().st_size, sha(p.read_bytes())))
    return out


def manifest_text(root: pathlib.Path, source_sha: str) -> bytes:
    rows = [f"source_sha={source_sha}\n"]
    rows += [f"{digest}  {size}  {name}\n" for name, size, digest in tree_manifest(root)]
    return "".join(rows).encode()


def verify_before(root: pathlib.Path, before: pathlib.Path, source_sha: str) -> None:
    expected = json.loads(before.read_text())
    actual = tree_manifest(root)
    if expected.get("source_sha") != source_sha or expected.get("files") != [list(x) for x in actual]:
        die("source file/SHA manifest changed during build")


def write_identity(out: pathlib.Path, suffix: str, source_sha: str, workflow_sha: str,
                   run_id: str, attempt: str, source_tree_sha: str) -> None:
    text = (f"candidate=wggm-0.1-merged-pagination-local-1\nversion=0.1\n"
            f"release_suffix={suffix}\nsource_sha={source_sha}\n"
            f"source_tree_sha256={source_tree_sha}\nworkflow_sha={workflow_sha}\n"
            f"run_id={run_id}\nrun_attempt={attempt}\nrunner=ubuntu-24.04-x86_64\n"
            "package_scheme=rootless\npackage_architecture=iphoneos-arm64\n"
            "slices=arm64,arm64e\nsdk=iphoneos16.4\n"
            "macOS_fixtures=NOT_EXECUTED\nApple_runtime=NOT_EXECUTED\n"
            "device_tested=false\nnotification_filtering_implemented=false\n"
            "manual_copy_displayed_snapshot_only=true\nfile_export_implemented=false\n"
            "promotion=false\nin_place_replacement=false\n")
    (out / "BUILD-IDENTITY.txt").write_text(text)


def prepare(a: argparse.Namespace) -> None:
    root, out = pathlib.Path(a.source_root), pathlib.Path(a.evidence)
    if not SHA40.fullmatch(a.source_sha) or not SHA40.fullmatch(a.workflow_sha): die("invalid SHA")
    if not SUFFIX.fullmatch(a.suffix): die("invalid release suffix")
    if not root.is_dir() or not out.is_dir(): die("missing source/evidence directory")
    if os.environ.get("GITHUB_RUN_ID", a.run_id) != a.run_id: die("run id mismatch")
    verify_before(root, pathlib.Path(a.before_manifest), a.source_sha)
    commit = os.popen(f"git -C {root.as_posix()} rev-parse HEAD").read().strip()
    if commit != a.source_sha: die("checked-out source SHA mismatch")
    files = sorted(p.name for p in out.iterdir() if p.is_file())
    bad = [n for n in files if not ASSET_RE.fullmatch(n)]
    if bad: die("unexpected evidence file: " + ",".join(bad))
    required = {
        f"wggm-0.1-merged-pagination-local-1-{a.run_id}-{a.attempt}.deb",
        f"wggm-0.1-merged-pagination-local-1-{a.run_id}-{a.attempt}.dylib",
        f"wggm-0.1-merged-pagination-local-1-{a.run_id}-{a.attempt}.zip",
        f"tests-merged-pagination-local-1-{a.run_id}-{a.attempt}.log",
        f"test-results-merged-pagination-local-1-{a.run_id}-{a.attempt}.json",
        f"build-merged-pagination-local-1-{a.run_id}-{a.attempt}.log",
        f"verification-report-merged-pagination-local-1-{a.run_id}-{a.attempt}.json",
    }
    if not required.issubset(files): die("required private assets are missing")
    tree = manifest_text(root, a.source_sha)
    tree_sha = sha(tree)
    (out / "SOURCE-MANIFEST.sha256").write_bytes(tree)
    write_identity(out, a.suffix, a.source_sha, a.workflow_sha, a.run_id, a.attempt, tree_sha)
    payload = []
    for p in sorted(out.iterdir()):
        if p.is_file() and p.name != "SHA256SUMS": payload.append(f"{sha(p.read_bytes())}  {p.name}\n")
    (out / "SHA256SUMS").write_text("".join(payload))
    checks = {}
    for line in (out / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split("  ", 1)
        checks[name] = digest
        if sha((out / name).read_bytes()) != digest: die("local SHA256SUMS verification failed")
    if len(checks) != len([p for p in out.iterdir() if p.is_file()]) - 1: die("incomplete SHA256SUMS")
    print(json.dumps({"prepared": sorted(checks), "source_sha": a.source_sha,
                      "source_tree_sha256": tree_sha, "suffix": a.suffix}, sort_keys=True))


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs): return None


def publish(a: argparse.Namespace) -> None:
    out = pathlib.Path(a.evidence)
    token = os.environ.get("RELEASE_TOKEN")
    if not token: die("RELEASE_TOKEN is missing")
    base = "https://api.github.com/repos/steventaohb/deb"
    opener = urllib.request.build_opener(NoRedirect)
    def api(url, data=None, content_type="application/json", method=None):
        u = urllib.parse.urlsplit(url)
        if u.scheme != "https" or u.hostname not in {"api.github.com", "uploads.github.com"}:
            die("unexpected GitHub API host")
        if u.path != "/repos/steventaohb/deb" and not u.path.startswith("/repos/steventaohb/deb/"):
            die("unexpected GitHub API path")
        headers = {"Authorization": "Bearer " + token,
                   "Accept": "application/vnd.github+json",
                   "X-GitHub-Api-Version": "2022-11-28",
                   "User-Agent": "wggm-merged-pagination-local-1"}
        if data is not None: headers["Content-Type"] = content_type
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        with opener.open(req, timeout=120) as response:
            return json.load(response)
    repo = api(base)
    if repo.get("private") is not True: die("release repository is not private; refusing artifacts")
    suffix = a.suffix
    tag = "wechatgroupglobalmute-v0.1-" + suffix
    assets = {p.name: p.read_bytes() for p in sorted(out.iterdir()) if p.is_file()}
    release = api(base + "/releases", json.dumps({
        "tag_name": tag, "target_commitish": a.source_sha,
        "name": "WeChatGroupGlobalMute 0.1 " + suffix,
        "draft": True, "prerelease": True,
        "body": ("Private sound-only candidate only. Version remains 0.1; "
                 "Rootless arm64/arm64e package. 60 local tests and strict SDK "
                 "syntax were run. No macOS fixtures, Apple runtime, device test, "
                 "sound-only notification hook, file export, promotion, or replacement."),
    }).encode())
    if not release.get("draft") or not release.get("prerelease") or release.get("target_commitish") != a.source_sha:
        die("release identity verification failed")
    upload = release["upload_url"].split("{")[0]
    for name, data in assets.items():
        got = api(upload + "?name=" + urllib.parse.quote(name, safe=""), data, "application/octet-stream")
        expected = "sha256:" + sha(data)
        if got.get("digest") != expected or got.get("size") != len(data):
            die("GitHub asset digest verification failed for " + name)
    check = api(base + "/releases/" + str(release["id"]))
    if {x["name"] for x in check.get("assets", [])} != set(assets): die("release asset set mismatch")
    if api(base).get("private") is not True: die("repository privacy changed; refusing promotion")
    final = api(base + "/releases/" + str(release["id"]), json.dumps({"draft": False, "prerelease": True}).encode(), method="PATCH")
    if final.get("draft") or not final.get("prerelease"): die("private prerelease finalization failed")
    print(json.dumps({"release_id": release["id"], "tag": tag, "private": True,
                      "assets": sorted(assets)}, sort_keys=True))


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=("prepare", "publish"))
    p.add_argument("--source-root", default=".")
    p.add_argument("--evidence", required=True)
    p.add_argument("--before-manifest", default="source-manifest-before.json")
    p.add_argument("--source-sha", required=True)
    p.add_argument("--workflow-sha", default="0" * 40)
    p.add_argument("--run-id", required=True)
    p.add_argument("--attempt", required=True)
    p.add_argument("--suffix", required=True)
    a = p.parse_args()
    (prepare if a.mode == "prepare" else publish)(a)

if __name__ == "__main__":
    main()
