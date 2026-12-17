from pathlib import Path
import sys


root = Path(sys.argv[1])
source = root / "nt36xxx.c"
header = root / "nt36xxx.h"
firmware = root / "nt36xxx_fw_update.c"
c = source.read_text()
h = header.read_text()
f = firmware.read_text()


def edit(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"expected once: {old!r}")
    return text.replace(old, new)


c = edit(c, "static uint8_t bTouchIsAwake = 0;",
         "static uint8_t bTouchIsAwake;\nstatic DEFINE_MUTEX(nvt_device_lock);")
c = edit(c, "\t\tts->fw_name = DEFAULT_BOOT_UPDATE_FIRMWARE_NAME;",
         '\t\treturn dev_err_probe(&ts->client->dev, -EINVAL, "no panel firmware selected\\n");')
c = edit(c, "static int32_t disable_pen_input_device(bool disable) {\n\tuint8_t buf[8] = {0};\n\tint32_t ret = 0;",
         "static int32_t disable_pen_input_device(bool disable)\n{\n\tuint8_t buf[8] = {0};\n\tint32_t ret = 0;\n\n"
         "\tif (!ts || !ts->pen_support)\n\t\treturn 0;")
start = c.index("static void nvt_suspend_work(")
end = c.index("/*******************************************************", start)
c = c[:start] + c[end:]
c = edit(c, '\tNVT_LOG("probe start\\n");\n\n\tts = kzalloc',
         "\tmutex_lock(&nvt_device_lock);\n"
         "\tif (ts) {\n\t\tret = -EBUSY;\n\t\tgoto err_unlock;\n\t}\n\n"
         '\tNVT_LOG("probe start\\n");\n\n\tts = kzalloc')
c = edit(c, '\t\tNVT_ERR("failed to allocated memory for nvt ts data\\n");\n\t\treturn -ENOMEM;',
         "\t\tret = -ENOMEM;\n\t\tgoto err_unlock;")
c = edit(c, "\tinput_mt_init_slots(ts->input_dev, ts->max_touch_num, 0);",
         "\tret = input_mt_init_slots(ts->input_dev, ts->max_touch_num, 0);\n"
         "\tif (ret)\n\t\tgoto err_input_register_device_failed;")
c = edit(c, "#if MT_PROTOCOL_B\n\tret = input_mt_init_slots",
         """	ret = nvt_update_firmware(ts->fw_name);
	if (ret || !ts->abs_x_max || !ts->abs_y_max) {
		ret = ret ?: -EINVAL;
		dev_err_probe(&client->dev, ret, "failed to initialize touch firmware and axes\\n");
		goto err_input_register_device_failed;
	}

#if MT_PROTOCOL_B
	ret = input_mt_init_slots""")

start = c.index("\t//---set int-pin & request irq---")
end = c.index("err_int_request_failed:", start)
c = c[:start] + """	ts->ic_state = NVT_IC_INIT;
	ts->gesture_command_delayed = -1;
	ts->pen_input_dev_enable = ts->pen_support;
	init_completion(&ts->dev_pm_suspend_completion);

	client->irq = gpiod_to_irq(ts->irq_gpio);
	if (client->irq <= 0) {
		ret = client->irq ?: -EINVAL;
		goto err_int_request_failed;
	}

	ret = request_threaded_irq(client->irq, NULL, nvt_ts_work_func,
				   ts->int_trigger_type | IRQF_ONESHOT | IRQF_NO_AUTOEN,
				   NVT_SPI_NAME, ts);
	if (ret)
		goto err_int_request_failed;

	bTouchIsAwake = 1;
	disable_pen_input_device(false);
	nvt_irq_enable(true);
	mutex_unlock(&nvt_device_lock);
	return 0;

""" + c[end:]
c = edit(c, "\treturn ret;\n}\n\n/*******************************************************\nDescription:\n\tNovatek touchscreen driver release function.",
         "err_unlock:\n\tmutex_unlock(&nvt_device_lock);\n\treturn ret;\n}\n\n/*******************************************************\nDescription:\n\tNovatek touchscreen driver release function.")
start = c.index("static void nvt_ts_remove(")
end = c.index("/*******************************************************", start)
c = c[:start] + """static void nvt_ts_remove(struct spi_device *client)
{
	mutex_lock(&nvt_device_lock);
	nvt_irq_enable(false);
	free_irq(client->irq, ts);
	bTouchIsAwake = 0;

	if (ts->pen_input_dev)
		input_unregister_device(ts->pen_input_dev);
	input_unregister_device(ts->input_dev);
	mutex_destroy(&ts->xbuf_lock);
	mutex_destroy(&ts->lock);
	spi_set_drvdata(client, NULL);
	kfree(ts->rbuf);
	kfree(ts->xbuf);
	kfree(ts);
	ts = NULL;
	mutex_unlock(&nvt_device_lock);
}

static void nvt_ts_shutdown(struct spi_device *client)
{
	nvt_irq_enable(false);
}

""" + c[end:]

start = c.index("static int32_t nvt_ts_resume(struct device *dev)\n{")
end = c.index("static int nvt_pm_suspend", start)
resume = c[start:end]
resume = edit(resume, "\tmutex_lock(&ts->lock);",
              "\tif (ts->db_wakeup)\n\t\tdisable_irq_wake(ts->client->irq);\n\tnvt_irq_enable(false);\n\tmutex_lock(&ts->lock);")
start_check = resume.index("\tret = nvt_update_firmware(ts->fw_name);")
end_check = resume.index("\tbTouchIsAwake = 1;", start_check)
resume = resume[:start_check] + """	ret = nvt_update_firmware(ts->fw_name);
	if (!ret)
		ret = nvt_check_fw_reset_state(RESET_STATE_REK);
	if (ret) {
		ts->ic_state = NVT_IC_SUSPEND_OUT;
		mutex_unlock(&ts->lock);
		if (ts->dev_pm_suspend)
			pm_relax(dev);
		return dev_err_probe(dev, ret, "touch firmware did not resume\\n");
	}

""" + resume[end_check:]
resume = edit(resume, "\tdisable_pen_input_device(false);",
              "\tdisable_pen_input_device(false);\n\tnvt_irq_enable(true);")
c = c[:start] + resume + c[end:]
h = edit(h, "#define NVT_TOUCH_ESD_PROTECT 1", "#define NVT_TOUCH_ESD_PROTECT 0")
h = edit(h, "#define NVT_TOUCH_WDT_RECOVERY 1", "#define NVT_TOUCH_WDT_RECOVERY 0")
h = edit(h, "\tstruct workqueue_struct *event_wq;\n\tstruct work_struct suspend_work;\n"
         "\tstruct work_struct resume_work;\n", "")
h = edit(h, '#define DEFAULT_BOOT_UPDATE_FIRMWARE_NAME "novatek/nt36523.bin"\n', "")
f = edit(f, "download_fail:\n", "download_fail:\n\tkfree(fwbuf);\n\tfwbuf = NULL;\n")
source.write_text(c)
header.write_text(h)
firmware.write_text(f)
