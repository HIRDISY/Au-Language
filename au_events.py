"""Au 0.2 numeric intent: in-memory event barriers and cancellation."""
import argparse
import copy
import json
from pathlib import Path
from au_tools import validate, Unclear
from simulate import condition

EVENTS = ("download", "render", "export")

def validate_v2(program):
    """Preserve 0.1 opcodes and bounds; add [4,event_id]."""
    budget = [256]
    def adapt(rows, depth=0):
        if depth > 16 or not isinstance(rows, list):
            raise Unclear("invalid sequence")
        out = []
        for row in rows:
            budget[0] -= 1
            if budget[0] < 0 or not isinstance(row, list) or not row or type(row[0]) is not int:
                raise Unclear("invalid statement")
            if row[0] == 4:
                if len(row) != 2 or type(row[1]) is not int or row[1] not in range(len(EVENTS)):
                    raise Unclear("invalid event")
                out.append([2, [1]])  # Same structural bound as a simple wait.
            elif row[0] == 3 and len(row) == 4:
                out.append([3, row[1], adapt(row[2], depth+1), adapt(row[3], depth+1)])
            else:
                out.append(row)
        return out
    validate(adapt(program))
    return program

def facts_checked(facts):
    if not isinstance(facts, (list, tuple)) or any(type(x) is not int or x not in (1, 2) for x in facts):
        raise Unclear("invalid facts")
    return set(facts)

def revisions_checked(revisions):
    if not isinstance(revisions, (list, tuple)) or len(revisions) != len(EVENTS) or any(type(x) is not int or x < 0 for x in revisions):
        raise Unclear("invalid event revisions")
    return tuple(revisions)

class EventWorld:
    """No OS, clock, network, or event hooks; caller supplies snapshots."""
    def __init__(self, program, revisions=(0, 0, 0)):
        self.todo = copy.deepcopy(validate_v2(program))
        self.revisions = revisions_checked(revisions)
        self.lights = [False, True]
        self.trace = []
        self.barrier = None
        self.status = "ready"

    def cancel(self):
        if self.status not in ("done", "cancelled"):
            self.todo.clear()
            self.barrier = None
            self.status = "cancelled"
            self.trace.append(["cancelled"])
        return self.status

    def tick(self, facts=(), revisions=None):
        if self.status in ("done", "cancelled"):
            return self.status
        state = facts_checked(facts)
        revs = revisions_checked(self.revisions if revisions is None else revisions)
        if any(a < b for a, b in zip(revs, self.revisions)):
            raise Unclear("event revisions moved backwards")
        self.revisions = revs
        while self.todo:
            row = self.todo[0]
            op = row[0]
            if op == 4:
                event = row[1]
                if self.barrier is None:
                    self.barrier = (event, revs[event])
                    self.status = "waiting"
                    return self.status
                if revs[event] <= self.barrier[1]:
                    return "waiting"
                self.barrier = None
                self.trace.append(["event", event, revs[event]])
            elif op == 2 and not condition(row[1], state):
                self.status = "waiting"
                return self.status
            self.todo.pop(0)
            if op == 1:
                _, act, entity, forbid = row
                if forbid:
                    self.trace.append(["prohibited", act, entity])
                elif act == 2:
                    self.trace.append(["read", entity, self.lights[entity]])
                else:
                    self.lights[entity] = act == 0
                    self.trace.append(["set", entity, self.lights[entity]])
            elif op == 3:
                self.todo[:0] = row[2] if condition(row[1], state) else row[3]
        self.status = "done"
        return self.status

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("scenario", type=Path)
    args = ap.parse_args()
    doc = json.loads(args.scenario.read_text(encoding="utf-8-sig"))
    world = EventWorld(doc["program"], doc.get("initial_revisions", [0,0,0]))
    states = []
    for tick in doc["ticks"]:
        if tick == {"cancel": True}:
            states.append(world.cancel())
        else:
            states.append(world.tick(tick.get("facts", []), tick.get("revisions")))
    print(json.dumps({"states": states, "trace": world.trace, "lights": world.lights}, indent=2))
if __name__ == "__main__":
    main()
