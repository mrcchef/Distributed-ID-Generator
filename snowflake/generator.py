import threading
import time
from typing import Dict


class DistributedIdGenerator:
    """
    Twitter Snowflake-style 64-bit ID generator.
    Bit allocation (most significant -> least significant):
    - 1 bit:   sign (always 0 for positive integers)
    - 41 bits: timestamp (milliseconds since custom epoch)
    - 5 bits:  datacenter id
    - 5 bits:  machine id
    - 12 bits: sequence number within the same millisecond
    """

    # Bit allocation
    TIMESTAMP_BITS = 41
    DATACENTER_BITS = 5
    MACHINE_BITS = 5
    SEQUENCE_BITS = 12

    # Shifts
    MACHINE_SHIFT = SEQUENCE_BITS
    DATACENTER_SHIFT = SEQUENCE_BITS + MACHINE_BITS
    TIMESTAMP_SHIFT = SEQUENCE_BITS + MACHINE_BITS + DATACENTER_BITS

    # Maximum values
    MAX_DATACENTER_ID = (1 << DATACENTER_BITS) - 1
    MAX_MACHINE_ID = (1 << MACHINE_BITS) - 1
    MAX_SEQUENCE = (1 << SEQUENCE_BITS) - 1

    # Custom epoch: 2020-01-01T00:00:00Z in ms
    DEFAULT_EPOCH_MS = 1577836800000

    def __init__(
        self, datacenter_id: int, machine_id: int, epoch_ms: int = DEFAULT_EPOCH_MS
    ) -> None:
        if not (0 <= datacenter_id <= self.MAX_DATACENTER_ID):
            raise ValueError(f"datacenter_id must be in [0, {self.MAX_DATACENTER_ID}]")
        if not (0 <= machine_id <= self.MAX_MACHINE_ID):
            raise ValueError(f"machine_id must be in [0, {self.MAX_MACHINE_ID}]")
        if epoch_ms < 0:
            raise ValueError("epoch_ms must be non-negative")

        self._datacenter_id = datacenter_id
        self._machine_id = machine_id
        self._epoch_ms = epoch_ms

        self._last_timestamp_ms = -1
        self._sequence = 0

    @staticmethod
    def _current_time_millis() -> int:
        return int(time.time() * 1000)

    def _wait_next_millis(self, last_ms: int) -> int:
        ts = self._current_time_millis()
        while ts <= last_ms:
            time.sleep(0.0002)
            ts = self._current_time_millis()
        return ts

    def generate_id(self) -> int:
        timestamp_ms = self._current_time_millis()

        if timestamp_ms == self._last_timestamp_ms:
            self._sequence = (self._sequence + 1) & self.MAX_SEQUENCE
            if self._sequence == 0:
                timestamp_ms = self._wait_next_millis(self._last_timestamp_ms)
        else:
            self._sequence = 0

        self._last_timestamp_ms = timestamp_ms

        relative_timestamp = timestamp_ms - self._epoch_ms
        if relative_timestamp < 0:
            raise ValueError("Current time is before the configured epoch")
        if relative_timestamp >= (1 << self.TIMESTAMP_BITS):
            raise OverflowError(
                "Timestamp overflow: epoch too old for 41-bit allocation"
            )

        id_value = (
            (relative_timestamp << self.TIMESTAMP_SHIFT)
            | (self._datacenter_id << self.DATACENTER_SHIFT)
            | (self._machine_id << self.MACHINE_SHIFT)
            | self._sequence
        )
        return id_value

    @staticmethod
    def to_binary_segments(id_value: int) -> Dict[str, str]:
        if id_value < 0:
            raise ValueError("id_value must be non-negative")

        sign_bit = (id_value >> 63) & 0b1
        timestamp_part = (id_value >> DistributedIdGenerator.TIMESTAMP_SHIFT) & (
            (1 << DistributedIdGenerator.TIMESTAMP_BITS) - 1
        )
        datacenter_part = (
            id_value >> DistributedIdGenerator.DATACENTER_SHIFT
        ) & DistributedIdGenerator.MAX_DATACENTER_ID
        machine_part = (
            id_value >> DistributedIdGenerator.MACHINE_SHIFT
        ) & DistributedIdGenerator.MAX_MACHINE_ID
        sequence_part = id_value & DistributedIdGenerator.MAX_SEQUENCE

        return {
            "sign": format(sign_bit, "01b"),
            "timestamp": format(
                timestamp_part, f"0{DistributedIdGenerator.TIMESTAMP_BITS}b"
            ),
            "datacenter": format(
                datacenter_part, f"0{DistributedIdGenerator.DATACENTER_BITS}b"
            ),
            "machine": format(machine_part, f"0{DistributedIdGenerator.MACHINE_BITS}b"),
            "sequence": format(
                sequence_part, f"0{DistributedIdGenerator.SEQUENCE_BITS}b"
            ),
        }

    @staticmethod
    def to_int_segments(id_value: int) -> Dict[str, int]:
        if id_value < 0:
            raise ValueError("id_value must be non-negative")

        sign_bit = (id_value >> 63) & 0b1
        timestamp_part = (id_value >> DistributedIdGenerator.TIMESTAMP_SHIFT) & (
            (1 << DistributedIdGenerator.TIMESTAMP_BITS) - 1
        )
        datacenter_part = (
            id_value >> DistributedIdGenerator.DATACENTER_SHIFT
        ) & DistributedIdGenerator.MAX_DATACENTER_ID
        machine_part = (
            id_value >> DistributedIdGenerator.MACHINE_SHIFT
        ) & DistributedIdGenerator.MAX_MACHINE_ID
        sequence_part = id_value & DistributedIdGenerator.MAX_SEQUENCE

        return {
            "sign": sign_bit,
            "timestamp": timestamp_part,
            "datacenter": datacenter_part,
            "machine": machine_part,
            "sequence": sequence_part,
        }
