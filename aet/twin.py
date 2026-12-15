"""Compile explicitly approved interaction contracts into a local Web Twin."""

import re

from aet.rendering import page, text
from aet.storage import AetError

_SCRIPT = """
const cards = [...document.querySelectorAll('[data-state]')];
const stage = document.querySelector('[data-stage]');
function openState(id, focus) {
  for (const card of cards) {
    card.hidden = card.dataset.state !== id;
    if (!card.hidden && focus) card.querySelector('h2').focus();
  }
}
stage.addEventListener('click', (event) => {
  const action = event.target.closest('button[data-go]');
  if (action) openState(action.dataset.go, true);
});
"""


_COLOR = re.compile(r"#[0-9a-fA-F]{6}")
_COLOR_TOKENS = {"surface": "#ffffff", "text": "#172625",
                 "accent": "#145e52", "on_accent": "#ffffff"}


def tokens(spec: dict) -> dict:
    provided = spec.get("tokens", {})
    if provided.keys() - (_COLOR_TOKENS.keys() | {"radius_dp"}):
        raise AetError("Unknown Web Twin token.")
    values = {**_COLOR_TOKENS, "radius_dp": 12, **provided}
    for key in _COLOR_TOKENS:
        if not isinstance(values[key], str) or not _COLOR.fullmatch(values[key]):
            raise AetError(f"Expected a six-digit sRGB color for {key}.")
    radius = values["radius_dp"]
    if type(radius) is not int or not 0 <= radius <= 32:
        raise AetError("Radius token must be an integer between zero and 32.")
    return values


def handoff(spec: dict) -> dict:
    states = model(spec)
    return {"specification_id": spec["id"], "approval_reference": spec["approval_reference"],
            "tokens": tokens(spec), "requirements": spec.get("requirements", []),
            "components": spec.get("components", []),
            "interaction_states": list(states.values()),
            "acceptance_criteria": spec.get("acceptance_criteria", []),
            "target": "native-android"}


def model(spec: dict) -> dict:
    if spec.get("schema_version") != "1.0" or not spec.get("approval_reference"):
        raise AetError("Web Twin requires specification version 1.0 and a recorded approval reference.")
    tokens(spec)
    states = spec.get("states", [])
    indexed = {state["id"]: state for state in states}
    if not states or len(indexed) != len(states) or spec.get("initial_state") not in indexed:
        raise AetError("Twin states must have unique IDs and a valid initial state.")
    for state in states:
        actions = state.get("actions", [])
        if len({action["id"] for action in actions}) != len(actions):
            raise AetError("Twin state action IDs must be unique.")
        if any(action["target"] not in indexed for action in actions):
            raise AetError("Twin action points to an unknown state.")
    return indexed


def render(spec: dict) -> str:
    states = model(spec)
    cards = []
    for state in states.values():
        hidden = "" if state["id"] == spec["initial_state"] else " hidden"
        buttons = "".join(
            f'<button type="button" data-go="{text(action["target"])}">{text(action["label"])}</button>'
            for action in state.get("actions", [])
        )
        cards.append(f'<section data-state="{text(state["id"])}"{hidden}>'
                     f'<h2 tabindex="-1">{text(state["title"])}</h2><p>{text(state["body"])}</p>{buttons}</section>')
    design = tokens(spec)
    css = (
        f'[data-state] {{background:{design["surface"]}; color:{design["text"]}; '
        f'border-radius:{design["radius_dp"]}px}}'
        f'[data-state] button {{background:{design["accent"]}; color:{design["on_accent"]}}}'
    )
    return page(spec["title"], f'<div data-stage>{"".join(cards)}</div>', _SCRIPT, styles=css)


def execute(spec: dict, scenario: dict, fixture_digest: str) -> dict:
    states = model(spec)
    state = spec["initial_state"]
    visited = [state]
    failed = []
    for step in scenario["steps"]:
        target = next((action["target"] for action in states[state].get("actions", [])
                       if action["id"] == step), None)
        if target is None:
            failed.append(f"Action {step} is unavailable in state {state}.")
            break
        state = target
        visited.append(state)
    for assertion in scenario["assertions"]:
        prefix, _, value = assertion.partition(":")
        if prefix == "state" and value == state:
            continue
        if prefix == "title" and value == states[state]["title"]:
            continue
        failed.append(f"Assertion failed: {assertion}")
    unsupported = scenario["given"] or scenario.get("fixture_path") or scenario.get("device_profile_ids")
    return {"scenario_id": scenario["id"], "fixture_digest": fixture_digest, "visited": visited,
            "target": "web-twin-model", "failures": failed,
            "status": "not_measured" if unsupported else ("failed" if failed else "passed"),
            **({"reason": "The twin model cannot apply external fixture, device or precondition constraints."}
               if unsupported else {})}
