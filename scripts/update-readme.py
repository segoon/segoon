import json
import os
import re
import subprocess
from pathlib import Path


def render(markdown, repos):
    output = []
    topic = None
    for line in markdown.splitlines(keepends=True):
        marker = line.strip()
        match = re.fullmatch(r"<!--\s*topic:\s*([a-z0-9-]+)\s*-->", marker)
        if match and topic is None:
            topic = match[1]
            output.append(line)
            newline = "\r\n" if line.endswith("\r\n") else "\n"
        elif marker == "<!-- /topic -->" and topic is not None:
            for repo in repos:
                if repo["fork"] or repo["archived"] or topic not in repo["topics"]:
                    continue
                link = f'- [{repo["name"]}]({repo["html_url"]})'
                description = (repo["description"] or "").strip()
                output.append(link + (f" — {description}" if description else "") + newline)
            output.append(line)
            topic = None
        elif re.match(r"<!--\s*/?topic\b", marker):
            raise ValueError(f"Invalid topic marker: {marker}")
        elif topic is None:
            output.append(line)
    if topic is not None:
        raise ValueError(f"Missing closing marker for {topic}")
    return "".join(output)


if __name__ == "__main__":
    owner = os.environ["GITHUB_REPOSITORY_OWNER"]
    data = subprocess.check_output([
        "gh", "api", "--paginate", f"users/{owner}/repos?per_page=100",
        "--jq", ".[] | @json",
    ])
    repos = sorted(map(json.loads, data.splitlines()), key=lambda r: r["name"].casefold())
    readme = Path("README.md")
    updated = render(readme.read_bytes().decode(), repos)
    readme.write_bytes(updated.encode())
