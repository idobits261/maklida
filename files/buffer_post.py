#!/usr/bin/env python3
"""Post a photo carousel to ONE TikTok channel of the second Buffer account (GraphQL API).
Key: env BUFFER_WOOD_KEY (GitHub Actions repo secret). Never commit a key.

  python3 buffer_post.py channels
  python3 buffer_post.py post <channel name> <spec_json> <img1_url,img2_url,...> <dueAt ISO with offset | now>
"""
import json, os, sys, urllib.request

API = "https://api.buffer.com"


class Enum(str):
    pass


def lit(v):
    if isinstance(v, Enum):
        return str(v)
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, list):
        return "[" + ", ".join(lit(x) for x in v) + "]"
    if isinstance(v, dict):
        return "{" + ", ".join(f"{k}: {lit(x)}" for k, x in v.items()) + "}"
    raise TypeError(v)


def gql(query):
    headers = {"Content-Type": "application/json", "Authorization": "Bearer " + os.environ["BUFFER_WOOD_KEY"]}
    req = urllib.request.Request(API, data=json.dumps({"query": query}).encode(), headers=headers)
    with urllib.request.urlopen(req, timeout=60) as r:
        out = json.load(r)
    if out.get("errors"):
        raise RuntimeError(json.dumps(out["errors"], ensure_ascii=False))
    return out["data"]


def channels():
    orgs = gql("query { account { organizations { id name } } }")["account"]["organizations"]
    res = []
    for o in orgs:
        q = 'query { channels(input: {organizationId: %s}) { id name service } }' % json.dumps(o["id"])
        res += gql(q)["channels"]
    return res


def norm(s):
    return "".join(c for c in s.lower() if c.isalnum())


def post(channel, spec_path, media, due_at):
    match = [c for c in channels() if c["service"] == "tiktok" and norm(c["name"]) == norm(channel)]
    if len(match) != 1:
        print(f"channel {channel!r}: {len(match)} matches - nothing posted")
        sys.exit(1)
    spec = json.load(open(spec_path))
    inp = {"text": spec["caption"], "channelId": match[0]["id"], "schedulingType": Enum("automatic"),
           "mode": Enum("shareNow") if due_at == "now" else Enum("customScheduled"),
           "assets": [{"image": {"url": u}} for u in media.split(",")],
           "metadata": {"tiktok": {"title": spec["title"][:90]}}}
    if due_at != "now":
        inp["dueAt"] = due_at
    q = ("mutation { createPost(input: %s) { ... on PostActionSuccess { post { id status dueAt } } "
         "... on MutationError { message } } }") % lit(inp)
    r = gql(q)["createPost"]
    print(json.dumps([channel, r], ensure_ascii=False))
    if "message" in r:
        sys.exit(1)


if __name__ == "__main__":
    if sys.argv[1] == "channels":
        print(json.dumps([{"name": c["name"], "service": c["service"]} for c in channels()], indent=1, ensure_ascii=False))
    elif sys.argv[1] == "post":
        post(*sys.argv[2:6])
