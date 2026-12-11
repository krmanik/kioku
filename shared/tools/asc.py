# /// script
# requires-python = ">=3.10"
# dependencies = ["cryptography"]
# ///
"""App Store Connect API calls for the scheduled TestFlight refresh
(.github/workflows/testflight.yml). Run with uv: uv run shared/tools/asc.py

  status   the newest processed build (version, build number, age in days)
           and the next free build number, as JSON
  publish  wait until an uploaded build is processed, set its What to Test,
           add it to the external group and submit it for Beta App Review

Never adds, invites or removes testers: the public link stays the only way
in.

Key: APP_STORE_KEY_ID, APP_STORE_ISSUER_ID from the environment or .env;
APP_STORE_KEY_PATH, default AuthKey_<key id>.p8 in the repository root.
"""

import argparse
import base64
import datetime
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature

ROOT = pathlib.Path(__file__).resolve().parents[2]
API = "https://api.appstoreconnect.apple.com"


def setting(name: str) -> str:
    value = os.environ.get(name)
    if not value and (ROOT / ".env").exists():
        for line in (ROOT / ".env").read_text().splitlines():
            if line.startswith(name + "="):
                value = line.split("=", 1)[1].strip().strip("\"'")
    if not value:
        sys.exit(f"{name} is not set")
    return value


KEY_ID = setting("APP_STORE_KEY_ID")
ISSUER = setting("APP_STORE_ISSUER_ID")
KEY = serialization.load_pem_private_key(
    pathlib.Path(
        os.environ.get("APP_STORE_KEY_PATH") or ROOT / f"AuthKey_{KEY_ID}.p8"
    ).read_bytes(),
    password=None,
)


def b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def token() -> str:
    """An ES256 JWT, valid for 10 minutes (a new one for every request)."""
    now = int(time.time())
    header = b64(json.dumps({"alg": "ES256", "kid": KEY_ID, "typ": "JWT"}).encode())
    claims = b64(json.dumps({"iss": ISSUER, "iat": now, "exp": now + 600,
                             "aud": "appstoreconnect-v1"}).encode())
    r, s = decode_dss_signature(
        KEY.sign(f"{header}.{claims}".encode(), ec.ECDSA(hashes.SHA256()))
    )
    return f"{header}.{claims}.{b64(r.to_bytes(32, 'big') + s.to_bytes(32, 'big'))}"


def call(method: str, path: str, body: dict | None = None,
         params: dict | None = None, ok: tuple = ()) -> dict:
    url = path if path.startswith("https:") else API + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(
        url, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {token()}",
                 "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            data = response.read()
    except urllib.error.HTTPError as error:
        detail = error.read().decode(errors="replace")
        if error.code in ok:
            return {"error": error.code, "detail": detail}
        sys.exit(f"{method} {path}: HTTP {error.code}\n{detail}")
    return json.loads(data) if data else {}


def app_id(bundle_id: str) -> str:
    apps = call("GET", "/v1/apps", params={"filter[bundleId]": bundle_id})["data"]
    if not apps:
        sys.exit(f"no app with bundle id {bundle_id} in App Store Connect")
    return apps[0]["id"]


def builds(app: str) -> list[dict]:
    """Every build of the app, newest first, with its version."""
    found = []
    url = "/v1/builds"
    params = {"filter[app]": app, "sort": "-uploadedDate", "limit": "200",
              "include": "preReleaseVersion",
              "fields[builds]": "version,uploadedDate,processingState,expired,preReleaseVersion",
              "fields[preReleaseVersions]": "version"}
    while url:
        page = call("GET", url, params=params)
        versions = {item["id"]: item["attributes"]["version"]
                    for item in page.get("included", [])}
        for build in page["data"]:
            attributes = build["attributes"]
            prerelease = build["relationships"]["preReleaseVersion"]["data"]
            found.append({"id": build["id"], "build": attributes["version"],
                          "version": versions.get(prerelease["id"]) if prerelease else None,
                          "uploaded": attributes["uploadedDate"],
                          "state": attributes["processingState"],
                          "expired": attributes["expired"]})
        url, params = page["links"].get("next"), None
    return found


def number(build: str) -> tuple[int, ...]:
    return tuple(int(part) for part in build.split("."))


def next_build(numbers: list[str]) -> str:
    """A build number above every uploaded one: 214 -> 214.1, 214.1 -> 214.2.
    Uploads from tools/testflight.sh use the commit count (a whole number),
    so the next release's build still sorts above these."""
    if not numbers:
        return "1"
    top = max(numbers, key=number)
    parts = number(top)
    return f"{parts[0]}.{parts[1] + 1 if len(parts) > 1 else 1}"


def status(args) -> None:
    app = app_id(args.bundle_id)
    every = builds(app)
    valid = [b for b in every if b["state"] == "VALID"]
    newest = valid[0] if valid else None
    if newest:
        uploaded = datetime.datetime.fromisoformat(newest["uploaded"])
        age = datetime.datetime.now(datetime.timezone.utc) - uploaded
        newest = {**newest, "age_days": round(age.total_seconds() / 86400, 1)}
    print(json.dumps({"newest": newest,
                      "next_build": next_build([b["build"] for b in every])}, indent=2))


def wait_for(what: str, minutes: float, check):
    deadline = time.time() + minutes * 60
    while True:
        result = check()
        if result:
            return result
        if time.time() > deadline:
            sys.exit(f"gave up waiting for {what} after {minutes} minutes")
        time.sleep(60)


def publish(args) -> None:
    app = app_id(args.bundle_id)
    notes = pathlib.Path(args.notes_file).read_text().strip()

    def processed():
        found = call("GET", "/v1/builds", params={
            "filter[app]": app, "filter[version]": args.build,
            "filter[preReleaseVersion.version]": args.version,
            "fields[builds]": "processingState"})["data"]
        if not found:
            print(f"{args.version} ({args.build}) not in App Store Connect yet")
            return None
        state = found[0]["attributes"]["processingState"]
        print(f"{args.version} ({args.build}): {state}")
        if state in ("FAILED", "INVALID"):
            sys.exit(f"Apple couldn't process the build: {state}")
        return found[0]["id"] if state == "VALID" else None

    build = wait_for("processing", args.wait_minutes, processed)

    def beta_state():
        detail = call("GET", f"/v1/builds/{build}/buildBetaDetail")["data"]
        state = detail["attributes"]["externalBuildState"]
        print(f"external state: {state}")
        return None if state == "PROCESSING" else state

    state = wait_for("the beta details", 30, beta_state)
    if state == "MISSING_EXPORT_COMPLIANCE":
        sys.exit("the build has no export compliance answer "
                 "(ITSAppUsesNonExemptEncryption in Info.plist)")

    # What to Test, in every language it has (en-US if none)
    localizations = call("GET", f"/v1/builds/{build}/betaBuildLocalizations")["data"]
    for item in localizations:
        call("PATCH", f"/v1/betaBuildLocalizations/{item['id']}", {"data": {
            "type": "betaBuildLocalizations", "id": item["id"],
            "attributes": {"whatsNew": notes}}})
    if not localizations:
        call("POST", "/v1/betaBuildLocalizations", {"data": {
            "type": "betaBuildLocalizations",
            "attributes": {"locale": "en-US", "whatsNew": notes},
            "relationships": {"build": {"data": {"type": "builds", "id": build}}}}})
    print("What to Test set")

    groups = call("GET", "/v1/betaGroups", params={
        "filter[app]": app, "filter[name]": args.group,
        "fields[betaGroups]": "name,isInternalGroup"})["data"]
    groups = [g for g in groups if g["attributes"]["name"] == args.group]
    if not groups or groups[0]["attributes"]["isInternalGroup"]:
        sys.exit(f"no external TestFlight group named {args.group!r}")
    call("POST", f"/v1/betaGroups/{groups[0]['id']}/relationships/builds",
         {"data": [{"type": "builds", "id": build}]})
    print(f"added to {args.group!r}")

    state = beta_state()
    if state == "READY_FOR_BETA_SUBMISSION":
        call("POST", "/v1/betaAppReviewSubmissions", {"data": {
            "type": "betaAppReviewSubmissions",
            "relationships": {"build": {"data": {"type": "builds", "id": build}}}}})
        print("submitted for Beta App Review; testers get it once Apple approves it")
    else:
        print(f"no review submission needed ({state})")


parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
parser.add_argument("--bundle-id", default="io.ankidesk.kioku")
commands = parser.add_subparsers(required=True)
command = commands.add_parser("status")
command.set_defaults(run=status)
command = commands.add_parser("publish")
command.add_argument("--version", required=True)
command.add_argument("--build", required=True)
command.add_argument("--group", default="Public testers")
command.add_argument("--notes-file", required=True, help="What to Test, plain text")
command.add_argument("--wait-minutes", type=float, default=90)
command.set_defaults(run=publish)
args = parser.parse_args()
args.run(args)
