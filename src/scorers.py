# imports
from judge import judge

# constants
# types
# helpers


def exact_match(output, expected) -> bool:
    return output == expected

def set_match(output, expected) -> bool:
    return set(output) == set(expected)

def semantic_match(output, expected, criteria: str) -> bool:
    if output == expected:
        return True
    return judge(output, expected, criteria)
