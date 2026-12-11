"""Minimum spanning tree solver, tuned for CPU time.

Reads the single graph file in /input and writes the exact MST total
weight (or -1 when disconnected) to the matching file in /output.

Method: Kruskal's algorithm.  Every edge is packed into one Python int,
(w << 32) | (u << 16) | v -- valid because w < 2**62 and the vertex
count is at most 50000 < 2**16 -- so sorting the edges is a single
C-level sort of plain ints with no tuple comparisons.  Tokenising and
integer conversion are also left to C (bytes.split + map(int, ...)).

Two cheap exits run before the weights are even parsed: fewer than
n - 1 edges can never connect the graph, and a vertex that appears in
no edge makes it disconnected.  The second check costs one C-level set
build over the endpoints and skips the whole sort on such inputs.

For the Kruskal scan itself there are two component trackers.  Sparse
graphs use union-find with path halving and union by size.  Dense
graphs (many more edges than vertices, so most scanned edges join
vertices already in one component) instead keep a component label per
vertex, making the common reject case two list lookups and a compare;
merging relabels the smaller component's members, so total relabelling
is O(n log n) while the scan stays O(m) with a tiny constant.

All arithmetic is exact Python integer arithmetic, so weights up to
2**62 - 1 and totals past 2**63 are handled in full.
"""

from os import listdir


def solve(data):
    # Header first: two cheap exits need only n and m.
    head = data[:data.find(b"\n")].split()
    n = int(head[0])
    m = int(head[1])
    if n == 1:
        return 0
    if m < n - 1:
        return -1

    toks = data.split()
    us = list(map(int, toks[2::3]))
    vs = list(map(int, toks[3::3]))

    # A vertex on no edge means disconnected, whatever the weights.
    seen = set(us)
    seen.update(vs)
    if len(seen) < n:
        return -1
    del seen

    ws = list(map(int, toks[4::3]))
    del toks
    edges = [(w << 32) | (u << 16) | v for w, u, v in zip(ws, us, vs)]
    del ws, us, vs
    edges.sort()

    need = n - 1
    total = 0
    picked = 0

    if m > 10 * n:
        # Dense graph: component labels, merge the smaller member list.
        label = list(range(n))
        members = [[i] for i in range(n)]
        for key in edges:
            lu = label[(key >> 16) & 65535]
            lv = label[key & 65535]
            if lu != lv:
                if len(members[lu]) < len(members[lv]):
                    lu, lv = lv, lu
                for x in members[lv]:
                    label[x] = lu
                members[lu].extend(members[lv])
                members[lv] = []
                total += key >> 32
                picked += 1
                if picked == need:
                    break
    else:
        # Sparse graph: union-find, path halving, union by size.
        parent = list(range(n))
        size = [1] * n
        for key in edges:
            ru = (key >> 16) & 65535
            rv = key & 65535
            while parent[ru] != ru:
                parent[ru] = parent[parent[ru]]
                ru = parent[ru]
            while parent[rv] != rv:
                parent[rv] = parent[parent[rv]]
                rv = parent[rv]
            if ru != rv:
                if size[ru] < size[rv]:
                    ru, rv = rv, ru
                parent[rv] = ru
                size[ru] += size[rv]
                total += key >> 32
                picked += 1
                if picked == need:
                    break

    return total if picked == need else -1


def main():
    name = listdir("/input")[0]
    with open("/input/" + name, "rb") as f:
        data = f.read()
    answer = solve(data)
    with open("/output/" + name[:-2] + "out", "w") as f:
        f.write(str(answer) + "\n")


if __name__ == "__main__":
    main()
