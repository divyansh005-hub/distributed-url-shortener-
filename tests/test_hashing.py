import pytest
from app.core.hashing import ConsistentHashRing

def test_hash_ring_deterministic():
    ring = ConsistentHashRing(["node1", "node2", "node3"])
    node_a = ring.get_node("my_short_code_1")
    node_b = ring.get_node("my_short_code_1")
    assert node_a == node_b

def test_hash_ring_distribution():
    ring = ConsistentHashRing(["node1", "node2", "node3"])
    counts = {"node1": 0, "node2": 0, "node3": 0}
    for i in range(1000):
        node = ring.get_node(f"code_{i}")
        counts[node] += 1
    
    assert all(c > 100 for c in counts.values())

def test_add_remove_node():
    ring = ConsistentHashRing(["node1"])
    assert ring.get_node("key1") == "node1"
    
    ring.add_node("node2")
    
    ring.remove_node("node1")
    assert ring.get_node("key1") == "node2"
    
def test_empty_ring():
    ring = ConsistentHashRing([])
    with pytest.raises(ValueError):
        ring.get_node("key1")
