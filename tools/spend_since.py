"""Print every cost entry recorded since a time, straight from R2 (no full sync): python tools/spend_since.py 2026-12-03T21:40"""
import json
import os
import sys

import boto3

since = sys.argv[1] if len(sys.argv) > 1 else "2000"
s3 = boto3.client("s3", endpoint_url=os.environ["S3_ENDPOINT_URL"], aws_access_key_id=os.environ["S3_ACCESS_KEY_ID"],
                  aws_secret_access_key=os.environ["S3_SECRET_ACCESS_KEY"], region_name="auto")
b, pre = os.environ["S3_BUCKET"], os.environ.get("S3_PREFIX", "studio/")
keys, tok = [], None
while True:
    r = s3.list_objects_v2(Bucket=b, Prefix=pre + "episodes/", **({"ContinuationToken": tok} if tok else {}))
    keys += [o["Key"] for o in r.get("Contents", []) if o["Key"].endswith("/costs.json")]
    if not r.get("IsTruncated"):
        break
    tok = r["NextContinuationToken"]
tot = {}
for k in keys:
    d = json.loads(s3.get_object(Bucket=b, Key=k)["Body"].read())
    for e in d if isinstance(d, list) else d.get("entries", []):
        if e.get("ts", "") >= since:
            tot[e["kind"]] = tot.get(e["kind"], 0) + e["usd"]
            print(e["ts"], e.get("episode"), e["kind"], round(e["usd"], 3), e.get("purpose") or e.get("engine") or "", e.get("out", ""))
print("TOTAL since", since, {k: round(v, 2) for k, v in tot.items()})
