"""
network.py
SOC Lateral Movement & Attack Scope Analyzer - Network model

The network is an undirected weighted graph stored as a plain dictionary:
    graph[device] = {neighbour: cost, ...}

Each device also has a type (workstation, server, domain controller ...)
so the program can show which devices are "important" targets.

Only basic Python is used (no external libraries).
"""

# Device types used for labels and colours
DEVICE_TYPES = {
    "PC": "Workstation",
    "DC": "Domain Controller",
    "FS": "File Server",
    "DB": "Database Server",
    "WEB": "Web Server",
    "MAIL": "Mail Server",
}

# Devices whose compromise is considered critical
CRITICAL_PREFIXES = ("DC", "DB", "FS")


class NetworkError(Exception):
    """Raised when the network data or user input is not valid."""
    pass


class Network:
    """A small virtual company network (undirected, weighted graph)."""

    def __init__(self, name="Network"):
        self.name = name
        self.graph = {}          # device -> {neighbour: cost}
        self.positions = {}      # device -> (x, y) used only by the GUI

    # ------------------------------------------------------------------ #
    # Building the network
    # ------------------------------------------------------------------ #
    def add_device(self, device, pos=None):
        device = normalize_name(device)
        if device == "":
            raise NetworkError("Device name cannot be empty.")
        if device not in self.graph:
            self.graph[device] = {}
        if pos is not None:
            self.positions[device] = pos
        return device

    def add_connection(self, a, b, cost):
        a = self.add_device(a)
        b = self.add_device(b)
        if a == b:
            raise NetworkError("A device cannot be connected to itself: " + a)
        try:
            cost = float(cost)
        except (TypeError, ValueError):
            raise NetworkError("Cost must be a number, got: " + str(cost))
        if cost <= 0:
            raise NetworkError("Cost must be greater than 0 (" + a + " - " + b + ").")
        if cost == int(cost):
            cost = int(cost)
        # undirected: store both directions
        self.graph[a][b] = cost
        self.graph[b][a] = cost

    # ------------------------------------------------------------------ #
    # Queries
    # ------------------------------------------------------------------ #
    def devices(self):
        return sorted(self.graph.keys())

    def neighbours(self, device):
        # sorted so results are always the same (deterministic)
        return sorted(self.graph[device].items())

    def has_device(self, device):
        return normalize_name(device) in self.graph

    def cost(self, a, b):
        return self.graph[a][b]

    def edges(self):
        """Return every connection once: [(a, b, cost), ...]"""
        result = []
        for a in sorted(self.graph):
            for b, c in sorted(self.graph[a].items()):
                if a < b:
                    result.append((a, b, c))
        return result

    def path_cost(self, path):
        total = 0
        for i in range(len(path) - 1):
            total += self.graph[path[i]][path[i + 1]]
        return total

    def validate_device(self, text, role="device"):
        """Check user input and return the clean device name.
        Raises NetworkError with a friendly message if it is wrong."""
        if text is None or str(text).strip() == "":
            raise NetworkError("Please enter a " + role + " name.")
        name = normalize_name(text)
        if name not in self.graph:
            raise NetworkError("Unknown " + role + ": '" + str(text).strip() +
                               "'. Available: " + ", ".join(self.devices()))
        return name

    def __len__(self):
        return len(self.graph)


# ---------------------------------------------------------------------- #
# Helpers
# ---------------------------------------------------------------------- #
def normalize_name(text):
    """'pc 01', ' Pc-01 ' and 'pc_01' all become 'PC-01'."""
    if text is None:
        return ""
    name = str(text).strip().upper().replace("_", "-").replace(" ", "-")
    while "--" in name:
        name = name.replace("--", "-")
    # allow 'PC01' -> 'PC-01'
    if "-" not in name:
        i = 0
        while i < len(name) and name[i].isalpha():
            i += 1
        if 0 < i < len(name) and name[i:].isdigit():
            name = name[:i] + "-" + name[i:]
    return name


def device_type(device):
    prefix = device.split("-")[0]
    return DEVICE_TYPES.get(prefix, "Device")


def is_critical(device):
    return device.split("-")[0] in CRITICAL_PREFIXES


# ---------------------------------------------------------------------- #
# The default network (matches the examples in the Phase 1 proposal)
# ---------------------------------------------------------------------- #
def build_default_network():
    """
    Phase 1 examples that this network reproduces:
      * PC-01 -> PC-02 is a direct connection.
      * PC-01 -> DC-01 has two routes:
            PC-01 -> PC-02 -> DC-01            (2 hops, cost 9)
            PC-01 -> PC-03 -> PC-04 -> DC-01   (3 hops, cost 6)
      * PC-05 is in a separate segment and cannot be reached from PC-01.
    """
    net = Network("Default company network")

    positions = {
        "PC-01": (80, 230),  "PC-02": (250, 90),  "PC-03": (250, 330),
        "PC-04": (420, 330), "DC-01": (560, 200), "FS-01": (420, 60),
        "WEB-01": (580, 410), "DB-01": (740, 300), "MAIL-01": (740, 110),
        "PC-05": (120, 470), "PC-06": (290, 490),
    }
    for d, p in positions.items():
        net.add_device(d, p)

    net.add_connection("PC-01", "PC-02", 3)
    net.add_connection("PC-02", "DC-01", 6)
    net.add_connection("PC-01", "PC-03", 2)
    net.add_connection("PC-03", "PC-04", 2)
    net.add_connection("PC-04", "DC-01", 2)
    net.add_connection("PC-02", "FS-01", 4)
    net.add_connection("FS-01", "MAIL-01", 7)
    net.add_connection("DC-01", "MAIL-01", 3)
    net.add_connection("PC-04", "WEB-01", 5)
    net.add_connection("WEB-01", "DB-01", 4)
    net.add_connection("DC-01", "DB-01", 5)
    # isolated segment (no link to the rest of the network)
    net.add_connection("PC-05", "PC-06", 2)
    return net


# ---------------------------------------------------------------------- #
# Loading a network from a text file
# ---------------------------------------------------------------------- #
def load_network(filename):
    """
    File format (one connection per line):
        DEVICE_A  DEVICE_B  COST
    A line with one name adds a device with no connections.
    Lines starting with # are comments.
    Optional position line:  @POS DEVICE X Y
    """
    net = Network(filename)
    try:
        f = open(filename, "r", encoding="utf-8")
    except OSError:
        raise NetworkError("Cannot open file: " + str(filename))

    with f:
        line_no = 0
        for line in f:
            line_no += 1
            line = line.split("#")[0].strip()
            if line == "":
                continue
            parts = line.replace(",", " ").split()
            try:
                if parts[0].upper() == "@POS":
                    if len(parts) != 4:
                        raise NetworkError("use @POS DEVICE X Y")
                    net.add_device(parts[1], (float(parts[2]), float(parts[3])))
                elif len(parts) == 1:
                    net.add_device(parts[0])
                elif len(parts) == 3:
                    net.add_connection(parts[0], parts[1], parts[2])
                else:
                    raise NetworkError("expected: DEVICE_A DEVICE_B COST")
            except (NetworkError, ValueError) as e:
                raise NetworkError("Line " + str(line_no) + ": " + str(e))

    if len(net) == 0:
        raise NetworkError("The file does not contain any devices.")
    return net


def build_large_network(size=200, seed=7):
    """A bigger random network used for the 'difficult' runtime test.
    Uses a simple linear-congruential generator so the result is always
    the same without importing anything."""
    net = Network("Large network (" + str(size) + " devices)")
    state = seed

    def rnd(n):
        nonlocal state
        state = (state * 1103515245 + 12345) % 2147483648
        return state % n

    names = ["PC-" + str(i).zfill(3) for i in range(1, size)] + ["DC-01"]
    for n in names:
        net.add_device(n)
    # a chain guarantees everything is connected
    for i in range(len(names) - 1):
        net.add_connection(names[i], names[i + 1], 1 + rnd(9))
    # extra random links create many alternative routes
    for _ in range(size * 2):
        a = names[rnd(len(names))]
        b = names[rnd(len(names))]
        if a != b and b not in net.graph[a]:
            net.add_connection(a, b, 1 + rnd(20))
    return net
