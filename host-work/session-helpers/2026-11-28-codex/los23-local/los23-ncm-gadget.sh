ncm_function=$gadget/functions/ncm.usb0
"$bb" mkdir "$ncm_function" || abort_transfer 'could not create the NCM function'
write_attribute "$gadget/bDeviceClass" 0xef
write_attribute "$gadget/bDeviceSubClass" 0x02
write_attribute "$gadget/bDeviceProtocol" 0x01
write_attribute "$gadget/idProduct" 0x0105
write_attribute "$ncm_function/dev_addr" <MAC>
write_attribute "$ncm_function/host_addr" <MAC>
"$bb" ln -s "$ncm_function" "$config/ncm.usb0" || abort_transfer 'could not link NCM'
