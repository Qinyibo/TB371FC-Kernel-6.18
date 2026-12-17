from pathlib import Path
import sys


directory = Path(sys.argv[1])
kconfig = directory / "Kconfig"
kconfig.write_text(kconfig.read_text().replace(
    "\t  Support the paired KTZ8866 chips and LCD bias on the Lenovo TB371FC.",
    "\t  Support the paired KTZ8866 chips on the Lenovo TB371FC tablet.\n"
    "\t  The chips sit on different I2C buses and mirror brightness.\n"
    "\t  The second chip also provides LCD bias. The driver registers one\n"
    "\t  backlight for the complete panel.",
))
source = directory / "tb371fc-ktz8866.c"
source.write_text(source.read_text().replace(
    '\t\treturn dev_err_probe(dev, PTR_ERR(secondary), "failed to get secondary backlight\\n");',
    '\t\treturn dev_err_probe(dev, PTR_ERR(secondary),\n\t\t\t\t     "failed to get secondary backlight\\n");',
))
