from dataclasses import dataclass, field
from typing import List

from .generator import DistributedIdGenerator


@dataclass(frozen=True)
class DataCenter:
    datacenter_id: int


@dataclass
class Node:
    machine_id: int
    datacenter: DataCenter
    generator: DistributedIdGenerator = field(init=False)

    def __post_init__(self) -> None:
        self.generator = DistributedIdGenerator(
            datacenter_id=self.datacenter.datacenter_id,
            machine_id=self.machine_id,
        )

    def generate_ids(self, count: int) -> List[int]:
        return [self.generator.generate_id() for _ in range(count)]
