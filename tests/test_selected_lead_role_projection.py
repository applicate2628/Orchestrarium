"""Pure receiving plan proof: no installed profile or supplier files are opened."""
import hashlib
import json

import pytest

from test_global_nonlead_receipt import ROOT, _installer

POLICY = "shared/role-routing-policy.v1.json"
MANIFEST = "shared/orchestrarium-role-manifest.json"
KEY = ".agents/skills/lead"


def wire(value):
    return json.dumps(value, separators=(",", ":")).encode()


def sha(value):
    return hashlib.sha256(value).hexdigest()


def pair(label):
    policy = wire({"schemaVersion": 1, "example": label})
    manifest = wire({"schemaVersion": 2, "packRevision": "plan-fixture", "roles": {},
                     "policySha256": sha(policy)})
    return policy, manifest


def tree(companions, resolver):
    return tuple(sorted((("shared", "directory"), ("scripts", "directory"),
                         ("scripts/resolve-agents-mode.py", sha(resolver)),
                         (POLICY, sha(companions[0])), (MANIFEST, sha(companions[1])))))


def endpoint(impl, members):
    values = dict(members)
    return {"treeSha256": impl._tree_manifest_sha256(members),
            "policySha256": values[POLICY], "manifestSha256": values[MANIFEST]}


def supplier(impl, *rows):
    return {"schema": "orche.selected-lead-role-projections.v1",
            "relations": [{"predecessor": endpoint(impl, before), "successor": endpoint(impl, after)}
                          for before, after in rows]}


def observed(impl, codec, members, roles):
    canonical = impl._lead_receipt_bytes(impl._tree_manifest_sha256(members))
    receipt_key = ".agents/skills/" + impl._LEAD_RECEIPT_NAME
    aggregate = codec.encode_record(
        {**{KEY + "/" + k: v for k, v in members if v != "directory"},
         receipt_key: sha(canonical), ".agents/skills/other/SKILL.md": sha(b"keep")},
        "codex", "global",
        directories=[KEY, *(KEY + "/" + k for k, v in members if v == "directory")])
    return {"canonical_receipt": canonical, "provider_receipt": aggregate,
            "installed_manifest": members, "installed_pair": roles}


@pytest.fixture(scope="module")
def fixture():
    impl = _installer()
    codec = impl._provider_ownership_module(ROOT)
    before_pair, next_pair, stock_pair = pair("old"), pair("advisory"), pair("stock")
    before, after, stock = tree(before_pair, b"old"), tree(next_pair, b"new"), tree(stock_pair, b"new")
    args = dict(codec=codec, legacy_selected=True, key=KEY,
                receipt_key=".agents/skills/" + impl._LEAD_RECEIPT_NAME,
                supplier_record=wire(supplier(impl, (before, after))),
                stock_manifest=stock, projected_pair=next_pair,
                **observed(impl, codec, before, before_pair))
    return impl, args, before, after


def test_only_exact_authored_pair_is_planned_under_existing_receipts(fixture):
    impl, args, before, after = fixture
    planned = impl._plan_selected_lead_role_projection(**args)
    assert not planned.already_current
    assert planned.previous_tree_sha256 == impl._tree_manifest_sha256(before)
    assert planned.projected_tree_sha256 == impl._tree_manifest_sha256(after)
    assert planned.manifest == after
    assert dict(planned.members) == dict(zip((POLICY, MANIFEST), args["projected_pair"]))
    assert dict(planned.manifest)["scripts/resolve-agents-mode.py"] == dict(args["stock_manifest"])["scripts/resolve-agents-mode.py"]


def test_exact_successor_is_noop_even_after_two_distinct_admitted_origins(fixture):
    impl, args, before, after = fixture
    additional = tree(args["installed_pair"], b"another admitted origin")
    changed = dict(args,
        supplier_record=wire(supplier(impl, (before, after), (additional, after))),
        **observed(impl, args["codec"], after, args["projected_pair"]))
    planned = impl._plan_selected_lead_role_projection(**changed)
    assert planned.already_current and planned.manifest == after
    assert planned.previous_tree_sha256 == planned.projected_tree_sha256


def test_ordinary_stock_no_data_is_not_a_legacy_plan(fixture):
    impl, args, _, _ = fixture
    assert impl._plan_selected_lead_role_projection(**dict(args, legacy_selected=False,
            supplier_record=None, canonical_receipt=None, provider_receipt=None,
            installed_manifest=(), installed_pair=None, stock_manifest=(), projected_pair=None)) is None


@pytest.mark.parametrize(("fault", "stable_id"), [
    ("missing-supplier", "E_CANONICAL_LEAD_ROLE_PROJECTION_INVALID"),
    ("foreign-field", "E_CANONICAL_LEAD_ROLE_PROJECTION_INVALID"),
    ("duplicate-key", "E_CANONICAL_LEAD_ROLE_PROJECTION_INVALID"),
    ("missing-receipt", "E_PROVIDER_RECEIPT_INVALID"),
    ("stale-canonical", "E_CANONICAL_SKILLS_RECEIPT_DRIFT"),
    ("stale-provider", "E_PROVIDER_RECEIPT_DRIFT"),
    ("stale-provider-at-successor", "E_PROVIDER_RECEIPT_DRIFT"),
    ("installed-companion-drift", "E_CANONICAL_LEAD_ROLE_PROJECTION_INVALID"),
    ("unsupported-tree", "E_CANONICAL_LEAD_ROLE_PROJECTION_INVALID"),
    ("duplicate-origin", "E_CANONICAL_LEAD_ROLE_PROJECTION_INVALID"),
    ("conflicting-endpoint", "E_CANONICAL_LEAD_ROLE_PROJECTION_INVALID"),
    ("missing-projected-pair", "E_CANONICAL_LEAD_ROLE_PROJECTION_INVALID"),
    ("invalid-projected-policy", "E_CANONICAL_LEAD_ROLE_PROJECTION_INVALID"),
    ("missing-stock-companion", "E_CANONICAL_LEAD_ROLE_PROJECTION_INVALID"),
    ("cross-paired-projection", "E_CANONICAL_LEAD_ROLE_PROJECTION_INVALID"),
    ("wrong-successor-tree", "E_CANONICAL_LEAD_ROLE_PROJECTION_INVALID"),
])
def test_explicit_legacy_refuses_instead_of_falling_to_stock(fixture, fault, stable_id):
    impl, args, before, after = fixture
    check = dict(args)
    row = supplier(impl, (before, after))
    codec = args["codec"]
    if fault == "missing-supplier":
        check["supplier_record"] = None
    elif fault == "foreign-field":
        row["relations"][0]["sourcePath"] = "unused"
        check["supplier_record"] = wire(row)
    elif fault == "duplicate-key":
        check["supplier_record"] = args["supplier_record"].replace(b'{"schema":', b'{"schema":null,"schema":')
    elif fault == "missing-receipt":
        check["provider_receipt"] = None
    elif fault == "stale-canonical":
        check["canonical_receipt"] = impl._lead_receipt_bytes("a" * 64)
    elif fault == "stale-provider":
        alter = codec.decode_record(args["provider_receipt"], "codex", "global")
        del alter["files"][KEY + "/" + POLICY]
        check["provider_receipt"] = codec.serialize_record(alter, "codex", "global")
    elif fault == "stale-provider-at-successor":
        check.update(observed(impl, codec, after, args["projected_pair"]))
        check["provider_receipt"] = args["provider_receipt"]
    elif fault == "installed-companion-drift":
        check["installed_pair"] = pair("not the received bytes")
    elif fault == "unsupported-tree":
        check.update(observed(impl, codec, tree(args["installed_pair"], b"not an admitted origin"), args["installed_pair"]))
    elif fault == "duplicate-origin":
        check["supplier_record"] = wire(supplier(impl, (before, after), (before, after)))
    elif fault == "conflicting-endpoint":
        check["supplier_record"] = wire(supplier(impl, (before, after), (after, before)))
    elif fault == "missing-projected-pair":
        check["projected_pair"] = None
    elif fault == "invalid-projected-policy":
        invalid = b"not a policy object"
        manifest = json.loads(args["projected_pair"][1])
        manifest["policySha256"] = sha(invalid)
        malformed = (invalid, wire(manifest))
        check["projected_pair"] = malformed
        check["supplier_record"] = wire(supplier(impl, (before, tree(malformed, b"new"))))
    elif fault == "missing-stock-companion":
        check["stock_manifest"] = tuple(kv for kv in args["stock_manifest"] if kv[0] != MANIFEST)
    elif fault == "cross-paired-projection":
        crossed = (args["projected_pair"][0], args["installed_pair"][1])
        check["projected_pair"] = crossed
        check["supplier_record"] = wire(supplier(impl, (before, tree(crossed, b"new"))))
    elif fault == "wrong-successor-tree":
        check["supplier_record"] = wire(supplier(impl, (before, tree(args["projected_pair"], b"not the sealed candidate"))))
    with pytest.raises(impl._InstallFailure) as error:
        impl._plan_selected_lead_role_projection(**check)
    assert error.value.stable_id == stable_id
