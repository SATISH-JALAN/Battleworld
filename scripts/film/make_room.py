"""How much memory is left, so that filming and saving clips do not push each other out."""
import ctypes


def room():
    """Gigabytes that programs can still ask for."""
    b = ctypes.create_string_buffer(64); b[0:4] = (64).to_bytes(4, "little")
    ctypes.windll.kernel32.GlobalMemoryStatusEx(b)
    return int.from_bytes(b[32:40], "little") / 2**30
