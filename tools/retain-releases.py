#!/usr/bin/env python3
"""Keep the current and two prior published versions of each ID CRM channel."""
import argparse
import json
import re
import subprocess


def api(*args):
    return subprocess.check_output(["gh", "api", *args], text=True)


def retention_plan(repo, releases):
    channels = {}
    for release in releases:
        if release["draft"] or release["prerelease"]:
            continue
        tag = release["tag_name"]
        if repo == "zhenya-coder/id-crm-installers":
            match = re.fullmatch(r"(android|desktop)-v(\d+)\.(\d+)\.(\d+)", tag)
            if not match:
                continue
            channel = match[1]
            order = tuple(map(int, match.groups()[1:]))
        elif tag.startswith("web-"):
            channel, order = "web", (release["published_at"], release["id"])
        else:
            continue
        channels.setdefault(channel, []).append((order, release))
    expired = []
    for channel, versions in sorted(channels.items()):
        ordered = [r for _, r in sorted(versions, key=lambda pair: pair[0], reverse=True)]
        print(channel, "keep", ", ".join(r["tag_name"] for r in ordered[:3]), flush=True)
        expired.extend(ordered[3:])
    return expired


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", choices=["zhenya-coder/id-crm-installers", "zhenya-coder/id-crm.ru"])
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    pages = json.loads(api("--paginate", "--slurp", f"repos/{args.repo}/releases?per_page=100"))
    for item in retention_plan(args.repo, [r for page in pages for r in page]):
        print("Remove release" if args.apply else "Would remove", item["tag_name"], flush=True)
        if args.apply:
            api("--method", "DELETE", f"repos/{args.repo}/releases/{item['id']}")
