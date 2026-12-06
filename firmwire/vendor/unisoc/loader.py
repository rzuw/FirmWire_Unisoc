## Copyright (c) 2022, Team FirmWire
## SPDX-License-Identifier: BSD-3-Clause
import firmwire.loader
import logging
import tarfile
import zipfile
import filetype
import lz4.frame
import re
import os

from pathlib import PurePath

from .MECPFile import MECPFile, MECPFileException
from avatar2 import *

import firmwire.vendor.unisoc as unisoc
import firmwire.vendor.shannon.mpu
import firmwire.vendor.unisoc.soc

from firmwire.hw.soc import get_soc
from .hw import *
from firmwire.hw.glink import GLinkPeripheral
from firmwire.emulator.patterndb import PatternDB, PatternDBEntry
from .machine import UnisocMachine
from .pattern import PATTERNS

log = logging.getLogger(__name__)


class ARM_CORTEX_R7(ARM):
    cpu_model = "cortex-r7"
    qemu_name = "arm"
    gdb_name = "arm"
    angr_name = "arm"

    capstone_arch = CS_ARCH_ARM
    capstone_mode = CS_MODE_LITTLE_ENDIAN | CS_MODE_THUMB
    keystone_arch = KS_ARCH_ARM
    keystone_mode = KS_MODE_LITTLE_ENDIAN | KS_MODE_THUMB
    unicorn_arch = UC_ARCH_ARM
    unicorn_mode = UC_MODE_LITTLE_ENDIAN | UC_MODE_THUMB

    @staticmethod
    def init(avatar):
        pass


class UnisocLoader(firmwire.loader.Loader):
    NAME = "unisoc"
    LOADER_ARGS = {
        "nv_data": {"type": PurePath, "help": "A path to a NV_DATA.bin file"},
    }

    @property
    def ARCH(self):
        return ARM_CORTEX_R7

    @staticmethod
    def is_relevant(path):
        with open(path, "rb") as file:
            data = file.read(8)
        
        return data == b"MECPV1.0"
        

    def try_load(self):
        # Make sure the path is a valid Unisoc file
        if not self.toc_load_modem_file(self.path):
            return False

        # We need the SoC version to handle quirks and memory layout changes
        if not self.guess_soc_version():
            return False

        # We now have an extracted TOC file and selected SoC definition

        # Resolve symbol patterns
        self.unsafe_regions = []

        # Set during patterndb finding
        self.task_layout = None

        if not self.build_memory_map():
            return False

        self._machine_class = UnisocMachine

        return True

    def build_memory_map(self):

        sipc = self.modem_file.get_section("sipc-mem")
        cpm = self.modem_file.get_section("cp-modem")
        
        self.add_memory_range( 
            sipc.load_address,
            sipc.size,
            name=sipc.name,
            permissions="rw-"
        )

        self.add_memory_range(
            cpm.load_address,
            cpm.size,
            name=cpm.name,
            permissions="rwx"
        )

        return True

       
    def create_timer(self, start, size, name, irq_num, freq=1000000):
        self.add_memory_range
        props = [
            {"type": "uint32", "name": "irq_num", "value": irq_num},
            {"type": "uint32", "name": "freq", "value": freq},
        ]
        mr = self.add_memory_range(
            start,
            size,
            name=name,
            qemu_name="shannon_timer",
            qemu_properties=props,
            permissions="rw-",
        )
        return mr

    def toc_load_modem_file(self, path):
        modem_fp = self.open_modem_bin(path)

        if modem_fp is None:
            return False

        # load and parse the firmware image, recovering memory sections
        try:
            self.modem_file = MECPFile(modem_fp)
        
        except IOError as e:
            log.error("Failed to read the modem file: %s", e)
            return False
        except MECPFileException as e:
            log.error("Failed to parse the modem file: %s", e)
            return False

        finally:
            modem_fp.close()

        log.info("Parsed %d MECP entries", len(self.modem_file.entries))

        return True

    def open_modem_bin(self, path):
        if path.endswith(".img"):
            return open(path, "rb")


    def guess_soc_version(self):
        soc_guess = "UnisocTest"

        self.modem_soc = get_soc(self.NAME, soc_guess)

        if self.modem_soc is None:
            log.error("SoC does not exist")
            return False

        self.modem_soc = self.modem_soc(self.modem_file)

        log.info("SoC initialization successful: %s", self.modem_soc.name)

        return True


firmwire.loader.register_loader(UnisocLoader)
