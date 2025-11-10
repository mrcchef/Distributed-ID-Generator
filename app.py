from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List

"""
INFO: Snowflake-style 64-bit ID generator driver.
Layout (MSB -> LSB):
- 1 bit  : sign (0 = positive)
- 41 bits: timestamp (ms since custom epoch, here 2020-01-01T00:00:00Z)
- 5 bits : datacenter id
- 5 bits : machine id
- 12 bits: per-ms sequence

This file contains only driver/demo code. Implementation lives in the `snowflake` package.
"""

from snowflake import DataCenter, DistributedIdGenerator, Node, generate_for_node


def print_max_sequence_per_timestamp_dc_machine(ids: List[int]) -> None:
    # Map: (timestamp, datacenter_id, machine_id) -> max sequence
    max_seq_by_key: Dict[tuple, int] = defaultdict(int)
    for id_value in ids:
        segs = DistributedIdGenerator.to_int_segments(id_value)
        key = (segs["timestamp"], segs["datacenter"], segs["machine"])
        seq = segs["sequence"]
        if seq > max_seq_by_key[key]:
            max_seq_by_key[key] = seq

    for (ts, dc, machine), max_seq in sorted(max_seq_by_key.items()):
        print(
            f"timestamp={ts}, datacenter_id={dc}, machine_id={machine}: max sequence={max_seq}"
        )


def main() -> None:
    # Create 2 clusters (datacenters)
    dc0 = DataCenter(datacenter_id=0)
    dc1 = DataCenter(datacenter_id=1)

    # Create 6 nodes distributed across the 2 datacenters
    nodes: List[Node] = [
        Node(machine_id=0, datacenter=dc0),
        Node(machine_id=1, datacenter=dc0),
        Node(machine_id=2, datacenter=dc0),
        Node(machine_id=0, datacenter=dc1),
        Node(machine_id=1, datacenter=dc1),
        Node(machine_id=2, datacenter=dc1),
    ]

    ids_per_node = 4096

    id_to_meta: Dict[int, Dict[str, int]] = {}

    with ThreadPoolExecutor(max_workers=len(nodes)) as executor:
        future_to_node = {
            executor.submit(generate_for_node, node, ids_per_node): node
            for node in nodes
        }
        for future in as_completed(future_to_node):
            node = future_to_node[future]
            try:
                partial_results = future.result()
            except Exception as exc:
                raise RuntimeError(f"Node {node} failed to generate IDs") from exc

            # Merge results, ensuring uniqueness
            for id_value, meta in partial_results.items():
                if id_value in id_to_meta:
                    raise AssertionError(
                        "Duplicate ID generated across nodes, which should not happen"
                    )
                id_to_meta[id_value] = meta

    # Sort IDs and print in order
    sorted_ids = sorted(id_to_meta.keys())

    # Basic validation: monotonicity in sorted order and correct count
    total_expected = len(nodes) * ids_per_node
    assert len(sorted_ids) == total_expected, "Missing IDs in the final aggregation"
    for i in range(1, len(sorted_ids)):
        assert (
            sorted_ids[i] > sorted_ids[i - 1]
        ), "IDs are not strictly increasing after sort"

    # Output
    # print(f"Generated {len(sorted_ids)} IDs across {len(nodes)} nodes:")
    # for id_value in sorted_ids:
    #     meta = id_to_meta[id_value]
    #     print(
    #         f"{id_value}  (cluster_id={meta['cluster_id']}, node_id={meta['node_id']})"
    #     )

    print("\nMax sequence by (timestamp, datacenter_id, machine_id):")
    print_max_sequence_per_timestamp_dc_machine(sorted_ids)


if __name__ == "__main__":
    main()
