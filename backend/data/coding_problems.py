SUPPORTED_LANGUAGES = [
    {"id": "python", "label": "Python 3", "ext": "py"},
    {"id": "cpp", "label": "C++ (GCC)", "ext": "cpp"},
    {"id": "java", "label": "Java", "ext": "java"},
    {"id": "c", "label": "C (GCC)", "ext": "c"},
    {"id": "javascript", "label": "JavaScript (Node)", "ext": "js"},
]


def _default_starters(py_code: str, cpp_code: str, java_code: str, c_code: str, js_code: str) -> dict[str, str]:
    return {
        "python": py_code.strip() + "\n",
        "cpp": cpp_code.strip() + "\n",
        "java": java_code.strip() + "\n",
        "c": c_code.strip() + "\n",
        "javascript": js_code.strip() + "\n",
    }


CODING_PROBLEMS = [
    {
        "slug": "two-sum-indices",
        "title": "Two Sum Pair Indices",
        "difficulty": "Easy",
        "topic": "Arrays",
        "description": (
            "Given an integer n, an array of n integers, and a target integer T, find two distinct indices "
            "i and j (0-indexed, i < j) such that nums[i] + nums[j] == T. Print `i j` separated by a space. "
            "It is guaranteed that exactly one valid pair exists."
        ),
        "inputFormat": "Line 1: n and T separated by space.\nLine 2: n space-separated integers.",
        "outputFormat": "Two space-separated 0-based indices `i j` with i < j.",
        "constraints": ["2 <= n <= 10^5", "-10^9 <= nums[i], T <= 10^9", "Target time complexity: O(n)"],
        "examples": [
            {"input": "4 9\n2 7 11 15", "output": "0 1", "explanation": "nums[0] + nums[1] = 2 + 7 = 9."},
            {"input": "3 6\n3 2 4", "output": "1 2", "explanation": "nums[1] + nums[2] = 2 + 4 = 6."}
        ],
        "sampleTests": [
            {"input": "4 9\n2 7 11 15\n", "expected": "0 1"},
            {"input": "3 6\n3 2 4\n", "expected": "1 2"}
        ],
        "hiddenTests": [
            {"input": "2 6\n3 3\n", "expected": "0 1"},
            {"input": "5 -8\n-1 -2 -3 -4 -5\n", "expected": "2 4"},
            {"input": "6 100\n10 25 40 60 75 90\n", "expected": "0 5"}
        ],
        "hints": [
            "Checking every pair takes O(n^2). Can you remember numbers you have already seen?",
            "Store value -> index in a hash map while scanning once from left to right. Check if (T - nums[i]) is already in the map before inserting nums[i]."
        ],
        "complexity": {"time": "O(n)", "space": "O(n)"},
        "starterCode": _default_starters(
            """
import sys

def solve():
    data = sys.stdin.read().split()
    if not data:
        return
    n, target = int(data[0]), int(data[1])
    nums = list(map(int, data[2:2 + n]))
    seen = {}
    for idx, val in enumerate(nums):
        need = target - val
        if need in seen:
            print(seen[need], idx)
            return
        seen[val] = idx

if __name__ == "__main__":
    solve()
            """,
            """
#include <iostream>
#include <unordered_map>
#include <vector>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    long long target;
    if (!(cin >> n >> target)) return 0;
    vector<long long> nums(n);
    for (int i = 0; i < n; ++i) cin >> nums[i];
    // Write your O(n) solution and print i j
    return 0;
}
            """,
            """
import java.util.*;

public class Main {
    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        if (!sc.hasNextInt()) return;
        int n = sc.nextInt();
        long target = sc.nextLong();
        long[] nums = new long[n];
        for (int i = 0; i < n; i++) nums[i] = sc.nextLong();
        // Write your O(n) solution and print i + " " + j
    }
}
            """,
            """
#include <stdio.h>

int main(void) {
    int n;
    long long target;
    if (scanf("%d %lld", &n, &target) != 2) return 0;
    // Read n integers and print i j
    return 0;
}
            """,
            """
const fs = require("fs");
const tokens = fs.readFileSync(0, "utf8").trim().split(/\\s+/);
if (tokens.length) {
  const n = Number(tokens[0]);
  const target = Number(tokens[1]);
  const nums = tokens.slice(2, 2 + n).map(Number);
  // Write your O(n) solution and console.log(`${i} ${j}`)
}
            """,
        ),
    },
    {
        "slug": "valid-anagram",
        "title": "Valid Anagram Check",
        "difficulty": "Easy",
        "topic": "Strings",
        "description": (
            "Given two lowercase ASCII strings s and t on separate lines, print `true` if t is an anagram of s "
            "(uses the exact same character frequencies), and `false` otherwise."
        ),
        "inputFormat": "Line 1: string s\nLine 2: string t",
        "outputFormat": "`true` or `false`",
        "constraints": ["1 <= |s|, |t| <= 10^5", "Lowercase English letters a-z"],
        "examples": [
            {"input": "anagram\nnagaram", "output": "true", "explanation": "Both contain 3 a's, 1 n, 1 g, 1 r, 1 m."},
            {"input": "rat\ncar", "output": "false", "explanation": "Different characters t vs c."}
        ],
        "sampleTests": [
            {"input": "anagram\nnagaram\n", "expected": "true"},
            {"input": "rat\ncar\n", "expected": "false"}
        ],
        "hiddenTests": [
            {"input": "a\nab\n", "expected": "false"},
            {"input": "listen\nsilent\n", "expected": "true"},
            {"input": "aacc\nccac\n", "expected": "false"}
        ],
        "hints": [
            "Check string lengths first — different lengths can never be anagrams.",
            "Use a fixed 26-element frequency array: increment for s, decrement for t, and verify every slot equals 0."
        ],
        "complexity": {"time": "O(n)", "space": "O(1)"},
        "starterCode": _default_starters(
            """
import sys

def solve():
    lines = sys.stdin.read().splitlines()
    if len(lines) < 2:
        return
    s, t = lines[0].strip(), lines[1].strip()
    # Print true or false

if __name__ == "__main__":
    solve()
            """,
            """
#include <iostream>
#include <string>
using namespace std;

int main() {
    string s, t;
    if (!(cin >> s >> t)) return 0;
    // Print true or false
    return 0;
}
            """,
            """
import java.util.*;

public class Main {
    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        if (!sc.hasNext()) return;
        String s = sc.next();
        String t = sc.next();
        // Print true or false
    }
}
            """,
            """
#include <stdio.h>
#include <string.h>

int main(void) {
    static char s[100005], t[100005];
    if (scanf("%100000s %100000s", s, t) != 2) return 0;
    // Print true or false
    return 0;
}
            """,
            """
const fs = require("fs");
const [s = "", t = ""] = fs.readFileSync(0, "utf8").trim().split(/\\s+/);
// Print true or false
            """,
        ),
    },
    {
        "slug": "valid-parentheses",
        "title": "Balanced Brackets Validator",
        "difficulty": "Easy",
        "topic": "Stacks and Queues",
        "description": (
            "Given a string containing only the characters `(`, `)`, `{`, `}`, `[`, `]`, determine whether "
            "every opening bracket is closed by the same type of bracket in the correct LIFO order. "
            "Print `true` if valid, otherwise `false`."
        ),
        "inputFormat": "Single line string s.",
        "outputFormat": "`true` or `false`",
        "constraints": ["1 <= |s| <= 10^5"],
        "examples": [
            {"input": "()[]{}", "output": "true", "explanation": "Each bracket closes cleanly."},
            {"input": "([)]", "output": "false", "explanation": "Closing order is interleaved."}
        ],
        "sampleTests": [
            {"input": "()[]{}\n", "expected": "true"},
            {"input": "([)]\n", "expected": "false"}
        ],
        "hiddenTests": [
            {"input": "{[()]}\n", "expected": "true"},
            {"input": "((((\n", "expected": "false"},
            {"input": "]\n", "expected": "false"}
        ],
        "hints": [
            "The most recently opened bracket must be closed first — what data structure models LIFO?",
            "Push opening brackets onto a stack; on each closing bracket verify the stack is non-empty and matches the top."
        ],
        "complexity": {"time": "O(n)", "space": "O(n)"},
        "starterCode": _default_starters(
            """
import sys

def solve():
    s = sys.stdin.read().strip()
    # Use a stack and print true or false

if __name__ == "__main__":
    solve()
            """,
            """
#include <iostream>
#include <stack>
#include <string>
using namespace std;

int main() {
    string s;
    if (!(cin >> s)) return 0;
    // Use stack<char> and print true or false
    return 0;
}
            """,
            """
import java.util.*;

public class Main {
    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        if (!sc.hasNext()) return;
        String s = sc.next();
        // Use Deque<Character> and print true or false
    }
}
            """,
            """
#include <stdio.h>
#include <string.h>

int main(void) {
    static char s[100005];
    if (scanf("%100000s", s) != 1) return 0;
    // Implement stack check and print true or false
    return 0;
}
            """,
            """
const fs = require("fs");
const s = fs.readFileSync(0, "utf8").trim();
// Use an array stack and console.log("true" / "false")
            """,
        ),
    },
    {
        "slug": "reverse-linked-list-k-step",
        "title": "Reverse Linked List In-Place",
        "difficulty": "Easy",
        "topic": "Linked Lists",
        "description": (
            "Given n integers representing node values of a singly linked list from head to tail, "
            "build the list, reverse its links iteratively in O(1) extra pointer space, and print the "
            "reversed node values separated by spaces."
        ),
        "inputFormat": "Line 1: integer n\nLine 2: n space-separated integers",
        "outputFormat": "Reversed values separated by single spaces",
        "constraints": ["1 <= n <= 10^5", "-10^9 <= val <= 10^9"],
        "examples": [
            {"input": "5\n1 2 3 4 5", "output": "5 4 3 2 1", "explanation": "Reversing pointers makes 5 the new head."}
        ],
        "sampleTests": [
            {"input": "5\n1 2 3 4 5\n", "expected": "5 4 3 2 1"},
            {"input": "1\n42\n", "expected": "42"}
        ],
        "hiddenTests": [
            {"input": "4\n10 -2 0 7\n", "expected": "7 0 -2 10"},
            {"input": "2\n9 8\n", "expected": "8 9"}
        ],
        "hints": [
            "Maintain three pointers: prev = None, curr = head, next_node = curr.next.",
            "Redirect curr.next = prev before advancing prev = curr and curr = next_node."
        ],
        "complexity": {"time": "O(n)", "space": "O(1) auxiliary"},
        "starterCode": _default_starters(
            """
import sys

class Node:
    def __init__(self, val, nxt=None):
        self.val = val
        self.next = nxt

def reverse_list(head):
    prev, curr = None, head
    # Reverse links iteratively
    return prev

def solve():
    data = sys.stdin.read().split()
    if not data:
        return
    n = int(data[0])
    vals = data[1:1 + n]
    dummy = Node(0)
    tail = dummy
    for v in vals:
        tail.next = Node(v)
        tail = tail.next
    rev = reverse_list(dummy.next)
    out = []
    while rev:
        out.append(str(rev.val))
        rev = rev.next
    print(" ".join(out))

if __name__ == "__main__":
    solve()
            """,
            """
#include <iostream>
#include <vector>
using namespace std;

int main() {
    int n;
    if (!(cin >> n)) return 0;
    vector<long long> a(n);
    for (int i = 0; i < n; ++i) cin >> a[i];
    // Build/reverse and print space-separated values
    return 0;
}
            """,
            """
import java.util.*;

public class Main {
    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        if (!sc.hasNextInt()) return;
        int n = sc.nextInt();
        // Reverse nodes and print space-separated values
    }
}
            """,
            """
#include <stdio.h>

int main(void) {
    int n;
    if (scanf("%d", &n) != 1) return 0;
    // Reverse and print values
    return 0;
}
            """,
            """
const fs = require("fs");
const tokens = fs.readFileSync(0, "utf8").trim().split(/\\s+/);
if (tokens.length) {
  const n = Number(tokens[0]);
  const vals = tokens.slice(1, 1 + n);
  // Build & reverse linked list, then console.log result
}
            """,
        ),
    },
    {
        "slug": "max-depth-binary-tree",
        "title": "Maximum Depth of Binary Tree",
        "difficulty": "Easy",
        "topic": "Trees",
        "description": (
            "Given the level-order traversal of a binary tree where `null` represents an absent node, "
            "compute and print the maximum depth (number of nodes along the longest path from the root down to a leaf)."
        ),
        "inputFormat": "Single line of space-separated node values or `null`.",
        "outputFormat": "Single integer representing maximum depth.",
        "constraints": ["0 <= nodes <= 10^4"],
        "examples": [
            {"input": "3 9 20 null null 15 7", "output": "3", "explanation": "Longest path is 3 -> 20 -> 15 (or 7), depth 3."}
        ],
        "sampleTests": [
            {"input": "3 9 20 null null 15 7\n", "expected": "3"},
            {"input": "1 null 2\n", "expected": "2"}
        ],
        "hiddenTests": [
            {"input": "1\n", "expected": "1"},
            {"input": "1 2 null 3 null 4\n", "expected": "4"}
        ],
        "hints": [
            "Reconstruct the binary tree from level-order tokens using a queue.",
            "Depth(node) = 0 if node is null else 1 + max(Depth(node.left), Depth(node.right))."
        ],
        "complexity": {"time": "O(n)", "space": "O(n)"},
        "starterCode": _default_starters(
            """
from collections import deque
import sys

def solve():
    tokens = sys.stdin.read().split()
    if not tokens or tokens[0] == "null":
        print(0)
        return
    # Reconstruct tree or track level depths via BFS and print max depth

if __name__ == "__main__":
    solve()
            """,
            """
#include <iostream>
#include <queue>
#include <string>
#include <vector>
using namespace std;

int main() {
    vector<string> tokens;
    string tok;
    while (cin >> tok) tokens.push_back(tok);
    // Compute and print maximum binary tree depth
    return 0;
}
            """,
            """
import java.util.*;

public class Main {
    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        List<String> tokens = new ArrayList<>();
        while (sc.hasNext()) tokens.add(sc.next());
        // Compute and print maximum binary tree depth
    }
}
            """,
            """
#include <stdio.h>

int main(void) {
    // Parse level-order tokens and print max depth
    return 0;
}
            """,
            """
const fs = require("fs");
const tokens = fs.readFileSync(0, "utf8").trim().split(/\\s+/).filter(Boolean);
// Compute and print max depth
            """,
        ),
    },
    {
        "slug": "course-schedule-cycle",
        "title": "Course Schedule Feasibility",
        "difficulty": "Medium",
        "topic": "Graphs",
        "description": (
            "There are n courses labeled 0 to n-1 and m prerequisite pairs `a b` meaning you must complete "
            "course b before course a. Print `true` if it is possible to finish all courses (no directed cycle), "
            "otherwise print `false`."
        ),
        "inputFormat": "Line 1: n m\nNext m lines: a b",
        "outputFormat": "`true` or `false`",
        "constraints": ["1 <= n <= 10^4", "0 <= m <= 5 * 10^4"],
        "examples": [
            {"input": "2 1\n1 0", "output": "true", "explanation": "Take course 0, then course 1."},
            {"input": "2 2\n1 0\n0 1", "output": "false", "explanation": "Cycle 0 <-> 1 makes completion impossible."}
        ],
        "sampleTests": [
            {"input": "2 1\n1 0\n", "expected": "true"},
            {"input": "2 2\n1 0\n0 1\n", "expected": "false"}
        ],
        "hiddenTests": [
            {"input": "4 4\n1 0\n2 0\n3 1\n3 2\n", "expected": "true"},
            {"input": "3 3\n0 1\n1 2\n2 0\n", "expected": "false"}
        ],
        "hints": [
            "Model prerequisites as directed edges b -> a and track each course's indegree.",
            "Run Kahn's BFS topological sort starting from all nodes with indegree 0. If visited == n, no cycle exists."
        ],
        "complexity": {"time": "O(V + E)", "space": "O(V + E)"},
        "starterCode": _default_starters(
            """
from collections import deque
import sys

def solve():
    data = sys.stdin.read().split()
    if not data:
        return
    n, m = int(data[0]), int(data[1])
    # Build graph and run Kahn's topological sort; print true or false

if __name__ == "__main__":
    solve()
            """,
            """
#include <iostream>
#include <queue>
#include <vector>
using namespace std;

int main() {
    int n, m;
    if (!(cin >> n >> m)) return 0;
    // Kahn's topological sort; print true or false
    return 0;
}
            """,
            """
import java.util.*;

public class Main {
    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        if (!sc.hasNextInt()) return;
        int n = sc.nextInt(), m = sc.nextInt();
        // Kahn's topological sort; print true or false
    }
}
            """,
            """
#include <stdio.h>

int main(void) {
    int n, m;
    if (scanf("%d %d", &n, &m) != 2) return 0;
    // Detect cycle in directed graph; print true or false
    return 0;
}
            """,
            """
const fs = require("fs");
const tokens = fs.readFileSync(0, "utf8").trim().split(/\\s+/).map(Number);
if (tokens.length >= 2) {
  const [n, m] = tokens;
  // Run Kahn's BFS and console.log("true" / "false")
}
            """,
        ),
    },
    {
        "slug": "binary-search-rotated",
        "title": "Search in Rotated Sorted Array",
        "difficulty": "Medium",
        "topic": "Searching",
        "description": (
            "Given an array of n distinct integers originally sorted in ascending order and rotated at an unknown pivot, "
            "plus a target integer T, print the 0-based index of T in O(log n) time, or `-1` if not found."
        ),
        "inputFormat": "Line 1: n T\nLine 2: n distinct integers",
        "outputFormat": "0-based index or `-1`",
        "constraints": ["1 <= n <= 10^5", "All elements are distinct"],
        "examples": [
            {"input": "7 0\n4 5 6 7 0 1 2", "output": "4", "explanation": "0 is at index 4."}
        ],
        "sampleTests": [
            {"input": "7 0\n4 5 6 7 0 1 2\n", "expected": "4"},
            {"input": "7 3\n4 5 6 7 0 1 2\n", "expected": "-1"}
        ],
        "hiddenTests": [
            {"input": "1 5\n5\n", "expected": "0"},
            {"input": "2 1\n3 1\n", "expected": "1"}
        ],
        "hints": [
            "At any midpoint mid, either the left half [lo..mid] OR the right half [mid..hi] is strictly sorted.",
            "Check which half is sorted, then test whether target lies inside its bounds to discard the other half."
        ],
        "complexity": {"time": "O(log n)", "space": "O(1)"},
        "starterCode": _default_starters(
            """
import sys

def solve():
    data = sys.stdin.read().split()
    if not data:
        return
    n, target = int(data[0]), int(data[1])
    nums = list(map(int, data[2:2 + n]))
    # Implement O(log n) binary search and print index or -1

if __name__ == "__main__":
    solve()
            """,
            """
#include <iostream>
#include <vector>
using namespace std;

int main() {
    int n;
    long long target;
    if (!(cin >> n >> target)) return 0;
    vector<long long> nums(n);
    for (int i = 0; i < n; ++i) cin >> nums[i];
    // Print index or -1
    return 0;
}
            """,
            """
import java.util.*;

public class Main {
    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        if (!sc.hasNextInt()) return;
        int n = sc.nextInt();
        long target = sc.nextLong();
        long[] nums = new long[n];
        for (int i = 0; i < n; i++) nums[i] = sc.nextLong();
        // Print index or -1
    }
}
            """,
            """
#include <stdio.h>

int main(void) {
    int n;
    long long target;
    if (scanf("%d %lld", &n, &target) != 2) return 0;
    // Binary search rotated array
    return 0;
}
            """,
            """
const fs = require("fs");
const tokens = fs.readFileSync(0, "utf8").trim().split(/\\s+/).map(Number);
if (tokens.length >= 2) {
  const n = tokens[0], target = tokens[1];
  const nums = tokens.slice(2, 2 + n);
  // Print index or -1
}
            """,
        ),
    },
    {
        "slug": "merge-intervals",
        "title": "Merge Overlapping Intervals",
        "difficulty": "Medium",
        "topic": "Sorting",
        "description": (
            "Given n closed intervals [start, end], merge all overlapping intervals and print the resulting "
            "disjoint intervals sorted by start time, one `start end` per line."
        ),
        "inputFormat": "Line 1: n\nNext n lines: start end",
        "outputFormat": "Merged `start end` intervals, one per line",
        "constraints": ["1 <= n <= 10^5", "0 <= start <= end <= 10^9"],
        "examples": [
            {"input": "4\n1 3\n2 6\n8 10\n15 18", "output": "1 6\n8 10\n15 18", "explanation": "[1,3] and [2,6] overlap into [1,6]."}
        ],
        "sampleTests": [
            {"input": "4\n1 3\n2 6\n8 10\n15 18\n", "expected": "1 6\n8 10\n15 18"},
            {"input": "2\n1 4\n4 5\n", "expected": "1 5"}
        ],
        "hiddenTests": [
            {"input": "3\n5 7\n1 10\n2 3\n", "expected": "1 10"},
            {"input": "1\n0 0\n", "expected": "0 0"}
        ],
        "hints": [
            "Sort all intervals by their start coordinate first.",
            "Maintain the last merged interval; if next.start <= last.end, extend last.end = max(last.end, next.end)."
        ],
        "complexity": {"time": "O(n log n)", "space": "O(n)"},
        "starterCode": _default_starters(
            """
import sys

def solve():
    data = sys.stdin.read().split()
    if not data:
        return
    n = int(data[0])
    intervals = [(int(data[1 + 2 * i]), int(data[2 + 2 * i])) for i in range(n)]
    # Sort and merge overlapping intervals

if __name__ == "__main__":
    solve()
            """,
            """
#include <algorithm>
#include <iostream>
#include <vector>
using namespace std;

int main() {
    int n;
    if (!(cin >> n)) return 0;
    vector<pair<long long, long long>> iv(n);
    for (int i = 0; i < n; ++i) cin >> iv[i].first >> iv[i].second;
    // Sort and merge intervals
    return 0;
}
            """,
            """
import java.util.*;

public class Main {
    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        if (!sc.hasNextInt()) return;
        int n = sc.nextInt();
        // Read, sort, merge, and print intervals
    }
}
            """,
            """
#include <stdio.h>

int main(void) {
    int n;
    if (scanf("%d", &n) != 1) return 0;
    // Sort and merge intervals
    return 0;
}
            """,
            """
const fs = require("fs");
const tokens = fs.readFileSync(0, "utf8").trim().split(/\\s+/).map(Number);
if (tokens.length) {
  const n = tokens[0];
  // Sort and merge intervals
}
            """,
        ),
    },
    {
        "slug": "power-fast-recursion",
        "title": "Fast Modular Exponentiation",
        "difficulty": "Easy",
        "topic": "Recursion",
        "description": (
            "Given integers base a, non-negative exponent b, and modulus m, compute `(a^b) % m` "
            "using binary exponentiation (divide-and-conquer recursion) in O(log b) time."
        ),
        "inputFormat": "Single line: a b m",
        "outputFormat": "Single integer `(a^b) % m`",
        "constraints": ["0 <= a, b <= 10^12", "1 <= m <= 10^9 + 7"],
        "examples": [
            {"input": "2 10 1000", "output": "24", "explanation": "1024 % 1000 = 24."}
        ],
        "sampleTests": [
            {"input": "2 10 1000\n", "expected": "24"},
            {"input": "3 0 7\n", "expected": "1"}
        ],
        "hiddenTests": [
            {"input": "7 13 1000000007\n", "expected": "889855608"},
            {"input": "5 1 1\n", "expected": "0"}
        ],
        "hints": [
            "a^b = (a^(b/2))^2 when b is even, and a * a^(b-1) when b is odd.",
            "Remember the edge case m == 1: anything mod 1 is 0, even when b == 0."
        ],
        "complexity": {"time": "O(log b)", "space": "O(log b) recursive / O(1) iterative"},
        "starterCode": _default_starters(
            """
import sys

def mod_pow(a: int, b: int, m: int) -> int:
    if m == 1:
        return 0
    if b == 0:
        return 1
    # Implement recursive binary exponentiation
    return 0

def solve():
    data = sys.stdin.read().split()
    if len(data) < 3:
        return
    a, b, m = map(int, data[:3])
    print(mod_pow(a, b, m))

if __name__ == "__main__":
    solve()
            """,
            """
#include <iostream>
using namespace std;

int main() {
    long long a, b, m;
    if (!(cin >> a >> b >> m)) return 0;
    // Compute (a^b) % m using binary exponentiation
    return 0;
}
            """,
            """
import java.util.*;

public class Main {
    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        if (!sc.hasNextLong()) return;
        long a = sc.nextLong(), b = sc.nextLong(), m = sc.nextLong();
        // Compute (a^b) % m
    }
}
            """,
            """
#include <stdio.h>

int main(void) {
    long long a, b, m;
    if (scanf("%lld %lld %lld", &a, &b, &m) != 3) return 0;
    // Compute (a^b) % m
    return 0;
}
            """,
            """
const fs = require("fs");
const [a, b, m] = fs.readFileSync(0, "utf8").trim().split(/\\s+/).map(BigInt);
// Use BigInt binary exponentiation and console.log(res.toString())
            """,
        ),
    },
    {
        "slug": "generate-parentheses-count",
        "title": "Generate Well-Formed Parentheses",
        "difficulty": "Medium",
        "topic": "Backtracking",
        "description": (
            "Given an integer n (1 <= n <= 8), generate all combinations of n pairs of well-formed parentheses "
            "in lexicographical order (`(` before `)`), printing one combination per line."
        ),
        "inputFormat": "Single integer n.",
        "outputFormat": "All valid combinations in lexicographical order, one per line.",
        "constraints": ["1 <= n <= 8"],
        "examples": [
            {"input": "2", "output": "(())\n()()", "explanation": "Two valid balanced combinations for n = 2."}
        ],
        "sampleTests": [
            {"input": "2\n", "expected": "(())\n()()"},
            {"input": "1\n", "expected": "()"}
        ],
        "hiddenTests": [
            {"input": "3\n", "expected": "((()))\n(()())\n(())()\n()(())\n()()()"}
        ],
        "hints": [
            "Track counts `open_used` and `close_used`. You can append `(` whenever open_used < n.",
            "You can append `)` only when close_used < open_used. Branching `(` before `)` naturally produces lexicographical order."
        ],
        "complexity": {"time": "O(Catalan(n) * n)", "space": "O(n) stack"},
        "starterCode": _default_starters(
            """
import sys

def solve():
    data = sys.stdin.read().strip()
    if not data:
        return
    n = int(data)
    # Backtrack with open_used and close_used

if __name__ == "__main__":
    solve()
            """,
            """
#include <iostream>
#include <string>
using namespace std;

int main() {
    int n;
    if (!(cin >> n)) return 0;
    // Backtrack and print valid parentheses combinations
    return 0;
}
            """,
            """
import java.util.*;

public class Main {
    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        if (!sc.hasNextInt()) return;
        int n = sc.nextInt();
        // Backtrack and print valid parentheses combinations
    }
}
            """,
            """
#include <stdio.h>

int main(void) {
    int n;
    if (scanf("%d", &n) != 1) return 0;
    // Backtrack and print valid combinations
    return 0;
}
            """,
            """
const fs = require("fs");
const n = Number(fs.readFileSync(0, "utf8").trim());
// Backtrack and print valid parentheses combinations
            """,
        ),
    },
    {
        "slug": "coin-change-min",
        "title": "Minimum Coins for Amount",
        "difficulty": "Medium",
        "topic": "Dynamic Programming",
        "description": (
            "Given k coin denominations and a target amount A, compute the minimum number of coins needed "
            "to make up exactly A (unlimited supply of each coin). Print `-1` if the amount cannot be formed."
        ),
        "inputFormat": "Line 1: k A\nLine 2: k positive coin integers",
        "outputFormat": "Minimum coin count or `-1`",
        "constraints": ["1 <= k <= 20", "0 <= A <= 10^4"],
        "examples": [
            {"input": "3 11\n1 2 5", "output": "3", "explanation": "5 + 5 + 1 = 11 uses 3 coins."}
        ],
        "sampleTests": [
            {"input": "3 11\n1 2 5\n", "expected": "3"},
            {"input": "1 3\n2\n", "expected": "-1"}
        ],
        "hiddenTests": [
            {"input": "3 0\n1 2 5\n", "expected": "0"},
            {"input": "3 6\n1 3 4\n", "expected": "2"}
        ],
        "hints": [
            "Greedy fails on coins [1, 3, 4] for amount 6 (greedy picks 4+1+1 = 3 coins, optimal is 3+3 = 2).",
            "Define dp[x] = min coins for sum x, with dp[0] = 0 and dp[x] = min(dp[x], 1 + dp[x - c]) for each coin c <= x."
        ],
        "complexity": {"time": "O(k * A)", "space": "O(A)"},
        "starterCode": _default_starters(
            """
import sys

def solve():
    data = sys.stdin.read().split()
    if not data:
        return
    k, amount = int(data[0]), int(data[1])
    coins = list(map(int, data[2:2 + k]))
    # Bottom-up DP and print min coins or -1

if __name__ == "__main__":
    solve()
            """,
            """
#include <iostream>
#include <vector>
using namespace std;

int main() {
    int k, amount;
    if (!(cin >> k >> amount)) return 0;
    vector<int> coins(k);
    for (int i = 0; i < k; ++i) cin >> coins[i];
    // Bottom-up DP and print min coins or -1
    return 0;
}
            """,
            """
import java.util.*;

public class Main {
    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        if (!sc.hasNextInt()) return;
        int k = sc.nextInt(), amount = sc.nextInt();
        int[] coins = new int[k];
        for (int i = 0; i < k; i++) coins[i] = sc.nextInt();
        // Bottom-up DP and print min coins or -1
    }
}
            """,
            """
#include <stdio.h>

int main(void) {
    int k, amount;
    if (scanf("%d %d", &k, &amount) != 2) return 0;
    // Bottom-up DP
    return 0;
}
            """,
            """
const fs = require("fs");
const tokens = fs.readFileSync(0, "utf8").trim().split(/\\s+/).map(Number);
if (tokens.length >= 2) {
  const k = tokens[0], amount = tokens[1];
  const coins = tokens.slice(2, 2 + k);
  // Bottom-up DP and console.log result
}
            """,
        ),
    },
    {
        "slug": "best-time-buy-sell-stock",
        "title": "Maximum Single-Transaction Stock Profit",
        "difficulty": "Easy",
        "topic": "Greedy Algorithms",
        "description": (
            "Given n daily stock prices, compute the maximum profit achievable from buying on one day "
            "and selling on a later day. If no profit is possible, print `0`."
        ),
        "inputFormat": "Line 1: n\nLine 2: n integers representing daily prices",
        "outputFormat": "Maximum profit integer (>= 0)",
        "constraints": ["1 <= n <= 10^5", "0 <= price <= 10^9"],
        "examples": [
            {"input": "6\n7 1 5 3 6 4", "output": "5", "explanation": "Buy at 1, sell at 6 -> profit 5."}
        ],
        "sampleTests": [
            {"input": "6\n7 1 5 3 6 4\n", "expected": "5"},
            {"input": "5\n7 6 4 3 1\n", "expected": "0"}
        ],
        "hiddenTests": [
            {"input": "1\n10\n", "expected": "0"},
            {"input": "4\n2 4 1 7\n", "expected": "6"}
        ],
        "hints": [
            "Track the minimum price seen so far as you scan left to right.",
            "At each day i, update max_profit = max(max_profit, price[i] - min_price_so_far)."
        ],
        "complexity": {"time": "O(n)", "space": "O(1)"},
        "starterCode": _default_starters(
            """
import sys

def solve():
    data = sys.stdin.read().split()
    if not data:
        return
    n = int(data[0])
    prices = list(map(int, data[1:1 + n]))
    # Compute and print max profit

if __name__ == "__main__":
    solve()
            """,
            """
#include <iostream>
#include <vector>
using namespace std;

int main() {
    int n;
    if (!(cin >> n)) return 0;
    vector<long long> prices(n);
    for (int i = 0; i < n; ++i) cin >> prices[i];
    // Compute and print max profit
    return 0;
}
            """,
            """
import java.util.*;

public class Main {
    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        if (!sc.hasNextInt()) return;
        int n = sc.nextInt();
        // Compute and print max profit
    }
}
            """,
            """
#include <stdio.h>

int main(void) {
    int n;
    if (scanf("%d", &n) != 1) return 0;
    // Compute and print max profit
    return 0;
}
            """,
            """
const fs = require("fs");
const tokens = fs.readFileSync(0, "utf8").trim().split(/\\s+/).map(Number);
if (tokens.length) {
  const prices = tokens.slice(1, 1 + tokens[0]);
  // Compute and print max profit
}
            """,
        ),
    },
    {
        "slug": "subarray-sum-equals-k",
        "title": "Count Subarrays with Sum K",
        "difficulty": "Medium",
        "topic": "Hashing",
        "description": (
            "Given n integers (which may include negatives and zeros) and an integer K, count the total number "
            "of contiguous non-empty subarrays whose elements sum to K."
        ),
        "inputFormat": "Line 1: n K\nLine 2: n integers",
        "outputFormat": "Total count of subarrays summing to K",
        "constraints": ["1 <= n <= 10^5", "-10^4 <= nums[i] <= 10^4"],
        "examples": [
            {"input": "3 2\n1 1 1", "output": "2", "explanation": "[1,1] at indices (0..1) and (1..2)."}
        ],
        "sampleTests": [
            {"input": "3 2\n1 1 1\n", "expected": "2"},
            {"input": "3 3\n1 2 3\n", "expected": "2"}
        ],
        "hiddenTests": [
            {"input": "4 0\n1 -1 1 -1\n", "expected": "4"},
            {"input": "3 0\n0 0 0\n", "expected": "6"}
        ],
        "hints": [
            "Because elements can be negative, sliding window fails. Use running prefix sums.",
            "Keep a hash map of prefix_sum -> frequency initialized with {0: 1}. At each prefix P, add count[P - K]."
        ],
        "complexity": {"time": "O(n)", "space": "O(n)"},
        "starterCode": _default_starters(
            """
import sys

def solve():
    data = sys.stdin.read().split()
    if not data:
        return
    n, k = int(data[0]), int(data[1])
    nums = list(map(int, data[2:2 + n]))
    # Prefix sum + hash map count

if __name__ == "__main__":
    solve()
            """,
            """
#include <iostream>
#include <unordered_map>
using namespace std;

int main() {
    int n;
    long long k;
    if (!(cin >> n >> k)) return 0;
    // Prefix sum + unordered_map
    return 0;
}
            """,
            """
import java.util.*;

public class Main {
    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        if (!sc.hasNextInt()) return;
        int n = sc.nextInt();
        long k = sc.nextLong();
        // Prefix sum + HashMap
    }
}
            """,
            """
#include <stdio.h>

int main(void) {
    int n;
    long long k;
    if (scanf("%d %lld", &n, &k) != 2) return 0;
    // Count subarrays with sum k
    return 0;
}
            """,
            """
const fs = require("fs");
const tokens = fs.readFileSync(0, "utf8").trim().split(/\\s+/).map(Number);
if (tokens.length >= 2) {
  const n = tokens[0], k = tokens[1];
  const nums = tokens.slice(2, 2 + n);
  // Prefix sum + Map
}
            """,
        ),
    },
    {
        "slug": "gcd-and-lcm",
        "title": "Euclidean GCD and LCM",
        "difficulty": "Easy",
        "topic": "Basic Mathematics",
        "description": (
            "Given two positive integers a and b, compute their Greatest Common Divisor (GCD) and "
            "Least Common Multiple (LCM) without overflowing 64-bit signed integers. Print `gcd lcm`."
        ),
        "inputFormat": "Single line: a b",
        "outputFormat": "`gcd lcm` separated by a single space",
        "constraints": ["1 <= a, b <= 10^9"],
        "examples": [
            {"input": "12 18", "output": "6 36", "explanation": "gcd(12, 18) = 6, lcm(12, 18) = 36."}
        ],
        "sampleTests": [
            {"input": "12 18\n", "expected": "6 36"},
            {"input": "7 13\n", "expected": "1 91"}
        ],
        "hiddenTests": [
            {"input": "1000000000 1000000000\n", "expected": "1000000000 1000000000"},
            {"input": "48 180\n", "expected": "12 720"}
        ],
        "hints": [
            "Use Euclid's algorithm: gcd(a, b) = gcd(b, a % b) until b == 0.",
            "Compute lcm as (a / gcd) * b (divide before multiplying!) to avoid intermediate overflow in C/C++/Java."
        ],
        "complexity": {"time": "O(log min(a, b))", "space": "O(1)"},
        "starterCode": _default_starters(
            """
import sys

def solve():
    data = sys.stdin.read().split()
    if len(data) < 2:
        return
    a, b = int(data[0]), int(data[1])
    # Compute gcd and lcm and print `gcd lcm`

if __name__ == "__main__":
    solve()
            """,
            """
#include <iostream>
using namespace std;

int main() {
    long long a, b;
    if (!(cin >> a >> b)) return 0;
    // Compute gcd and (a / gcd) * b
    return 0;
}
            """,
            """
import java.util.*;

public class Main {
    public static void main(String[] args) {
        Scanner sc = new Scanner(System.in);
        if (!sc.hasNextLong()) return;
        long a = sc.nextLong(), b = sc.nextLong();
        // Compute gcd and (a / gcd) * b
    }
}
            """,
            """
#include <stdio.h>

int main(void) {
    long long a, b;
    if (scanf("%lld %lld", &a, &b) != 2) return 0;
    // Compute gcd and lcm
    return 0;
}
            """,
            """
const fs = require("fs");
const [a, b] = fs.readFileSync(0, "utf8").trim().split(/\\s+/).map(BigInt);
// Compute gcd and lcm using BigInt
            """,
        ),
    },
]


def list_coding_problems() -> list[dict]:
    return [
        {
            "slug": p["slug"],
            "title": p["title"],
            "difficulty": p["difficulty"],
            "topic": p["topic"],
            "sampleCount": len(p["sampleTests"]),
            "hiddenCount": len(p["hiddenTests"]),
        }
        for p in CODING_PROBLEMS
    ]


def get_coding_problem(slug: str, include_hidden: bool = False) -> dict | None:
    for p in CODING_PROBLEMS:
        if p["slug"] == slug:
            public_copy = {k: v for k, v in p.items() if k != "hiddenTests"}
            public_copy["hiddenCount"] = len(p["hiddenTests"])
            if include_hidden:
                public_copy["hiddenTests"] = p["hiddenTests"]
            return public_copy
    return None
