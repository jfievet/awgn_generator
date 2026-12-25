
import serial
import time
import csv
import signal
from datetime import datetime
from pathlib import Path

# ---------------------------------------------------------
# UART Configuration
# ---------------------------------------------------------

COM_PORT = "COM7"
BAUDRATE = 500000
TIMEOUT = 2

FRAME_START = 0xAA
FRAME_SIZE = 6

CMD_WRITE = 0
CMD_READ = 1

# ---------------------------------------------------------
# Memory Map
# ---------------------------------------------------------

SLOT_SIZE = 0x80
REG_STEP = 4
REG_PER_SLOT = 32

SYSTEM_SLOT = 0
AWGN_SLOT = 1
AWGN_BASE = AWGN_SLOT * SLOT_SIZE

MAX_AXI_ADDR = 0x1FC


# ---------------------------------------------------------
# Frame Utilities
# ---------------------------------------------------------

def frame_to_hex(frame: bytes) -> str:
    return " ".join(f"{b:02X}" for b in frame)


def build_frame(addr: int, data: int, is_read: bool) -> bytes:
    """
    Compact UART frame (6 bytes):

    Byte 0 : 0xAA
    Byte 1 : R/W + ADDR[6:0]
    Byte 2 : DATA[7:0]
    Byte 3 : DATA[15:8]
    Byte 4 : DATA[23:16]
    Byte 5 : DATA[31:24]

    AXI byte address = frame address * 4.
    """

    if addr < 0 or addr > MAX_AXI_ADDR:
        raise ValueError(
            f"Address 0x{addr:X} outside compact address range"
        )

    if addr % 4 != 0:
        raise ValueError(
            f"Address 0x{addr:X} is not 32-bit aligned"
        )

    if data < 0 or data > 0xFFFFFFFF:
        raise ValueError("Data must be a 32-bit unsigned value")

    frame_addr = addr >> 2

    command = (
        (CMD_READ if is_read else CMD_WRITE) << 7
    ) | frame_addr

    return bytes([
        FRAME_START,
        command,
        (data >> 0) & 0xFF,
        (data >> 8) & 0xFF,
        (data >> 16) & 0xFF,
        (data >> 24) & 0xFF,
    ])


def build_wr_frame(addr: int, data: int) -> bytes:
    return build_frame(addr, data, False)


def build_rd_frame(addr: int) -> bytes:
    return build_frame(addr, 0, True)


def decode_frame(frame: bytes):
    """
    Returns:
        (is_read, axi_address, data)
    """

    if len(frame) != FRAME_SIZE:
        raise ValueError("Invalid frame size")

    if frame[0] != FRAME_START:
        raise ValueError("Invalid START byte")

    is_read = bool(frame[1] & 0x80)

    frame_addr = frame[1] & 0x7F
    axi_addr = frame_addr << 2

    data = int.from_bytes(frame[2:6], "little")

    return is_read, axi_addr, data


# ---------------------------------------------------------
# UART Communication
# ---------------------------------------------------------

def uart_receive_frame(expected_addr, expected_read):
    """
    Receive and validate one 6-byte response.

    Checks:
      - Frame length
      - START byte
      - R/W bit
      - Address

    Returns:
        32-bit data or None on error.
    """

    frame = ser.read(FRAME_SIZE)

    if len(frame) != FRAME_SIZE:
        print(
            f"RX ERROR: Timeout "
            f"({len(frame)}/{FRAME_SIZE} bytes)"
        )
        if frame:
            print("Partial RX:", frame_to_hex(frame))
        return None

    try:
        is_read, addr, data = decode_frame(frame)

    except ValueError as e:
        print(f"RX ERROR: {e}")
        print("RX:", frame_to_hex(frame))
        return None

    if is_read != expected_read:
        print("RX ERROR: R/W mismatch")
        print("RX:", frame_to_hex(frame))
        return None

    if addr != expected_addr:
        print("RX ERROR: Address mismatch")
        print(f"Expected: 0x{expected_addr:08X}")
        print(f"Received: 0x{addr:08X}")
        print("RX:", frame_to_hex(frame))
        return None

    return data


def read_register(addr, debug=False):
    """
    Read a 32-bit AXI register.

    Returns:
        Register value or None on error.
    """

    tx_frame = build_rd_frame(addr)

    if debug:
        print("RD TX:", frame_to_hex(tx_frame))

    ser.reset_input_buffer()
    ser.write(tx_frame)
    ser.flush()

    value = uart_receive_frame(
        expected_addr=addr,
        expected_read=True
    )

    if debug:
        if value is not None:
            print(f"RD VALUE: 0x{value:08X}")

    return value


def write_register(addr, data, debug=False):
    """
    Write a 32-bit AXI register.

    Wait for a valid write response.

    Returns:
        True on valid response.
        False on error.
    """

    tx_frame = build_wr_frame(addr, data)

    if debug:
        print("WR TX:", frame_to_hex(tx_frame))

    ser.reset_input_buffer()
    ser.write(tx_frame)
    ser.flush()

    ack_data = uart_receive_frame(
        expected_addr=addr,
        expected_read=False
    )

    if ack_data is None:
        print(f"WRITE ERROR at 0x{addr:08X}")
        return False

    if debug:
        print(f"WR RESPONSE DATA: 0x{ack_data:08X}")
        print("WRITE RESPONSE OK")

    return True


# AWGN register access (slot 1)
def awgn_read(offset):
    value = read_register(AWGN_BASE + offset)
    if value is None:
        raise RuntimeError(f"Read failed at offset 0x{offset:02X}")
    return value


def awgn_write(offset, value):
    if not write_register(AWGN_BASE + offset, value):
        raise RuntimeError(f"Write failed at offset 0x{offset:02X}")


def read_count(offset):
    low = awgn_read(offset)
    high = awgn_read(offset + 4)
    return (high << 32) | low


def acquire_N():
    n = int(1e9)
    status = awgn_read(0x04)
    if status & 0x09:
        raise RuntimeError(f"AWGN busy or clearing: 0x{status:08X}")
    awgn_write(0x08, n)
    if awgn_read(0x08) != n:
        raise RuntimeError("N_SAMPLES readback mismatch")
    awgn_write(0x00, 1)  # START: restart PRNG and clear histogram
    deadline = time.monotonic() + 30
    while True:
        status = awgn_read(0x04)
        if status & 0x14:
            raise RuntimeError(f"AWGN error/overflow: 0x{status:08X}")
        if (status & 0x0B) == 0x02:
            break
        if time.monotonic() >= deadline:
            raise RuntimeError(f"Acquisition timeout: 0x{status:08X}")
        time.sleep(0.01)
    total = read_count(0x0C)
    print(f"\nAcquisition complete: {total} samples")
    bins = []
    for i in range(1024):
        awgn_write(0x14, i)
        count = read_count(0x18)
        bins.append(count)
        print(f"Bin {i:4d}: {count}")
    stats = [("TOTAL", total), ("UNDERFLOW (< -8)", read_count(0x20)),
             ("OVERFLOW (>= +8)", read_count(0x28))]
    for i in range(5):
        stats.append((f"x > +{i+3}", read_count(0x30 + 8*i)))
    for i in range(5):
        stats.append((f"x < -{i+3}", read_count(0x58 + 8*i)))
    print("\nStatistics:")
    for name, count in stats:
        print(f"{name:22s}: {count:10d}")
    accounted = sum(bins) + stats[1][1] + stats[2][1]
    final_status = awgn_read(0x04)
    passed = total == n and accounted == total and (final_status & 0x1F) == 2
    print(f"Sum of bins: {sum(bins)}; accounted: {accounted}")
    print("PASS" if passed else "FAIL")
    with open("awgn_histogram.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["bin", "lower_edge", "upper_edge", "count"])
        for i, count in enumerate(bins):
            writer.writerow([i, -8+i/64, -8+(i+1)/64, count])
    with open("awgn_statistics.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["statistic", "count"])
        writer.writerows(stats)
    print("CSV files saved (overwritten on each acquisition).")
    
def diagnostic_statistics():
    # Low-word reads latch the corresponding high word, even while acquiring.
    stats = [("TOTAL", read_count(0x0C)),
             ("UNDERFLOW (< -8)", read_count(0x20)),
             ("OVERFLOW (>= +8)", read_count(0x28))]
    stats.extend((f"x > +{i+3}", read_count(0x30 + 8*i)) for i in range(5))
    stats.extend((f"x < -{i+3}", read_count(0x58 + 8*i)) for i in range(5))
    return stats


def print_diagnostic_statistics(stats):
    for name, count in stats:
        print(f"{name:22s}: {count:20,d}")


def save_diagnostic_csv(bins, stats):
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    suffix = 0
    while True:
        tag = stamp if suffix == 0 else f"{stamp}_{suffix}"
        histogram = Path(f"awgn_histogram_{tag}.csv")
        statistics = Path(f"awgn_statistics_{tag}.csv")
        if not histogram.exists() and not statistics.exists():
            break
        suffix += 1
    # Exclusive creation protects existing results, including same-second runs.
    with histogram.open("x", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["bin", "lower_edge", "upper_edge", "count"])
        for i, count in enumerate(bins):
            writer.writerow([i, -8+i/64, -8+(i+1)/64, count])
    with statistics.open("x", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["statistic", "count"])
        writer.writerows(stats)
    print(f"CSV files saved: {histogram}, {statistics}")
    return histogram, statistics


def acquire_diagnostic(n=None):
    """Finite diagnostic, live counters, and one final histogram readback."""
    if n is None:
        while True:
            try:
                text = input("Number of samples (1..18446744073709551615): ").strip()
                if not text.isascii() or not text.isdecimal():
                    raise ValueError
                n = int(text)
                if not 1 <= n <= 0xFFFFFFFFFFFFFFFF:
                    raise ValueError
                break
            except ValueError:
                print("Enter a decimal integer between 1 and 18446744073709551615.")
            except (KeyboardInterrupt, EOFError):
                print("\nDiagnostic cancelled.")
                return
    if not isinstance(n, int) or not 1 <= n <= 0xFFFFFFFFFFFFFFFF:
        raise ValueError("Invalid diagnostic sample count")

    interrupted = False

    def request_stop(signum, frame):
        nonlocal interrupted
        if interrupted:
            raise KeyboardInterrupt
        interrupted = True
        print("\nStop requested: waiting for the current command to finish.")
        print("Ctrl+C again returns immediately without guaranteed CSV saving.")

    previous_handler = signal.signal(signal.SIGINT, request_stop)
    started = time.monotonic()
    next_report = 250_000_000
    scheduled = 0
    try:
        status = awgn_read(0x04)
        if status & 0x09:
            raise RuntimeError(f"AWGN busy or clearing: 0x{status:08X}")
        print(f"\nDiagnostic target: {n:,} samples; PRNG state preserved.")
        print("Live statistics are read sequentially while acquisition continues.")
        awgn_write(0x00, 4)  # CLEAR results only, never reset the PRNG.
        deadline = time.monotonic() + 30
        while True:
            status = awgn_read(0x04)
            if status & 0x14:
                raise RuntimeError(f"AWGN error/overflow: 0x{status:08X}")
            if not status & 0x09:
                break
            if time.monotonic() >= deadline:
                raise RuntimeError("Histogram clear timeout")
            time.sleep(0.1)

        while scheduled < n and not interrupted:
            chunk = min(n - scheduled, 0xFFFFFFFF)
            awgn_write(0x08, chunk)
            if awgn_read(0x08) != chunk:
                raise RuntimeError("N_SAMPLES readback mismatch")
            if interrupted:
                break
            awgn_write(0x00, 2)  # CONTINUE: retain PRNG state and all counters.
            scheduled += chunk
            last_total = read_count(0x0C)
            last_progress = time.monotonic()
            while True:
                status = awgn_read(0x04)
                if status & 0x14:
                    raise RuntimeError(f"AWGN error/overflow: 0x{status:08X}")
                total = read_count(0x0C)
                if total < last_total or total > scheduled:
                    raise RuntimeError(f"Unexpected TOTAL counter: {total}")
                now = time.monotonic()
                if total != last_total:
                    last_total, last_progress = total, now
                if total >= next_report:
                    stats = diagnostic_statistics()
                    observed = stats[0][1]
                    print(f"\nProgress: {observed:,}/{n:,} "
                          f"({100*observed/n:.2f}%), elapsed {now-started:.1f} s")
                    print_diagnostic_statistics(stats)
                    next_report = (observed // 250_000_000 + 1) * 250_000_000
                if (status & 0x0B) == 0x02:
                    # STATUS precedes TOTAL; a completed command must match exactly.
                    if total != scheduled:
                        raise RuntimeError(f"TOTAL mismatch: {total} != {scheduled}")
                    break
                if now - last_progress >= 30:
                    raise RuntimeError("Acquisition made no progress for 30 seconds")
                time.sleep(0.1)

        print("\nReading final histogram and statistics (no bin output)...")
        bins = []
        for i in range(1024):
            awgn_write(0x14, i)
            bins.append(read_count(0x18))
        stats = diagnostic_statistics()
        final_status = awgn_read(0x04)
        total = stats[0][1]
        accounted = sum(bins) + stats[1][1] + stats[2][1]
        # CLEAR without an acquisition leaves DONE low, which is valid on early stop.
        expected_status = 2 if scheduled else 0
        passed = (total == scheduled and accounted == total and
                  (final_status & 0x1F) == expected_status)
        if not interrupted:
            passed = passed and total == n
        print(f"\nDiagnostic {'interrupted' if interrupted else 'complete'}: "
              f"{total:,}/{n:,} samples, elapsed {time.monotonic()-started:.1f} s")
        print_diagnostic_statistics(stats)
        print(f"Sum of bins: {sum(bins):,}; accounted: {accounted:,}")
        print(("Consistency: " if interrupted else "Result: ") +
              ("PASS" if passed else "FAIL"))
        paths = save_diagnostic_csv(bins, stats)
        return {"total": total, "target": n, "passed": passed,
                "interrupted": interrupted, "csv": paths}
    except KeyboardInterrupt:
        print("\nDiagnostic abandoned; CSV saving is not guaranteed.")
        print("Any command already running continues on the FPGA; PRNG not reset.")
    finally:
        signal.signal(signal.SIGINT, previous_handler)


def test3():

    print("\nTest 3: AWGN register write/read")
    print("----------------------------------")

    status = read_register(0x84, debug=True)

    if status is None:
        print("STATUS read failed")
        return

    if status & 0x01:
        print("AWGN generator is BUSY")
        return

    tests = [
        ("N_SAMPLES", 0x88, 0x12345678),
        ("N_SAMPLES", 0x88, 0x00002710),
        ("BIN_INDEX", 0x94, 0x00000000),
        ("BIN_INDEX", 0x94, 0x00000155),
        ("BIN_INDEX", 0x94, 0x000003FF),
    ]

    errors = 0

    for name, addr, expected in tests:

        print(f"\n{name} @ 0x{addr:03X}")
        print(f"Expected: 0x{expected:08X}")

        if not write_register(addr, expected, debug=True):
            print("WRITE FAIL")
            errors += 1
            continue

        value = read_register(addr, debug=True)

        if value is None:
            print("READ FAIL")
            errors += 1
            continue

        print(f"Received: 0x{value:08X}")

        if value == expected:
            print("PASS")
        else:
            print("FAIL")
            errors += 1

    print("\n----------------------------------")
    print(f"Tests  : {len(tests)}")
    print(f"Passed : {len(tests) - errors}")
    print(f"Failed : {errors}")
    print("RESULT : PASS" if errors == 0 else "RESULT : FAIL")

def main():
    global ser
    ser = serial.Serial(COM_PORT, baudrate=BAUDRATE, timeout=TIMEOUT)
    try:
        while True:
            print("\n1. Read System registers (slot 0)")
            print("2. Acquire N AWGN samples and read histogram/statistics")
            print("3. Test AWGN registers (write/read)")
            print("4. AWGN diagnostic (sample target, live statistics, dated CSV)")
            print("0. Exit")
            choice = input("Enter your choice: ").strip()
            try:
                if choice == "1":
                    for addr in range(0, 0x20, 4):
                        value = read_register(addr, debug=True)
                        print(f"0x{addr:08X}: " + (f"0x{value:08X}" if value is not None else "READ ERROR"))
                elif choice == "2":
                    acquire_N()
                elif choice == "3":
                    test3()
                elif choice == "4":
                    acquire_diagnostic()
                elif choice == "0":
                    break
                else:
                    print("Invalid choice.")
            except (RuntimeError, OSError, serial.SerialException) as exc:
                print(f"ERROR: {exc}")
    finally:
        ser.close()


if __name__ == "__main__":
    main()
