"""Remove the second card loader from the old handoff without weakening its gate."""
from pathlib import Path

init = Path('rd/init')
text = init.read_text()
anchor = "log 'TB371FC_RC5_AUDIO_FLASH_MODULES_DONE'\n"
assert text.count(anchor) == 1
load = '"$bb" insmod /lib/modules/adsp/snd-soc-qcom-sdw.ko || abort_transfer "SoundWire helper failed"\n'
init.write_text(text.replace(anchor, anchor + load))

media = Path('stage/vendor/etc/tb371fc-boot-media')
script = media / 'start.sh'
text = script.read_text()
a, b = text.index('audio(){\n'), text.index('camera(){\n')
assert a < b
text = text[:a] + text[b:]
assert text.count('(audio)\na=$?\n') == 1
text = text.replace('(audio)\na=$?\n', 'test -c /dev/snd/pcmC0D0p && test -c /dev/snd/pcmC0D2c\na=$?\n')
script.write_text(text)
ledger = media / 'SHA256SUMS'
rows = ledger.read_text().splitlines()
keep = [row for row in rows if row.split()[1] not in {'qs-card.ko', 'qs-tfa.ko'}]
assert len(rows) == len(keep) + 2
ledger.write_text('\n'.join(keep) + '\n')
