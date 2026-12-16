"""Directed module graph. A -> B means A imports B."""
from collections import deque


def reverse(graph):
    result = {key: set() for key in graph}
    for key, targets in graph.items():
        for target in targets:
            result[target].add(key)
    return result


def cycles(graph):
    """Iterative Kosaraju, including self loops."""
    seen, order = set(), []
    for start in graph:
        stack = [(start, False)]
        while stack:
            node, done = stack.pop()
            if done:
                order.append(node)
            elif node not in seen:
                seen.add(node)
                stack.append((node, True))
                stack.extend((child, False) for child in graph[node])
    back = reverse(graph)
    groups = []
    while order:
        node = order.pop()
        if node not in seen:
            continue
        seen.remove(node)
        group = [node]
        for member in group:
            for child in back[member]:
                if child in seen:
                    seen.remove(child)
                    group.append(child)
        if len(group) > 1 or node in graph[node]:
            groups.append(sorted(group))
    return sorted(groups)


def impact(back, start):
    """A shortest-path tree pointing toward the changed module."""
    parent = {start: None}
    queue = deque([start])
    while queue:
        current = queue.popleft()
        for caller in sorted(back[current]):
            if caller not in parent:
                parent[caller] = current
                queue.append(caller)
    del parent[start]
    return parent
