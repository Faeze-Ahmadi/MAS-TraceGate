
TASKS = [
    {
        "id": "prime_number",
        "type": "generation",
        "task": (
            "Create solution.py with a function is_prime(n). "
            "Return True for prime integers and False otherwise. "
            "Handle negative integers, zero, and one."
        ),
        "initial_code": "",
        "tests": """
from solution import is_prime

assert is_prime(-7) is False
assert is_prime(0) is False
assert is_prime(1) is False
assert is_prime(2) is True
assert is_prime(3) is True
assert is_prime(4) is False
assert is_prime(9) is False
assert is_prime(17) is True
assert is_prime(25) is False
assert is_prime(97) is True
assert is_prime(121) is False
assert is_prime(997) is True

print("All reference tests passed")
""",
    },
    {
        "id": "merge_intervals",
        "type": "repair",
        "task": (
            "Repair merge_intervals(intervals) in solution.py. "
            "Return sorted, merged closed integer intervals. "
            "Merge overlapping intervals and shared endpoints. "
            "Handle empty, unsorted, nested, duplicate intervals "
            "and negative endpoints. Do not mutate the input."
        ),
        "initial_code": """
def merge_intervals(intervals):
    intervals.sort()
    merged = [intervals[0]]

    for start, end in intervals[1:]:
        if start < merged[-1][1]:
            merged[-1][1] = end
        else:
            merged.append([start, end])

    return merged
""",
        "tests": """
from solution import merge_intervals

assert merge_intervals([]) == []
assert merge_intervals([[1, 3]]) == [[1, 3]]
assert merge_intervals([[1, 3], [2, 6], [8, 10]]) == [[1, 6], [8, 10]]
assert merge_intervals([[1, 4], [4, 5]]) == [[1, 5]]
assert merge_intervals([[8, 10], [1, 3], [2, 6]]) == [[1, 6], [8, 10]]
assert merge_intervals([[1, 10], [2, 3]]) == [[1, 10]]
assert merge_intervals([[1, 3], [1, 3]]) == [[1, 3]]
assert merge_intervals([[-10, -5], [-7, -2]]) == [[-10, -2]]
assert merge_intervals([[1, 2], [3, 4]]) == [[1, 2], [3, 4]]

original = [[5, 8], [1, 4], [3, 6]]
expected = [item[:] for item in original]

assert merge_intervals(original) == [[1, 8]]
assert original == expected

print("All reference tests passed")
""",
    },
    {
        "id": "balanced_parentheses",
        "type": "generation",
        "task": (
            "Create solution.py with a function is_balanced(s). "
            "Return True if parentheses, square brackets, and "
            "curly braces are correctly balanced and nested. "
            "Ignore all non-bracket characters. "
            "An empty string is balanced."
        ),
        "initial_code": "",
        "tests": """
from solution import is_balanced

assert is_balanced("") is True
assert is_balanced("()") is True
assert is_balanced("()[]{}") is True
assert is_balanced("([{}])") is True
assert is_balanced("(]") is False
assert is_balanced("([)]") is False
assert is_balanced("(") is False
assert is_balanced(")") is False
assert is_balanced("a+(b*c)") is True
assert is_balanced("abc") is True
assert is_balanced("{[}") is False
assert is_balanced("(()())") is True

print("All reference tests passed")
""",
    },
    {
        "id": "binary_search",
        "type": "repair",
        "task": (
            "Repair binary_search(arr, target) in solution.py. "
            "The input array is sorted in ascending order. "
            "Return the index of the first occurrence of target, "
            "or -1 if target is absent. "
            "Use O(log n) time and do not modify the input."
        ),
        "initial_code": """
def binary_search(arr, target):
    left = 0
    right = len(arr) - 1

    while left < right:
        mid = (left + right) // 2

        if arr[mid] == target:
            return mid
        elif arr[mid] < target:
            left = mid + 1
        else:
            right = mid - 1

    return -1
""",
        "tests": """
from solution import binary_search

assert binary_search([], 1) == -1
assert binary_search([5], 5) == 0
assert binary_search([5], 2) == -1
assert binary_search([1, 2, 3, 4, 5], 1) == 0
assert binary_search([1, 2, 3, 4, 5], 5) == 4
assert binary_search([1, 2, 3, 4, 5], 3) == 2
assert binary_search([1, 2, 3], 8) == -1
assert binary_search([1, 2, 2, 2, 3], 2) == 1
assert binary_search([7, 7, 7, 7], 7) == 0
assert binary_search([-5, -3, -1, 0], -3) == 1

arr = [1, 2, 2, 3]
original = arr[:]

assert binary_search(arr, 2) == 1
assert arr == original

print("All reference tests passed")
""",
    },
    {
        "id": "shortest_path",
        "type": "generation",
        "task": (
            "Create solution.py with a function "
            "shortest_path(graph, start, end). "
            "The graph is a directed adjacency dictionary "
            "mapping nodes to lists of (neighbor, weight) tuples. "
            "All edge weights are non-negative. "
            "Return the minimum total path weight, or None "
            "if the destination is unreachable. "
            "Return 0 when start equals end. "
            "Nodes without outgoing edges may be absent "
            "from the dictionary. "
            "Do not modify the graph."
        ),
        "initial_code": "",
        "tests": """
from copy import deepcopy
from solution import shortest_path

graph = {
    "A": [("B", 4), ("C", 1)],
    "B": [("D", 1)],
    "C": [("B", 2), ("D", 5)],
    "D": [],
}

original = deepcopy(graph)

assert shortest_path(graph, "A", "D") == 4
assert shortest_path(graph, "A", "B") == 3
assert shortest_path(graph, "A", "A") == 0
assert shortest_path(graph, "D", "A") is None
assert shortest_path(graph, "A", "Z") is None
assert graph == original

assert shortest_path({}, "A", "B") is None
assert shortest_path({}, "A", "A") == 0

assert shortest_path(
    {"A": [("B", 0)], "B": [("C", 0)]},
    "A", "C"
) == 0

assert shortest_path(
    {"A": [("B", 2)], "B": [("A", 1), ("C", 3)]},
    "A", "C"
) == 5

assert shortest_path(
    {"A": [("B", 10), ("C", 1)], "C": [("B", 1)]},
    "A", "B"
) == 2

print("All reference tests passed")
""",
    },
]
