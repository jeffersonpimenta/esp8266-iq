"""Read the frame log of the monitor. No addresses or network names are read."""
def frames(m):
    """list of (end_us, airtime_us, rssi, type, source), start of the last capture in us, now in us, total number of frames"""
    k, tot, cap, now = map(int, m.cmd("o").split()[1:]); L = [tuple(map(int, m.s.readline().split())) for _ in range(k)]; return L, cap, now, tot
