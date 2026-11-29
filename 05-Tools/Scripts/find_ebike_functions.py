# Ghidra Script: Find eBike Firmware Functions
# @category eBike RE
# @menupath Tools.eBike.Find Functions
# @toolbar

from ghidra.app.script import GhidraScript

class FindEbikeFunctions(GhidraScript):
    """Locate common eBike firmware functions via string references and patterns."""

    PATTERNS = {
        "speed_limiter": ["speed", "limit", "maxspeed", "speed_limit", "vmax", "v_max",
                          "25kmh", "25 km/h", "speed cut", "speedcut"],
        "throttle": ["throttle", "accelerator", "twist", "thumb", "adc_throttle",
                     "throttle_map", "throttle_curve", "throttle_ramp"],
        "pas": ["pas", "pedal", "assist", "cadence", "torque_sensor",
                "pas_level", "assist_level", "pedal_assist"],
        "bms": ["bms", "battery", "uart_bms", "can_bms", "cell_volt",
                "soc", "soh", "balanc", "protect", "overcurr", "overtemp"],
        "motor_control": ["foc", "pwm", "commutat", "hall", "bemf", "observer",
                          "park", "clarke", "svpwm", "space_vector", "current_loop",
                          "speed_loop", "position", "encoder", "interpolat"],
        "config": ["checksum", "crc", "verify", "integrity", "config", "calibrat",
                   "eeprom", "flash_write", "flash_read", "save_param"],
        "debug_unlock": ["unlock", "debug", "bootloader", "factory", "test_mode",
                         "service", "password", "secret", "backdoor", "jtag", "swd"],
    }

    def run(self):
        print("[+] Scanning for eBike firmware functions...")
        strings = []
        listing = currentProgram.getListing()
        data = listing.getDefinedData(True)
        while data.hasNext():
            d = data.next()
            if d.getDataType().getName().lower() in ["string", "stringutf8", "string16"]:
                val = d.getValue()
                if val and len(str(val)) > 3:
                    strings.append((d.getAddress(), str(val).lower()))
        print(f"[+] Found {len(strings)} strings")

        functions = list(currentProgram.getFunctionManager().getFunctions(True))
        print(f"[+] Found {len(functions)} functions")

        results = {cat: [] for cat in self.PATTERNS}

        # Match via strings referenced inside function bodies
        for func in functions:
            body = func.getBody()
            for addr, sval in strings:
                if body.contains(addr):
                    for cat, pats in self.PATTERNS.items():
                        for pat in pats:
                            if pat in sval:
                                results[cat].append((str(func.getEntryPoint()),
                                                     func.getName(), sval, pat))
                                break

        # Also match function names directly
        for func in functions:
            fname = func.getName().lower()
            for cat, pats in self.PATTERNS.items():
                for pat in pats:
                    if pat in fname:
                        results[cat].append((str(func.getEntryPoint()),
                                             func.getName(), f"(name match: {pat})", pat))
                        break

        for cat, matches in results.items():
            if matches:
                print(f"\n=== {cat.upper()} ({len(matches)} matches) ===")
                for addr, name, sval, _ in matches[:20]:
                    print(f"  {addr}  {name:30s}  <-  {sval[:60]}")

        # Bookmarks for navigation
        for cat, matches in results.items():
            for addr, name, sval, pat in matches:
                a = currentProgram.getAddressFactory().getAddress(addr)
                self.createBookmark(a, "eBike RE", f"{cat}: {name} <- {pat}")

        print("\n[+] Bookmarks created. Check Window -> Bookmarks")


if __name__ == "__main__":
    FindEbikeFunctions().run()
