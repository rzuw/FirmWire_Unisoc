## Copyright (c) 2022, Team FirmWire
## SPDX-License-Identifier: BSD-3-Clause
from firmwire.hw.soc import FirmWireSOC, register_soc

class Unisoc(FirmWireSOC):
    name = "UnisocTest"

    peripherals = []

    def __init__(self, modem_file):
        self.modem_file = modem_file



register_soc("unisoc", Unisoc)


