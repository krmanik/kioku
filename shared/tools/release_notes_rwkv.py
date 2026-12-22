"""Write the notes of one Kioku RWKV release (Markdown) to stdout: the template
release_rwkv.md with the version and the fork's release from shared/rwkv.env.
.github/workflows/release-rwkv.yml puts them on the draft release."""

import argparse
import pathlib
import re
import string
import urllib.parse

parser = argparse.ArgumentParser()
parser.add_argument("--version", required=True)
parser.add_argument("--repo", required=True, help="owner/name on GitHub")
args = parser.parse_args()

here = pathlib.Path(__file__).parent
env = dict(re.findall(r"^([A-Z_]+)=(.*)$", (here.parent / "rwkv.env").read_text(), re.M))
template = string.Template((here / "release_rwkv.md").read_text())
print(
    template.substitute(
        version=args.version,
        repo=args.repo,
        anki_repo=env["ANKI_REPO"],
        anki_tag=env["ANKI_TAG"],
        anki_tag_url=urllib.parse.quote(env["ANKI_TAG"], safe=""),
    ),
    end="",
)
