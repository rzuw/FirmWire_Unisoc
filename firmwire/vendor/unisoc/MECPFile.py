import struct

class MECPFileException(Exception):
    pass

class MECPFile:
    def __init__(self, fp):
        self.entries = []
        self.entry_map = {}

        self._parse(fp)

    def get_section(self, name):
            return self.entry_map[name]
    
    def has_section(self, name):
        return name in self.entry_map

    def _parse_entries(self, fp, offset, count):
        fp.seek(offset)

        for i in range(count):
            entry = MECPEntry(fp)
            self.entries.append(entry)
            self.entry_map[entry.name] = entry
            
    
    def _parse(self, fp):
        self.magic = fp.read(8)

        if self.magic != b"MECPV1.0":
            raise MECPFileException("Invalid MECP file magic")

        self._parse_entries(fp, 0x10, 2)
        self._parse_entries(fp, 0x1a0, 7)



class MECPEntry:
    def __init__(self, fp):
        read_bytes = 0x30
        self.header = fp.read(read_bytes)

        if len(self.header) != read_bytes:
            raise MECPFileException(
                "Invalid header size (header has %d bytes, needed %d)"
                % (len(self.header), read_bytes)
            )

        self.name = self.header[0:16].rstrip(b"\x00").decode("ascii")
        self.unknown = struct.unpack("<Q", self.header[16:24])[0]
        self.load_address = struct.unpack("<Q", self.header[24:32])[0]
        self.size = struct.unpack("<Q", self.header[32:40])[0]
        self.type = struct.unpack("<Q", self.header[40:48])[0]



if __name__ == "__main__":
    with open("l_modem.img", "rb") as fp:
        modem = MECPFile(fp)

        for entry in modem.entries:
            print(entry.name)
            print(hex(entry.load_address))
            print(hex(entry.size))
            print()

    



