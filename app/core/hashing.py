import hashlib
from bisect import bisect


class ConsistentHashRing:
    def __init__(self, nodes: list[str], virtual_nodes: int = 100):
        self.virtual_nodes = virtual_nodes
        self.ring: dict[int, str] = {}
        self.sorted_keys: list[int] = []

        for node in nodes:
            self.add_node(node)

    def _hash(self, key: str) -> int:
        """Use SHA-256 for a stable, deterministic hash."""
        return int(hashlib.sha256(key.encode("utf-8")).hexdigest(), 16)

    def add_node(self, node: str) -> None:
        """Add a physical node and its virtual nodes to the ring."""
        for i in range(self.virtual_nodes):
            v_node_key = f"{node}:{i}"
            h = self._hash(v_node_key)
            self.ring[h] = node
            self.sorted_keys.append(h)
        self.sorted_keys.sort()

    def remove_node(self, node: str) -> None:
        """Remove a physical node and its virtual nodes from the ring."""
        for i in range(self.virtual_nodes):
            v_node_key = f"{node}:{i}"
            h = self._hash(v_node_key)
            if h in self.ring:
                del self.ring[h]
                self.sorted_keys.remove(h)

    def get_node(self, key: str) -> str:
        """Given a key, return the responsible physical node."""
        if not self.ring:
            raise ValueError("Hash ring is empty")
            
        h = self._hash(key)
        idx = bisect(self.sorted_keys, h)
        if idx == len(self.sorted_keys):
            # Wrap around
            idx = 0
            
        return self.ring[self.sorted_keys[idx]]
