# imports
from collections import Counter

from evals.judge import judge

# constants
# types
# helpers


def exact_match(output, expected) -> bool:
    return output == expected

def set_match(output, expected) -> bool:
    return set(output) == set(expected)


def object_match(output, expected) -> bool:
    output_missing = output is None or (isinstance(output, float) and output != output)
    expected_missing = expected is None or (isinstance(expected, float) and expected != expected)
    return output_missing == expected_missing


def multiset_match(output, expected) -> bool:
    def key(item):
        if isinstance(item, float) and item == item and item == int(item):
            return int(item)
        if isinstance(item, dict):
            return tuple(sorted((name, key(item[name])) for name in item))
        return item

    def members(value):
        if not isinstance(value, list):
            return []
        return [key(item) for item in value]

    return Counter(members(output)) == Counter(members(expected))

def semantic_match(output, expected, criteria: str) -> tuple[bool, str]:
    if output == expected:
        return True, ""
    result = judge(output, expected, criteria)
    return bool(result["match"]), str(result.get("reason") or "")
