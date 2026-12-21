BRANCH_CATALOG = [
    {
        "slug": "cse-it",
        "name": "Computer Science & IT",
        "shortName": "CSE / IT",
        "description": "Core placement fundamentals across DSA, OOP, DBMS, SQL, OS, Networks, Architecture, Security, and Web Development.",
        "subjects": [
            {
                "slug": "dsa",
                "name": "Data Structures & Algorithms",
                "summary": "Complexity analysis, linear structures, trees, graphs, hashing, and dynamic programming.",
                "topics": [
                    {
                        "slug": "arrays-hashing-complexity",
                        "name": "Arrays, Hashing & Big-O",
                        "concept": "Contiguous arrays provide O(1) indexed access with O(n) arbitrary insertion, whereas hash tables average O(1) lookup, insertion, and deletion by mapping keys to bucket indices via a hash function.",
                        "qa": [
                            {
                                "id": "dsa-q1",
                                "difficulty": "Beginner",
                                "question": "Why is hash table lookup O(1) on average but O(n) in the worst case?",
                                "answer": "A hash function computes the bucket index directly from the key in constant time. If keys distribute uniformly and the load factor stays bounded (through resizing), each bucket holds O(1) elements. In the worst case—when many keys collide into the same bucket—lookup degrades to scanning a chain or probing sequence of length n.",
                                "example": "In Python dict or Java HashMap, resizing occurs around load factor 0.66–0.75; Java 8+ also converts long collision chains (>= 8 nodes) into balanced red-black trees to cap worst-case lookup at O(log n).",
                                "commonMistake": "Stating hash maps are always O(1) without mentioning collisions, load factor, or resizing amortization.",
                                "followUps": [
                                    "How does open addressing differ from separate chaining?",
                                    "Why should mutable objects not be used as hash map keys?"
                                ]
                            },
                            {
                                "id": "dsa-q2",
                                "difficulty": "Intermediate",
                                "question": "When do you prefer a sliding window over prefix sums for subarray problems?",
                                "answer": "Use a sliding window when the window condition is monotonic—for example, non-negative numbers where expanding increases the sum and shrinking decreases it, achieving O(n) time and O(1) space. Use prefix sums with a hash map when negative numbers exist and monotonicity breaks.",
                                "example": "Longest subarray with sum = K for all integers requires prefix sum + hash map; longest substring without repeating characters uses a shrinking sliding window.",
                                "commonMistake": "Applying a two-pointer sliding window to arrays containing negative numbers.",
                                "followUps": [
                                    "How would you handle subarray sum equals K with negative values?"
                                ]
                            },
                            {
                                "id": "dsa-q3",
                                "difficulty": "Advanced",
                                "question": "Explain amortized O(1) insertion in dynamic arrays like std::vector or ArrayList.",
                                "answer": "When capacity is full, a dynamic array allocates a new buffer (typically 1.5x–2x larger) and copies n elements in O(n) time. Because doubling happens only after n/2 cheap O(1) pushes, the total copy work across n insertions is 1 + 2 + 4 + ... + n < 2n, so the average cost per insertion is O(1).",
                                "example": "Appending 1,024 elements triggers copies of sizes 1, 2, 4, ..., 512 (total 1,023 copies), less than 1 copy per append on average.",
                                "commonMistake": "Confusing amortized complexity with average-case probabilistic complexity.",
                                "followUps": [
                                    "What happens if capacity grows by a constant +100 instead of multiplying?"
                                ]
                            }
                        ],
                        "mcqs": [
                            {
                                "id": "dsa-m1",
                                "difficulty": "Beginner",
                                "question": "Which operation on a singly linked list with only a head pointer takes O(1) time?",
                                "options": ["Insert at head", "Insert at tail", "Search by value", "Access kth element"],
                                "correctIndex": 0,
                                "explanation": "Inserting at the head only updates one pointer (newNode.next = head; head = newNode) without traversal."
                            },
                            {
                                "id": "dsa-m2",
                                "difficulty": "Intermediate",
                                "question": "What is the worst-case time complexity of Quicksort when choosing the first element as pivot on an already sorted array?",
                                "options": ["O(n log n)", "O(n)", "O(n^2)", "O(log n)"],
                                "correctIndex": 2,
                                "explanation": "Choosing an extreme element as pivot partitions the array into 0 and n-1 elements at every step, causing n recursive levels totaling O(n^2)."
                            },
                            {
                                "id": "dsa-m3",
                                "difficulty": "Intermediate",
                                "question": "Which traversal of a Binary Search Tree yields keys in ascending sorted order?",
                                "options": ["Preorder", "Inorder", "Postorder", "Level-order"],
                                "correctIndex": 1,
                                "explanation": "Inorder traversal visits Left -> Node -> Right, which visits all smaller keys before the current node and larger keys afterward."
                            }
                        ]
                    },
                    {
                        "slug": "trees-graphs-dp",
                        "name": "Trees, Graphs & Dynamic Programming",
                        "concept": "BFS finds shortest paths in unweighted graphs using a queue; DFS explores depth-first via recursion or a stack; DP optimizes overlapping subproblems with optimal substructure.",
                        "qa": [
                            {
                                "id": "dsa-q4",
                                "difficulty": "Beginner",
                                "question": "When would you choose BFS over DFS on a graph?",
                                "answer": "Use BFS when finding the shortest path (fewest edges) in an unweighted graph or exploring level by level. Use DFS for topological sorting, cycle detection, connected components, and backtracking problems where exploring full paths matters.",
                                "example": "Shortest number of hops between two network routers uses BFS; checking course prerequisite cycles uses DFS or Kahn's algorithm.",
                                "commonMistake": "Claiming DFS finds the shortest path in unweighted graphs.",
                                "followUps": ["What algorithm replaces BFS when edge weights are non-negative?"]
                            },
                            {
                                "id": "dsa-q5",
                                "difficulty": "Intermediate",
                                "question": "How do you decide between memoization (top-down DP) and tabulation (bottom-up DP)?",
                                "answer": "Memoization mirrors the recursive recurrence directly and computes only reachable subproblems, which is great for sparse state spaces. Tabulation iterates iteratively in dependency order, avoids recursion stack overflow, and often allows space optimization (e.g., rolling arrays).",
                                "example": "0/1 Knapsack bottom-up tabulation can be reduced from O(N*W) space to O(W) by iterating capacity backwards.",
                                "commonMistake": "Using top-down recursion on deep chains (n = 10^5) where Python/Java hits recursion stack limits.",
                                "followUps": ["How do you reconstruct the chosen items from a DP table?"]
                            }
                        ],
                        "mcqs": [
                            {
                                "id": "dsa-m4",
                                "difficulty": "Intermediate",
                                "question": "Dijkstra's algorithm fails to guarantee shortest paths when the graph contains:",
                                "options": ["Cycles with positive weights", "Disconnected components", "Negative edge weights", "Dense edges"],
                                "correctIndex": 2,
                                "explanation": "Dijkstra assumes once a vertex is finalized with minimum distance, no future path can reduce it—which breaks with negative edge weights."
                            },
                            {
                                "id": "dsa-m5",
                                "difficulty": "Advanced",
                                "question": "What is the time complexity of Kahn's topological sort using an adjacency list?",
                                "options": ["O(V^2)", "O(V + E)", "O(E log V)", "O(V log E)"],
                                "correctIndex": 1,
                                "explanation": "Each vertex is enqueued and dequeued at most once and each directed edge is inspected once, yielding O(V + E)."
                            }
                        ]
                    }
                ]
            },
            {
                "slug": "oop",
                "name": "Object-Oriented Programming",
                "summary": "Encapsulation, abstraction, inheritance, polymorphism, SOLID principles, and composition.",
                "topics": [
                    {
                        "slug": "core-pillars-solid",
                        "name": "Four Pillars & SOLID Design",
                        "concept": "OOP structures software around cohesive objects that hide internal state (encapsulation), expose minimal contracts (abstraction), and support interchangeable behavior (polymorphism).",
                        "qa": [
                            {
                                "id": "oop-q1",
                                "difficulty": "Beginner",
                                "question": "What is the real difference between abstraction and encapsulation?",
                                "answer": "Encapsulation bundles data and methods while restricting direct external mutation (implementation hiding via access controls). Abstraction hides unnecessary complexity behind a clean interface describing what an object does rather than how it does it.",
                                "example": "A PaymentGateway interface exposes charge(amount) (abstraction), while StripeGateway keeps API tokens and retry counters private (encapsulation).",
                                "commonMistake": "Using both terms interchangeably as just 'making fields private'.",
                                "followUps": ["When should you favor composition over inheritance?"]
                            },
                            {
                                "id": "oop-q2",
                                "difficulty": "Intermediate",
                                "question": "Compare compile-time polymorphism and runtime polymorphism.",
                                "answer": "Compile-time polymorphism (method overloading, operator overloading, generics) is resolved by the compiler using parameter signatures. Runtime polymorphism (method overriding via virtual dispatch/interfaces) resolves the concrete method implementation dynamically based on the object's actual runtime type.",
                                "example": "Calling evaluator.score(answer) on a TextEvaluator vs VideoEvaluator reference dispatches dynamically at runtime.",
                                "commonMistake": "Calling static method hiding in Java runtime polymorphism.",
                                "followUps": ["How does a vtable work under the hood in C++?"]
                            },
                            {
                                "id": "oop-q3",
                                "difficulty": "Advanced",
                                "question": "Explain the Liskov Substitution Principle with a counterexample.",
                                "answer": "LSP states that subtypes must be substitutable for their base types without breaking caller expectations or invariants. Classic counterexample: making Square inherit from Rectangle where setWidth also mutates height breaks code expecting width and height to vary independently.",
                                "example": "Instead of Square extending mutable Rectangle, define an immutable Shape interface with area() or separate mutable types.",
                                "commonMistake": "Treating 'is-a' in English as automatic justification for class inheritance.",
                                "followUps": ["How does Dependency Inversion simplify unit testing?"]
                            }
                        ],
                        "mcqs": [
                            {
                                "id": "oop-m1",
                                "difficulty": "Beginner",
                                "question": "Which OOP principle lets one interface reference invoke different implementations at runtime?",
                                "options": ["Encapsulation", "Runtime polymorphism", "Method overloading", "Constructor chaining"],
                                "correctIndex": 1,
                                "explanation": "Runtime polymorphism uses dynamic dispatch to execute the concrete subclass's overridden method."
                            },
                            {
                                "id": "oop-m2",
                                "difficulty": "Intermediate",
                                "question": "Why is composition often preferred over deep inheritance hierarchies?",
                                "options": [
                                    "Composition uses less RAM",
                                    "Composition reduces tight coupling and allows behavior changes at runtime",
                                    "Inheritance is deprecated in Java/C++",
                                    "Composition eliminates interfaces"
                                ],
                                "correctIndex": 1,
                                "explanation": "Composition delegates to smaller focused components, avoiding fragile base-class changes and rigid hierarchies."
                            }
                        ]
                    }
                ]
            },
            {
                "slug": "dbms",
                "name": "Database Management Systems",
                "summary": "ACID transactions, normalization, indexing, concurrency control, and isolation levels.",
                "topics": [
                    {
                        "slug": "acid-normalization-indexes",
                        "name": "ACID, Normalization & B+ Tree Indexes",
                        "concept": "Relational databases preserve integrity through ACID transactions, reduce anomalies via normalization (1NF–BCNF), and accelerate lookups with B+ tree indexes.",
                        "qa": [
                            {
                                "id": "dbms-q1",
                                "difficulty": "Beginner",
                                "question": "Explain each letter of ACID with a concrete banking example.",
                                "answer": "Atomicity ensures debit and credit either both commit or both roll back. Consistency ensures constraints (like non-negative balance) hold before and after the transaction. Isolation prevents concurrent transfers from reading uncommitted intermediate states. Durability guarantees committed transfers survive power loss via write-ahead logs.",
                                "example": "PostgreSQL writes changes to WAL (Write-Ahead Log) before acknowledging COMMIT so crash recovery replays committed transactions.",
                                "commonMistake": "Confusing Consistency in ACID (schema/constraint validity) with Consistency in CAP (linearizable replica reads).",
                                "followUps": ["What is the difference between Read Committed and Serializable isolation?"]
                            },
                            {
                                "id": "dbms-q2",
                                "difficulty": "Intermediate",
                                "question": "Why do relational databases prefer B+ trees over hash indexes for general indexing?",
                                "answer": "B+ trees store keys in sorted leaf nodes linked sequentially, enabling both O(log n) equality lookups AND fast range queries (BETWEEN, <, >, ORDER BY, prefix LIKE). Hash indexes only support exact equality and cannot accelerate range scans or sorting.",
                                "example": "Querying interview_sessions WHERE created_at >= '2026-12-01' ORDER BY created_at DESC uses a B+ tree range scan directly.",
                                "commonMistake": "Claiming B+ trees are faster than hash indexes for every single equality lookup.",
                                "followUps": ["What is a covering index (index-only scan)?"]
                            },
                            {
                                "id": "dbms-q3",
                                "difficulty": "Advanced",
                                "question": "When is controlled denormalization justified in production databases?",
                                "answer": "When read-heavy analytical or dashboard workloads require expensive multi-table joins on hot paths and profiling proves join latency is the bottleneck. Denormalization trades write complexity and extra storage for faster reads—and must include a clear strategy to keep redundant data synchronized.",
                                "example": "Caching average_score on an interview_sessions row alongside normalized interview_answers avoids aggregating answers on every dashboard load.",
                                "commonMistake": "Denormalizing prematurely before indexing or inspecting EXPLAIN ANALYZE.",
                                "followUps": ["How do you detect and prevent stale denormalized columns?"]
                            }
                        ],
                        "mcqs": [
                            {
                                "id": "dbms-m1",
                                "difficulty": "Beginner",
                                "question": "Which normal form removes transitive dependencies of non-key attributes on the primary key?",
                                "options": ["1NF", "2NF", "3NF", "4NF"],
                                "correctIndex": 2,
                                "explanation": "Third Normal Form (3NF) requires 2NF plus no non-prime attribute transitively depending on a candidate key."
                            },
                            {
                                "id": "dbms-m2",
                                "difficulty": "Intermediate",
                                "question": "Which concurrency anomaly occurs when a transaction reads rows modified by another transaction that later rolls back?",
                                "options": ["Dirty read", "Phantom read", "Lost update", "Deadlock"],
                                "correctIndex": 0,
                                "explanation": "A dirty read reads uncommitted data from an in-flight transaction that may abort."
                            }
                        ]
                    }
                ]
            },
            {
                "slug": "sql",
                "name": "SQL Querying",
                "summary": "Joins, aggregations, window functions, CTEs, and query execution order.",
                "topics": [
                    {
                        "slug": "joins-windows-groupby",
                        "name": "Joins, GROUP BY & Window Functions",
                        "concept": "SQL evaluates FROM/JOIN -> WHERE -> GROUP BY -> HAVING -> SELECT -> ORDER BY -> LIMIT. Window functions compute aggregates across partitions without collapsing rows.",
                        "qa": [
                            {
                                "id": "sql-q1",
                                "difficulty": "Beginner",
                                "question": "What is the difference between WHERE and HAVING?",
                                "answer": "WHERE filters individual rows before grouping and cannot reference aggregate functions like COUNT or AVG. HAVING filters grouped buckets after GROUP BY has run.",
                                "example": "SELECT dept, AVG(cgpa) FROM students WHERE year = 4 GROUP BY dept HAVING AVG(cgpa) > 8.0;",
                                "commonMistake": "Putting non-aggregated row filters inside HAVING, which forces unnecessary grouping of rows that should be discarded early.",
                                "followUps": ["What is the difference between COUNT(*) and COUNT(column_name)?"]
                            },
                            {
                                "id": "sql-q2",
                                "difficulty": "Intermediate",
                                "question": "Compare ROW_NUMBER(), RANK(), and DENSE_RANK() when finding top scorers per department.",
                                "answer": "For tied scores [95, 95, 90]: ROW_NUMBER assigns 1, 2, 3 (arbitrary tie break); RANK assigns 1, 1, 3 (skips 2); DENSE_RANK assigns 1, 1, 2 (no gaps). Use DENSE_RANK when you want the top K distinct scores.",
                                "example": "WITH ranked AS (SELECT name, dept, score, DENSE_RANK() OVER (PARTITION BY dept ORDER BY score DESC) r FROM results) SELECT * FROM ranked WHERE r <= 3;",
                                "commonMistake": "Using ROW_NUMBER() when the interviewer specifically asks to include ties for 2nd place.",
                                "followUps": ["How does a LEFT JOIN filter in WHERE differ from putting the condition in ON?"]
                            }
                        ],
                        "mcqs": [
                            {
                                "id": "sql-m1",
                                "difficulty": "Beginner",
                                "question": "Which clause is evaluated first logically by a SQL engine?",
                                "options": ["SELECT", "WHERE", "FROM", "ORDER BY"],
                                "correctIndex": 2,
                                "explanation": "SQL logically builds the working dataset from FROM/JOIN before filtering in WHERE and projecting columns in SELECT."
                            },
                            {
                                "id": "sql-m2",
                                "difficulty": "Intermediate",
                                "question": "What does COUNT(email) return compared to COUNT(*)?",
                                "options": [
                                    "Always identical",
                                    "COUNT(email) excludes rows where email IS NULL",
                                    "COUNT(email) counts only distinct values",
                                    "COUNT(*) excludes rows with any NULL"
                                ],
                                "correctIndex": 1,
                                "explanation": "COUNT(column) counts non-NULL values in that column, whereas COUNT(*) counts every row."
                            }
                        ]
                    }
                ]
            },
            {
                "slug": "os",
                "name": "Operating Systems",
                "summary": "Processes vs threads, CPU scheduling, deadlocks, virtual memory, and synchronization.",
                "topics": [
                    {
                        "slug": "processes-threads-memory",
                        "name": "Processes, Threads, Deadlocks & Paging",
                        "concept": "Processes isolate virtual address spaces while threads share memory within a process. Synchronization primitives prevent race conditions, and virtual memory maps pages onto physical frames.",
                        "qa": [
                            {
                                "id": "os-q1",
                                "difficulty": "Beginner",
                                "question": "What resources do threads in the same process share, and what does each thread keep private?",
                                "answer": "Threads share code segment, heap memory, global variables, and open file descriptors. Each thread keeps its own stack, program counter (instruction pointer), CPU registers, and thread ID.",
                                "example": "In a web worker pool, shared heap state requires mutexes/locks, while local variables on each thread's stack remain private.",
                                "commonMistake": "Saying threads share the stack.",
                                "followUps": ["Why is a process context switch heavier than a thread context switch?"]
                            },
                            {
                                "id": "os-q2",
                                "difficulty": "Intermediate",
                                "question": "Name the four Coffman conditions required for a deadlock and how systems break one in practice.",
                                "answer": "Mutual exclusion, hold and wait, no preemption, and circular wait. In application code, circular wait is most practically broken by enforcing a strict global lock ordering (always acquire lock A before lock B).",
                                "example": "When transferring between two accounts, always lock min(id1, id2) first, then max(id1, id2).",
                                "commonMistake": "Listing only two or three conditions or confusing deadlock with livelock/starvation.",
                                "followUps": ["What is thrashing in virtual memory and how does working-set scheduling prevent it?"]
                            }
                        ],
                        "mcqs": [
                            {
                                "id": "os-m1",
                                "difficulty": "Beginner",
                                "question": "Which component caches recent virtual-to-physical page translations in hardware?",
                                "options": ["ALU", "TLB (Translation Lookaside Buffer)", "DMA controller", "L3 victim buffer"],
                                "correctIndex": 1,
                                "explanation": "The TLB is a fast associative cache inside the MMU storing recent virtual page -> physical frame mappings."
                            },
                            {
                                "id": "os-m2",
                                "difficulty": "Intermediate",
                                "question": "Which scheduling algorithm minimizes average waiting time if burst lengths are known in advance?",
                                "options": ["Round Robin", "FCFS", "Shortest Job First (SJF)", "Priority without aging"],
                                "correctIndex": 2,
                                "explanation": "SJF (and preemptive SRTF) provably minimizes average waiting time, though it can starve long jobs."
                            }
                        ]
                    }
                ]
            },
            {
                "slug": "cn",
                "name": "Computer Networks",
                "summary": "TCP/UDP, HTTP/HTTPS, TLS handshake, DNS, routing, and REST architecture.",
                "topics": [
                    {
                        "slug": "tcp-http-dns",
                        "name": "TCP/UDP, DNS & HTTPS",
                        "concept": "Layered networking separates physical transmission from IP routing, reliable transport (TCP), and application protocols (HTTP/TLS).",
                        "qa": [
                            {
                                "id": "cn-q1",
                                "difficulty": "Beginner",
                                "question": "Compare TCP and UDP with real-world use cases.",
                                "answer": "TCP is connection-oriented and guarantees ordered, reliable delivery with congestion and flow control—ideal for HTTP APIs, databases, and file transfers. UDP is connectionless with minimal overhead and no automatic retransmission—ideal for DNS queries, live audio/video WebRTC streams, and real-time multiplayer state.",
                                "example": "Video calls use UDP because retransmitting a 2-second-old audio packet hurts live conversation more than dropping one frame.",
                                "commonMistake": "Saying UDP is 'never used in reliable apps' (QUIC/HTTP3 builds reliability over UDP).",
                                "followUps": ["Walk through the TCP 3-way handshake."]
                            },
                            {
                                "id": "cn-q2",
                                "difficulty": "Intermediate",
                                "question": "What happens step by step when you type https://preppilot.ai in a browser?",
                                "answer": "1. Browser checks DNS cache and resolves domain to an IP via recursive DNS resolver. 2. Establishes TCP 3-way handshake (SYN, SYN-ACK, ACK). 3. Performs TLS handshake: verifies server certificate chain against trusted CAs and negotiates symmetric session keys. 4. Sends encrypted HTTP GET request; server responds with HTML/assets. 5. Browser parses DOM/CSSOM, executes JS, and renders.",
                                "example": "TLS uses asymmetric cryptography during the handshake to agree on a fast symmetric cipher (AES-GCM/ChaCha20) for bulk traffic.",
                                "commonMistake": "Claiming HTTPS encrypts all traffic using RSA public-key encryption directly.",
                                "followUps": ["What does HTTP status 401 mean versus 403?"]
                            }
                        ],
                        "mcqs": [
                            {
                                "id": "cn-m1",
                                "difficulty": "Beginner",
                                "question": "Which HTTP status code indicates the client is authenticated but lacks permission to access a resource?",
                                "options": ["400 Bad Request", "401 Unauthorized", "403 Forbidden", "404 Not Found"],
                                "correctIndex": 2,
                                "explanation": "401 indicates missing or invalid authentication; 403 indicates valid identity without authorization."
                            },
                            {
                                "id": "cn-m2",
                                "difficulty": "Intermediate",
                                "question": "Which layer of the OSI model handles logical IP addressing and packet routing?",
                                "options": ["Data Link (Layer 2)", "Network (Layer 3)", "Transport (Layer 4)", "Session (Layer 5)"],
                                "correctIndex": 1,
                                "explanation": "Layer 3 (Network layer) handles IP addressing and routing across interconnected networks."
                            }
                        ]
                    }
                ]
            },
            {
                "slug": "se",
                "name": "Software Engineering",
                "summary": "SDLC, testing pyramid, Git workflows, CI/CD, and code quality practices.",
                "topics": [
                    {
                        "slug": "testing-git-cicd",
                        "name": "Testing Strategy, Git & CI/CD",
                        "concept": "Reliable software delivery combines clean version control, automated tests across unit/integration/E2E layers, and repeatable CI/CD pipelines.",
                        "qa": [
                            {
                                "id": "se-q1",
                                "difficulty": "Beginner",
                                "question": "How do unit tests, integration tests, and end-to-end tests complement each other?",
                                "answer": "Unit tests verify small pure functions quickly in isolation. Integration tests verify boundaries like API routes talking to a real database. End-to-end tests exercise critical user journeys through the browser. Having many fast unit tests, solid integration coverage, and targeted E2E checks balances speed with confidence.",
                                "example": "Testing password hashing and score calculation with unit tests, auth isolation with integration tests, and signup->interview flow with E2E.",
                                "commonMistake": "Mocking everything in integration tests so database schema bugs slip into production.",
                                "followUps": ["What is the difference between git merge and git rebase?"]
                            }
                        ],
                        "mcqs": [
                            {
                                "id": "se-m1",
                                "difficulty": "Beginner",
                                "question": "What is the primary risk of running `git rebase` on a branch already pushed and shared with teammates?",
                                "options": [
                                    "It deletes untracked files",
                                    "It rewrites commit hashes, causing divergent histories for collaborators",
                                    "It disables merge commits forever",
                                    "It strips commit messages"
                                ],
                                "correctIndex": 1,
                                "explanation": "Rebasing creates new commits with different SHAs; rewriting shared history forces teammates to reconcile diverged branches."
                            }
                        ]
                    }
                ]
            },
            {
                "slug": "coa",
                "name": "Computer Architecture",
                "summary": "CPU pipelining, cache hierarchy, locality, and memory layout.",
                "topics": [
                    {
                        "slug": "caches-pipelining",
                        "name": "Cache Hierarchy & CPU Pipelining",
                        "concept": "CPU caches exploit temporal and spatial locality to bridge the speed gap between registers and main DRAM, while pipelining overlaps instruction stages.",
                        "qa": [
                            {
                                "id": "coa-q1",
                                "difficulty": "Intermediate",
                                "question": "Why is iterating a 2D array row-by-row significantly faster than column-by-column in C/C++?",
                                "answer": "C/C++ stores 2D arrays in row-major order, so adjacent elements in a row reside in contiguous memory and load together into the same 64-byte CPU cache line (spatial locality). Column-by-column traversal jumps across rows by a large stride, triggering frequent L1/L2 cache misses.",
                                "example": "On a 4096x4096 integer matrix, row-major traversal can run 5x–10x faster than column-major traversal.",
                                "commonMistake": "Attributing the difference solely to Big-O complexity (both are O(N^2)).",
                                "followUps": ["What are structural, data, and control hazards in a 5-stage pipeline?"]
                            }
                        ],
                        "mcqs": [
                            {
                                "id": "coa-m1",
                                "difficulty": "Intermediate",
                                "question": "Which principle explains why accessing elements adjacent to a recently fetched memory address is fast?",
                                "options": ["Temporal locality", "Spatial locality", "Write-through coherence", "Branch prediction"],
                                "correctIndex": 1,
                                "explanation": "Spatial locality means nearby memory addresses are fetched together into the same cache line."
                            }
                        ]
                    }
                ]
            },
            {
                "slug": "cybersecurity",
                "name": "Cybersecurity Fundamentals",
                "summary": "Authentication security, OWASP Top 10, SQL injection, XSS, CSRF, and cryptography.",
                "topics": [
                    {
                        "slug": "web-security-auth",
                        "name": "OWASP Top 10 & Safe Authentication",
                        "concept": "Defense-in-depth protects web applications through parameterized queries, context-aware output encoding, salted slow password hashing, and strict object-level authorization.",
                        "qa": [
                            {
                                "id": "sec-q1",
                                "difficulty": "Beginner",
                                "question": "Why should passwords be hashed with scrypt, bcrypt, or Argon2 instead of SHA-256?",
                                "answer": "SHA-256 is designed to be extremely fast, allowing attackers with GPUs to test billions of guesses per second if a database leaks. Password hashing algorithms like Argon2, scrypt, and bcrypt add unique per-user salts and configurable CPU/memory work factors that drastically slow brute-force cracking.",
                                "example": "PrepPilot uses Werkzeug's salted scrypt hashing so two identical passwords produce completely different hashes.",
                                "commonMistake": "Saying 'encrypt passwords with AES' instead of one-way salted hashing.",
                                "followUps": ["What is Broken Object Level Authorization (IDOR) and how do you prevent it?"]
                            }
                        ],
                        "mcqs": [
                            {
                                "id": "sec-m1",
                                "difficulty": "Beginner",
                                "question": "What is the primary defense against SQL Injection?",
                                "options": [
                                    "Hiding SQL errors from the frontend",
                                    "Using parameterized queries / prepared statements",
                                    "Escaping single quotes with regex",
                                    "Using HTTPS"
                                ],
                                "correctIndex": 1,
                                "explanation": "Parameterized queries separate SQL code from user-supplied data so input can never alter query syntax."
                            }
                        ]
                    }
                ]
            },
            {
                "slug": "webdev",
                "name": "Web Development",
                "summary": "Browser rendering, React state, REST APIs, CORS, and performance optimization.",
                "topics": [
                    {
                        "slug": "frontend-backend-web",
                        "name": "REST, CORS & Frontend Performance",
                        "concept": "Modern web apps coordinate browser rendering, API contracts, cross-origin security policies, and clean state ownership.",
                        "qa": [
                            {
                                "id": "web-q1",
                                "difficulty": "Beginner",
                                "question": "Why does CORS exist and where is it enforced?",
                                "answer": "Cross-Origin Resource Sharing (CORS) is a browser-enforced security policy that controls which frontend origins may read responses from a backend on a different origin. It prevents malicious sites from silently reading private data from another logged-in domain. Servers explicitly allow trusted origins via Access-Control-Allow-Origin headers.",
                                "example": "When PrepPilot's frontend runs on Vercel and the Flask API runs on Render, the backend whitelists the Vercel origin in CORS_ORIGINS.",
                                "commonMistake": "Thinking CORS blocks server-to-server curl requests or protects APIs without authentication.",
                                "followUps": ["What triggers a CORS OPTIONS preflight request?"]
                            }
                        ],
                        "mcqs": [
                            {
                                "id": "web-m1",
                                "difficulty": "Intermediate",
                                "question": "Which HTTP method is defined as both safe and idempotent?",
                                "options": ["POST", "PUT", "GET", "PATCH"],
                                "correctIndex": 2,
                                "explanation": "GET is safe (no server state mutation expected) and idempotent (repeating it has the same effect)."
                            }
                        ]
                    }
                ]
            },
            {
                "slug": "prog-fundamentals",
                "name": "Programming Fundamentals",
                "summary": "Memory models, call stack vs heap, recursion, concurrency basics, and clean code.",
                "topics": [
                    {
                        "slug": "memory-stack-heap",
                        "name": "Stack vs Heap, Pass-by-Value & Edge Cases",
                        "concept": "Understanding stack frames, heap allocation, mutability, and numeric overflow prevents subtle bugs in coding interviews.",
                        "qa": [
                            {
                                "id": "pf-q1",
                                "difficulty": "Beginner",
                                "question": "How does stack memory differ from heap memory during program execution?",
                                "answer": "The call stack stores function frames, local primitives, and return addresses in LIFO order with automatic cleanup when functions return. The heap stores dynamically allocated objects with flexible lifetimes managed manually (C/C++) or by garbage collection (Java/Python/JS).",
                                "example": "Unbounded recursion exhausts the finite call stack (StackOverflowError), while retaining unused references in a global list leaks heap memory.",
                                "commonMistake": "Assuming garbage-collected languages like Java or Python cannot suffer memory leaks.",
                                "followUps": ["Why can `(left + right) / 2` overflow in C++ or Java binary search?"]
                            }
                        ],
                        "mcqs": [
                            {
                                "id": "pf-m1",
                                "difficulty": "Beginner",
                                "question": "In C++ or Java, which midpoint formula avoids signed 32-bit integer overflow when left and right are large?",
                                "options": [
                                    "(left + right) / 2",
                                    "left + (right - left) / 2",
                                    "(left * right) / 2",
                                    "right - left / 2"
                                ],
                                "correctIndex": 1,
                                "explanation": "Computing (right - left) first stays within integer range before adding to left."
                            }
                        ]
                    }
                ]
            }
        ]
    },
    {
        "slug": "ece",
        "name": "Electronics & Communication (ECE)",
        "shortName": "ECE",
        "description": "Digital electronics, VLSI timing, signals & systems, communication protocols, and embedded systems.",
        "subjects": [
            {
                "slug": "digital-vlsi",
                "name": "Digital Electronics & Timing",
                "summary": "Combinational/sequential logic, setup & hold time, metastability, and FSMs.",
                "topics": [
                    {
                        "slug": "setup-hold-fsm",
                        "name": "Setup Time, Hold Time & Clocking",
                        "concept": "Synchronous digital circuits rely on flip-flops sampling stable inputs around clock edges without violating setup or hold constraints.",
                        "qa": [
                            {
                                "id": "ece-q1",
                                "difficulty": "Intermediate",
                                "question": "Explain setup time and hold time violations and how each is fixed.",
                                "answer": "Setup time is the minimum window data must remain stable BEFORE the active clock edge; hold time is the minimum window AFTER the clock edge. Setup violations can be fixed by lowering clock frequency, shortening combinational logic delay, or pipelining. Hold violations are independent of clock frequency and must be fixed in silicon by adding delay buffers on the fast path.",
                                "example": "If T_clk_to_q + T_comb + T_setup > T_period, you have a setup violation.",
                                "commonMistake": "Claiming reducing the clock frequency fixes a hold time violation.",
                                "followUps": ["What causes metastability when crossing clock domains, and how does a 2-FF synchronizer help?"]
                            }
                        ],
                        "mcqs": [
                            {
                                "id": "ece-m1",
                                "difficulty": "Intermediate",
                                "question": "Which statement about a hold-time violation in a synchronous flip-flop path is TRUE?",
                                "options": [
                                    "It can always be resolved by lowering the clock frequency",
                                    "It is independent of clock period and requires increasing data path delay or fixing skew",
                                    "It only happens in asynchronous latches",
                                    "It occurs when combinational logic is too slow"
                                ],
                                "correctIndex": 1,
                                "explanation": "Hold time compares arrival at the same clock edge; slowing the clock does not fix a path that arrives too early."
                            }
                        ]
                    }
                ]
            },
            {
                "slug": "signals-embedded",
                "name": "Signals & Embedded Interfaces",
                "summary": "Nyquist sampling, filters, UART, SPI, and I2C communication.",
                "topics": [
                    {
                        "slug": "nyquist-protocols",
                        "name": "Nyquist Theorem & Serial Buses (SPI/I2C/UART)",
                        "concept": "Accurate signal digitization requires sampling above twice the highest frequency component, while embedded boards trade pins, speed, and addressing across UART, SPI, and I2C.",
                        "qa": [
                            {
                                "id": "ece-q2",
                                "difficulty": "Beginner",
                                "question": "Compare SPI, I2C, and UART when connecting sensors to a microcontroller.",
                                "answer": "UART is asynchronous point-to-point (2 wires TX/RX) with matched baud rates. I2C is synchronous multi-device over 2 wires (SDA/SCL) using device addresses at moderate speed (100kHz–400kHz). SPI is synchronous full-duplex using 4+ wires (MOSI, MISO, SCLK, CS per slave) offering the highest throughput.",
                                "example": "Use I2C for multiple slow temperature/IMU sensors to save GPIO pins; use SPI for high-speed displays or SD cards.",
                                "commonMistake": "Forgetting that I2C requires pull-up resistors on SDA and SCL.",
                                "followUps": ["Why do we place an anti-aliasing low-pass filter before an ADC?"]
                            }
                        ],
                        "mcqs": [
                            {
                                "id": "ece-m2",
                                "difficulty": "Beginner",
                                "question": "To avoid aliasing of a bandlimited signal with maximum frequency 4 kHz, the sampling rate must be:",
                                "options": ["At least 2 kHz", "Exactly 4 kHz", "Strictly greater than 8 kHz", "At least 16 kHz"],
                                "correctIndex": 2,
                                "explanation": "By Nyquist-Shannon theorem, fs > 2 * fmax = 8 kHz."
                            }
                        ]
                    }
                ]
            }
        ]
    },
    {
        "slug": "eee",
        "name": "Electrical & Electronics (EEE)",
        "shortName": "EEE",
        "description": "AC circuits, power factor, electrical machines, transformers, and power systems.",
        "subjects": [
            {
                "slug": "machines-power",
                "name": "Electrical Machines & Power Systems",
                "summary": "Transformers, induction vs synchronous motors, power factor, and protection.",
                "topics": [
                    {
                        "slug": "power-factor-motors",
                        "name": "Power Factor & AC Motors",
                        "concept": "Inductive industrial loads draw lagging reactive power, raising line current and I^2R losses; capacitor banks supply leading VARs locally to improve power factor.",
                        "qa": [
                            {
                                "id": "eee-q1",
                                "difficulty": "Beginner",
                                "question": "Why are transformers rated in kVA instead of kW?",
                                "answer": "Transformer copper losses depend on current (I^2R) and core losses depend on voltage (frequency/flux). Neither loss depends on the load's power factor angle. Since maximum safe heating depends on V * I regardless of power factor, transformers are rated in kVA.",
                                "example": "A 100 kVA transformer delivers 100 kW at unity power factor but only 80 kW at 0.8 PF while carrying the same rated current.",
                                "commonMistake": "Saying transformers don't work with reactive power.",
                                "followUps": ["Why can a 3-phase induction motor never run at exact synchronous speed?"]
                            }
                        ],
                        "mcqs": [
                            {
                                "id": "eee-m1",
                                "difficulty": "Beginner",
                                "question": "Installing a capacitor bank in parallel with an inductive factory load primarily:",
                                "options": [
                                    "Increases line current",
                                    "Improves (raises) lagging power factor and reduces line current",
                                    "Reduces supply frequency",
                                    "Eliminates active power consumption"
                                ],
                                "correctIndex": 1,
                                "explanation": "Capacitors supply leading reactive power locally, reducing net reactive current drawn from the utility feeder."
                            }
                        ]
                    }
                ]
            }
        ]
    },
    {
        "slug": "mech",
        "name": "Mechanical Engineering",
        "shortName": "Mechanical",
        "description": "Thermodynamics, strength of materials, fluid mechanics, and manufacturing processes.",
        "subjects": [
            {
                "slug": "thermo-som",
                "name": "Thermodynamics & Strength of Materials",
                "summary": "Laws of thermodynamics, stress-strain, fatigue, and heat transfer.",
                "topics": [
                    {
                        "slug": "laws-stress-fatigue",
                        "name": "Thermodynamic Cycles & Material Failure",
                        "concept": "Engineering design balances thermodynamic efficiency limits against static yield, stress concentrations, and cyclic fatigue life.",
                        "qa": [
                            {
                                "id": "mech-q1",
                                "difficulty": "Beginner",
                                "question": "What is the difference between ductile failure and brittle failure under tension?",
                                "answer": "Ductile materials (like mild steel) undergo significant plastic deformation and necking before fracturing (cup-and-cone fracture along 45-degree shear planes), giving visible warning. Brittle materials (like cast iron or ceramics) fracture suddenly with minimal plastic strain along planes perpendicular to tensile stress.",
                                "example": "Structural beams favor ductile steel so overload yields noticeably instead of shattering abruptly.",
                                "commonMistake": "Equating high strength directly with high toughness.",
                                "followUps": ["How does adding a generous fillet radius reduce fatigue failure?"]
                            }
                        ],
                        "mcqs": [
                            {
                                "id": "mech-m1",
                                "difficulty": "Beginner",
                                "question": "The maximum theoretical thermal efficiency of any heat engine operating between reservoirs T_H and T_C (in Kelvin) is:",
                                "options": ["T_C / T_H", "1 - (T_C / T_H)", "1 - (T_H / T_C)", "(T_H - T_C) / T_C"],
                                "correctIndex": 1,
                                "explanation": "Carnot efficiency equals 1 - T_C / T_H where temperatures are expressed in absolute Kelvin."
                            }
                        ]
                    }
                ]
            }
        ]
    },
    {
        "slug": "civil",
        "name": "Civil Engineering",
        "shortName": "Civil",
        "description": "Concrete technology, structural analysis, and geotechnical foundations.",
        "subjects": [
            {
                "slug": "concrete-structures",
                "name": "Concrete Technology & Structural Design",
                "summary": "Water-cement ratio, curing, RCC design, and soil bearing capacity.",
                "topics": [
                    {
                        "slug": "wcr-rcc",
                        "name": "Water-Cement Ratio & RCC Principles",
                        "concept": "Concrete compressive strength is inversely linked to capillary porosity controlled by the water-cement ratio, while steel reinforcement resists tensile stresses.",
                        "qa": [
                            {
                                "id": "civil-q1",
                                "difficulty": "Beginner",
                                "question": "Why does excess water weaken hardened concrete even though it improves workability?",
                                "answer": "Only a fraction of water is needed for cement hydration. Excess water evaporates during curing, leaving interconnected capillary voids that lower compressive strength and increase permeability to corrosive chlorides. Superplasticizers improve workability without raising the water-cement ratio.",
                                "example": "Lowering w/c ratio from 0.60 to 0.45 substantially raises 28-day compressive strength when properly compacted.",
                                "commonMistake": "Assuming more water always produces stronger hydration.",
                                "followUps": ["Why is steel reinforcement placed near the bottom face of a simply supported beam?"]
                            }
                        ],
                        "mcqs": [
                            {
                                "id": "civil-m1",
                                "difficulty": "Beginner",
                                "question": "In a simply supported RCC beam carrying downward gravity load, primary flexural tension occurs at the:",
                                "options": ["Top fibers", "Neutral axis", "Bottom fibers", "Support bearings only"],
                                "correctIndex": 2,
                                "explanation": "Downward bending compresses top fibers and stretches bottom fibers, where main tensile steel is placed."
                            }
                        ]
                    }
                ]
            }
        ]
    }
]


def get_branch_list() -> list[dict]:
    result = []
    for branch in BRANCH_CATALOG:
        subject_summaries = []
        for subj in branch["subjects"]:
            qa_count = sum(len(t["qa"]) for t in subj["topics"])
            mcq_count = sum(len(t["mcqs"]) for t in subj["topics"])
            subject_summaries.append(
                {
                    "slug": subj["slug"],
                    "name": subj["name"],
                    "summary": subj["summary"],
                    "topicCount": len(subj["topics"]),
                    "qaCount": qa_count,
                    "mcqCount": mcq_count,
                }
            )
        result.append(
            {
                "slug": branch["slug"],
                "name": branch["name"],
                "shortName": branch["shortName"],
                "description": branch["description"],
                "subjects": subject_summaries,
            }
        )
    return result


def get_subject_detail(branch_slug: str, subject_slug: str) -> dict | None:
    for branch in BRANCH_CATALOG:
        if branch["slug"] != branch_slug:
            continue
        for subj in branch["subjects"]:
            if subj["slug"] == subject_slug:
                return {
                    "branchSlug": branch["slug"],
                    "branchName": branch["name"],
                    **subj,
                }
    return None
