"""Section 5. Synthetic temperatures, not a model of a real street."""
import json


def midpoint(a, b):
    return {"origin": "estimate", "degrees_C": (a["degrees_C"] + b["degrees_C"]) / 2,
            "derived_from": [a["sensor"], b["sensor"]]}


def example():
    a = {"origin": "observation", "sensor": "A", "degrees_C": 30}
    b = {"origin": "observation", "sensor": "B", "degrees_C": 34}
    return [a, midpoint(a, b), b]


if __name__ == "__main__":
    print(json.dumps(example(), indent=2))
